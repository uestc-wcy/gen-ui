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

def sse(event: str, data: dict | None = None) -> str:
    """将一个事件打包为 SSE 格式字符串"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# ═══════════════════════════════════════════════
#  DeepSeek 流式调用封装
# ═══════════════════════════════════════════════

async def stream_llm(
    system: str,
    user: str,
    model: str = "deepseek-chat",
    temperature: float = 0.7,
) -> AsyncGenerator[str, None]:
    """
    调用 DeepSeek API，逐 token yield 纯文本内容。
    对调用方来说，这就是一个「异步文本流」。
    """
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
        yield f"\n⚠️ DeepSeek API 调用失败: {e}"


# ═══════════════════════════════════════════════
#  工作流定义
#  每个工作流是一个 async generator，yield SSE 事件
# ═══════════════════════════════════════════════

async def workflow_general(user_msg: str):
    """
    通用对话工作流 —— 纯 DeepSeek 流式输出，无卡片
    """
    yield sse("node_start", {"id": "llm", "name": "DeepSeek 对话", "icon": "🤖"})

    async for token in stream_llm(
        system=(
            "你是 Coze 工作流 Demo 的 AI 助手。"
            "请用简洁、专业、友好的方式回答用户。"
            "支持中文和英文。"
        ),
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})

    yield sse("node_end", {"id": "llm"})
    yield sse("done", {})


async def workflow_weather(user_msg: str):
    """
    天气查询工作流
    ━━━━━━━━━━━━━━━━━━━━
    节点1 🧠 DeepSeek 分析意图（流式）
    节点2 📊 天气数据卡片（一次性）
    节点3 📝 DeepSeek 总结分析（流式）
    节点4 📋 生活建议卡片（一次性）
    """
    # ── 节点 1: LLM 意图确认 ──
    yield sse("node_start", {"id": "analyze", "name": "意图分析", "icon": "🧠"})

    async for token in stream_llm(
        system="你是一个简短的确认助手。用一句话友好地确认用户想查询什么天气，不超过 25 个字。",
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})

    yield sse("text", {"chunk": "\n\n"})
    yield sse("node_end", {"id": "analyze"})

    # ── 节点 2: 天气数据卡片 ──
    yield sse("node_start", {"id": "data", "name": "获取天气数据", "icon": "📊"})
    await asyncio.sleep(0.3)  # 模拟数据获取延迟

    yield sse("card", {"card": {
        "header": {"title": "🌤️ 实时天气数据", "template": "blue"},
        "elements": [
            {"type": "text", "content": "📍 北京市 · 2025年1月15日 14:00"},
            {"type": "divider"},
            {"type": "text", "content": "🌡️ 当前气温：-3°C（体感 -8°C）"},
            {"type": "text", "content": "💨 风力风向：北风 3-4 级"},
            {"type": "text", "content": "💧 相对湿度：32%"},
            {"type": "text", "content": "🌫️ 空气质量：AQI 156（中度污染）"},
            {"type": "text", "content": "📊 今日温度范围：-8°C ~ 2°C"},
        ]
    }})

    yield sse("node_end", {"id": "data"})

    # ── 节点 3: LLM 天气分析（流式） ──
    yield sse("node_start", {"id": "summary", "name": "AI 天气分析", "icon": "📝"})

    async for token in stream_llm(
        system=(
            "你是一个专业的天气分析师。根据以下数据给出详细分析：\n"
            "城市：北京，日期：2025-01-15，气温：-3°C（体感-8°C），"
            "北风3-4级，湿度32%，AQI 156（中度污染），温度范围-8°C到2°C。\n\n"
            "请从以下 3 个角度分析，每段 2-3 句话：\n"
            "1. 🌡️ 天气概况与体感\n"
            "2. 🏃 出行建议\n"
            "3. 😷 健康提醒"
        ),
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})

    yield sse("node_end", {"id": "summary"})

    # ── 节点 4: 生活建议卡片 ──
    yield sse("node_start", {"id": "action", "name": "生成建议卡片", "icon": "📋"})
    await asyncio.sleep(0.2)

    yield sse("card", {"card": {
        "header": {"title": "💡 今日生活建议", "template": "green"},
        "elements": [
            {"type": "text", "content": "🧥 穿戴：羽绒服 + 围巾 + 手套，注意防风"},
            {"type": "text", "content": "😷 防护：AQI 偏高，外出佩戴 N95 口罩"},
            {"type": "text", "content": "💧 补水：空气干燥，每日饮水 2000ml 以上"},
            {"type": "text", "content": "🚗 出行：道路可能结冰，注意减速慢行"},
            {"type": "divider"},
            {"type": "button", "text": "🌍 查看 7 天预报", "url": "https://weather.com"} ,
            {"type": "button", "text": "📊 查看空气质量", "url": "https://aqicn.org/city/beijing/"} ,
        ]
    }})

    yield sse("node_end", {"id": "action"})
    yield sse("done", {})


async def workflow_translate(user_msg: str):
    """
    翻译工作流
    ━━━━━━━━━━━━
    节点1 🔍 语言检测 + DeepSeek 流式翻译
    节点2 📋 翻译结果卡片
    """
    # ── 节点 1: LLM 翻译（流式） ──
    yield sse("node_start", {"id": "translate", "name": "AI 翻译", "icon": "🌍"})

    async for token in stream_llm(
        system=(
            "你是一个专业翻译。请将用户输入的内容翻译成中文（如果原文是中文则翻译成英文）。"
            "直接输出翻译结果，不要加任何解释。保持原文的格式和语气。"
        ),
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})

    yield sse("node_end", {"id": "translate"})

    # ── 节点 2: 翻译信息卡片 ──
    yield sse("node_start", {"id": "info", "name": "翻译信息", "icon": "📋"})
    await asyncio.sleep(0.2)

    yield sse("card", {"card": {
        "header": {"title": "📋 翻译详情", "template": "blue"},
        "elements": [
            {"type": "text", "content": "🤖 翻译引擎：DeepSeek-V3"},
            {"type": "text", "content": "🌍 支持语种：中/英/日/韩/法/德 等 50+"},
            {"type": "text", "content": "💡 提示：可以发送更长的文本进行翻译"},
            {"type": "divider"},
            {"type": "button", "text": "反馈翻译质量", "url": "#"},
        ]
    }})

    yield sse("node_end", {"id": "info"})
    yield sse("done", {})


async def workflow_code(user_msg: str):
    """
    代码分析工作流
    ━━━━━━━━━━━━━━
    节点1 📊 分析报告卡片
    节点2 🤖 DeepSeek 流式分析
    """
    # ── 节点 1: 代码元信息卡片 ──
    yield sse("node_start", {"id": "meta", "name": "代码元信息", "icon": "📊"})
    await asyncio.sleep(0.2)

    yield sse("card", {"card": {
        "header": {"title": "💻 代码分析报告", "template": "blue"},
        "elements": [
            {"type": "text", "content": "📋 分析维度：质量 / 性能 / 安全 / 可读性"},
            {"type": "text", "content": "🤖 分析引擎：DeepSeek-V3"},
            {"type": "divider"},
            {"type": "text", "content": "⏳ AI 正在深度分析中..."},
        ]
    }})

    yield sse("node_end", {"id": "meta"})

    # ── 节点 2: LLM 深度分析（流式） ──
    yield sse("node_start", {"id": "analysis", "name": "AI 深度分析", "icon": "🤖"})

    async for token in stream_llm(
        system=(
            "你是一个高级代码审查专家。请从以下维度分析用户提供的代码：\n"
            "1. ✅ 代码质量与可读性\n"
            "2. ⚡ 潜在性能问题\n"
            "3. 🔒 安全隐患\n"
            "4. 🛠️ 改进建议\n\n"
            "每个维度给出具体分析和代码示例（如适用）。"
        ),
        user=user_msg,
    ):
        yield sse("text", {"chunk": token})

    yield sse("node_end", {"id": "analysis"})
    yield sse("done", {})


# ═══════════════════════════════════════════════
#  工作流路由（意图 → 工作流映射）
# ═══════════════════════════════════════════════

WORKFLOW_ROUTES = {
    "weather":   {"keywords": ["天气", "气温", "下雨", "下雪", "温度", "气候", "天气怎么样"], "handler": workflow_weather},
    "translate": {"keywords": ["翻译", "translate", "英文", "中文翻译", "日语", "韩语"], "handler": workflow_translate},
    "code":      {"keywords": ["代码", "code", "函数", "bug", "编程", "程序", "报错", "python", "javascript", "java"], "handler": workflow_code},
}


# ═══════════════════════════════════════════════
#  HTTP 路由
# ═══════════════════════════════════════════════

class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
async def chat(req: ChatRequest):
    """
    核心 SSE 端点
    根据用户消息路由到不同工作流，将工作流事件流式返回给前端
    """
    msg = req.message
    msg_lower = msg.lower()

    # 路由：查找匹配的工作流
    workflow = workflow_general(msg)  # 默认
    for route in WORKFLOW_ROUTES.values():
        if any(kw in msg_lower for kw in route["keywords"]):
            workflow = route["handler"](msg)
            break

    return StreamingResponse(
        workflow,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 防止 nginx 缓冲
        },
    )


@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok", "deepseek_configured": bool(os.getenv("DEEPSEEK_API_KEY"))}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)