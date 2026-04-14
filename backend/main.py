"""
Coze 风格工作流 Demo —— 后端
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Python FastAPI
• DeepSeek 大模型流式输出
• SSE 推送混合内容（文本 + 卡片 + 工作流进度）

使用前设置环境变量：
  export DEEPSEEK_API_KEY=sk-your-key-here
"""

import os
import asyncio
import json
from typing import AsyncGenerator
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError

# ═══════════════════════════════════════════════
#  初始化
# ═══════════════════════════════════════════════

app = FastAPI(title="Coze Workflow Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

load_dotenv(".env")

# DeepSeek 异步客户端（OpenAI 兼容协议）
deepseek = AsyncOpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    max_retries=2,
)

# ═══════════════════════════════════════════════
#  SSE 工具
# ═══════════════════════════════════════════════

def sse(event: str, data: dict = None) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# ═══════════════════════════════════════════════
#  DeepSeek 流式调用
# ═══════════════════════════════════════════════

async def stream_llm(
    system: str, user: str,
    model: str = "deepseek-chat",
    temperature: float = 0.7,
) -> AsyncGenerator[str, None]:
    """调用 DeepSeek API，逐 token yield 纯文本"""
    try:
        response = await deepseek.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            stream=True,
            temperature=temperature,
        )
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except RateLimitError:
        yield "\n⚠️ 请求过于频繁，请稍后再试"
    except (APIConnectionError, APIError) as e:
        yield f"\n⚠️ API 调用失败: {e}"


# ═══════════════════════════════════════════════
#  ★ 流式卡片工具函数（新增）
# ═══════════════════════════════════════════════

def card_start(header: dict) -> str:
    """发送卡片开始事件：包含 Header，前端立刻渲染卡片框架 + 骨架屏"""
    return sse("card_start", {"header": header})


def card_element(element: dict) -> str:
    """
    发送一个完整的卡片元素（非流式）
    适用于：divider, button, 或已知完整内容的 text
    前端收到后：带动画追加到卡片 body
    """
    return sse("card_element", {"element": element})


def card_text_start() -> str:
    """
    开始一个新的流式文本元素
    前端：创建一个空的 text 元素 + 显示闪烁光标
    """
    return sse("card_text_start", {})


def card_text_chunk(chunk: str) -> str:
    """
    向当前流式文本元素追加一个文字片段
    前端：追加到最后一个流式文本元素中
    """
    return sse("card_text_chunk", {"chunk": chunk})


def card_text_end() -> str:
    """结束当前流式文本元素，前端移除光标"""
    return sse("card_text_end", {})


def card_end() -> str:
    """卡片完成，前端移除骨架屏"""
    return sse("card_end", {})


async def stream_llm_into_card(system: str, user: str) -> AsyncGenerator[str, None]:
    """
    ★ 核心封装：将 DeepSeek 流式输出直接灌入卡片文本元素
    相当于 stream_llm() 的卡片版本，自动处理 card_text_start/end
    """
    yield card_text_start()
    async for token in stream_llm(system, user):
        yield card_text_chunk(token)
    yield card_text_end()


# ═══════════════════════════════════════════════
#  ★ 工作流定义（全部改用流式卡片）
# ═══════════════════════════════════════════════

async def workflow_weather(user_msg: str):
    """
    天气查询工作流（全流式卡片版）
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    节点1 🧠 LLM 意图确认（流式文本）
    节点2 🌤️ 天气数据卡片（流式卡片 — 元素逐个出现 + LLM 文字灌入卡片）
    节点3 📝 LLM 深度分析（流式文本）
    节点4 💡 生活建议卡片（流式卡片）
    """

    # ── 节点 1: LLM 意图确认 ──
    yield sse("node_start", {"id": "intent", "name": "意图分析", "icon": "🧠"})
    async for token in stream_llm(
        system="用一句话确认用户想查询什么天气，不超过20字。",
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})
    yield sse("text", {"chunk": "\n\n"})
    yield sse("node_end", {"id": "intent"})

    # ── 节点 2: 天气数据卡片（★ 流式卡片） ──
    yield sse("node_start", {"id": "weather_data", "name": "获取天气数据", "icon": "🌤️"})

    # 步骤 A: 卡片框架先出来
    yield card_start({"title": "🌤️ 实时天气数据", "template": "blue"})

    # 步骤 B: 元素逐个加入（每个都有入场动画）
    await asyncio.sleep(0.15)
    yield card_element({"type": "text", "content": "📍 北京市 · 2025年1月15日 14:00"})
    await asyncio.sleep(0.15)
    yield card_element({"type": "divider"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "text", "content": "🌡️ 当前气温：-3°C（体感 -8°C）"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "text", "content": "💨 风力：北风 3-4 级"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "text", "content": "💧 湿度：32% ｜ 🌫️ AQI 156（中度污染）"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "divider"})

    # ★ 步骤 C: 卡片内文本也用 DeepSeek 流式生成！
    async for evt in stream_llm_into_card(
        system="你是一个天气播报员。根据以下数据写一段 50 字以内的天气简报，"
               "口语化、生动。数据：北京，-3°C，北风3-4级，湿度32%，AQI 156。",
        user="",
    ):
        yield evt

    yield card_end()
    yield sse("node_end", {"id": "weather_data"})

    # ── 节点 3: LLM 深度分析（流式文本） ──
    yield sse("node_start", {"id": "analysis", "name": "AI 深度分析", "icon": "📝"})
    yield sse("text", {"chunk": ""})
    async for token in stream_llm(
        system=(
            "你是专业天气分析师。根据以下数据分析：\n"
            "北京 2025-01-15，-3°C（体感-8°C），北风3-4级，"
            "湿度32%，AQI 156。\n\n"
            "从以下角度分析（每段2-3句）：\n"
            "1. 🌡️ 天气概况\n2. 🏃 出行建议\n3. 😷 健康提醒"
        ),
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})
    yield sse("node_end", {"id": "analysis"})

    # ── 节点 4: 生活建议卡片（★ 流式卡片 + LLM 流式文本灌入） ──
    yield sse("node_start", {"id": "suggestion", "name": "生成建议卡片", "icon": "💡"})

    yield card_start({"title": "💡 今日生活建议", "template": "green"})

    await asyncio.sleep(0.12)
    yield card_element({"type": "divider"})

    # ★ 卡片内的建议文本由 DeepSeek 实时生成
    async for evt in stream_llm_into_card(
        system=(
            "根据天气数据给出4条生活建议（每条一行，用 emoji 开头）：\n"
            "北京，-3°C，北风3-4级，湿度32%，AQI 156 中度污染。\n"
            "涵盖：穿戴、防护、补水、出行。每条15字以内。不要编号。"
        ),
        user="",
    ):
        yield evt

    await asyncio.sleep(0.15)
    yield card_element({"type": "divider"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "button", "text": "🌍 查看 7 天预报", "url": "https://weather.com"})
    await asyncio.sleep(0.1)
    yield card_element({"type": "button", "text": "📊 查看空气质量", "url": "https://aqicn.org/city/beijing/"})

    yield card_end()
    yield sse("node_end", {"id": "suggestion"})
    yield sse("done", {})


async def workflow_news(user_msg: str):
    """新闻资讯工作流（流式卡片版）"""

    yield sse("node_start", {"id": "search", "name": "热点搜索", "icon": "🔍"})

    # ★ 流式卡片：新闻列表逐条出现
    yield card_start({"title": "📰 今日热点", "template": "orange"})

    news_items = [
        ("🔥 AI 大模型技术突破：多模态能力再升级", "发布于 2 小时前 · 阅读 12.5 万"),
        ("🚀 新能源汽车 5 月销量再创新高", "发布于 4 小时前 · 阅读 8.3 万"),
        ("🌐 全球气候峰会达成新共识", "发布于 5 小时前 · 阅读 6.7 万"),
        ("📱 苹果发布新一代 Vision Pro", "发布于 6 小时前 · 阅读 5.1 万"),
    ]

    for i, (title, meta) in enumerate(news_items):
        await asyncio.sleep(0.25)          # 每条新闻间隔 250ms
        yield card_element({"type": "text", "content": title})
        await asyncio.sleep(0.08)
        yield card_element({"type": "text", "content": f"   {meta}"})
        if i < len(news_items) - 1:
            yield card_element({"type": "divider"})

    yield card_end()
    yield sse("node_end", {"id": "search"})

    # LLM 摘要
    yield sse("node_start", {"id": "summary", "name": "AI 摘要", "icon": "📝"})
    yield sse("text", {"chunk": ""})
    async for token in stream_llm(
        system="你是新闻摘要助手。对以下4条新闻各用一句话概括：\n"
               "1. AI大模型多模态突破\n2. 新能源汽车销量新高\n"
               "3. 全球气候峰会共识\n4. 苹果Vision Pro新品",
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})
    yield sse("node_end", {"id": "summary"})
    yield sse("done", {})


async def workflow_translate(user_msg: str):
    """翻译工作流（流式卡片）"""

    # ★ 翻译结果直接灌入卡片
    yield sse("node_start", {"id": "translate", "name": "AI 翻译", "icon": "🌍"})

    yield card_start({"title": "🌍 翻译结果", "template": "blue"})
    yield card_element({"type": "divider"})

    # DeepSeek 翻译结果 → 直接流式写入卡片
    async for evt in stream_llm_into_card(
        system=(
            "你是专业翻译。将用户输入翻译成中文（原文是中文则翻译成英文）。"
            "直接输出翻译结果，不要解释。"
        ),
        user=user_msg,
    ):
        yield evt

    await asyncio.sleep(0.15)
    yield card_element({"type": "divider"})
    yield card_element({"type": "text", "content": "🤖 引擎：DeepSeek-V3 · 支持中英日韩法德等 50+ 语种"})
    yield card_end()

    yield sse("node_end", {"id": "translate"})
    yield sse("done", {})


async def workflow_general(user_msg: str):
    """通用对话（纯文本流式）"""
    yield sse("node_start", {"id": "llm", "name": "DeepSeek 对话", "icon": "🤖"})
    yield sse("text", {"chunk": ""})
    async for token in stream_llm(
        system="你是 Coze 工作流 Demo 的 AI 助手。简洁专业地回答。",
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})
    yield sse("node_end", {"id": "llm"})
    yield sse("done", {})


# ═══════════════════════════════════════════════
#  路由
# ═══════════════════════════════════════════════

ROUTES = {
    "weather":   ["天气", "气温", "下雨", "下雪", "温度", "气候"],
    "news":      ["新闻", "资讯", "热点", "头条"],
    "translate": ["翻译", "translate", "英文", "中文翻译"],
}

class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
async def chat(req: ChatRequest):
    msg = req.message
    msg_lower = msg.lower()

    workflow = workflow_general(msg)
    for wf_key, keywords in ROUTES.items():
        if any(kw in msg_lower for kw in keywords):
            workflow = {
                "weather":   workflow_weather,
                "news":      workflow_news,
                "translate": workflow_translate,
            }[wf_key](msg)
            break

    return StreamingResponse(
        workflow,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/health")
async def health():
    return {"status": "ok", "deepseek": bool(os.getenv("DEEPSEEK_API_KEY"))}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)