<template>
  <div class="app">
    <div class="header">
      <div class="header-left">
        <span class="logo">🤖</span>
        <span class="title">Coze 工作流 Demo v2</span>
      </div>
      <span class="version-badge">流式卡片</span>
      <div class="header-right">
        <span class="badge" :class="connected ? 'online' : 'offline'">
          {{ connected ? '● DeepSeek' : '○ 未连接' }}
        </span>
      </div>
    </div>

    <div class="hint-bar">
      💡 试试：
      <span class="hint-tag" @click="quickSend('北京今天天气怎么样')">🌤️ 天气</span>
      <span class="hint-tag" @click="quickSend('看看今天的新闻')">📰 新闻</span>
      <span class="hint-tag" @click="quickSend('翻译：The only way to do great work is to love what you do.')">🌍 翻译</span>
      <span class="hint-tag" @click="quickSend('你好，介绍一下你自己')">💬 对话</span>
    </div>

    <div class="message-list" ref="listRef">
      <div v-if="messages.length === 0" class="welcome">
        <div class="welcome-icon">🚀</div>
        <div class="welcome-title">Coze 工作流 Demo v2</div>
        <div class="welcome-desc">DeepSeek 流式输出 + 卡片渐进渲染<br>卡片内文字也支持逐字流式</div>
      </div>

      <div v-for="msg in messages" :key="msg.id" :class="['message-row', msg.role]">
        <div v-if="msg.role === 'user'" class="user-bubble">{{ msg.content }}</div>
        <BotMessage
          v-else
          :ref="el => setBotRef(msg.id, el)"
          :isStreaming="msg.streaming"
          :timeline="msg.timeline"
        />
      </div>
    </div>

    <div class="input-area">
      <div class="input-wrapper">
        <textarea
          ref="inputRef"
          v-model="inputText"
          @keydown="handleKeydown"
          placeholder="输入消息，Enter 发送，Shift+Enter 换行..."
          :disabled="sending"
          rows="1"
        />
        <button class="send-btn" :class="{ active: inputText.trim() && !sending }"
                @click="sendMessage" :disabled="sending || !inputText.trim()">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
               stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, onMounted, markRaw } from 'vue'
import BotMessage from './components/BotMessage.vue'
import { createSSEParser } from './utils/sse.js'

const messages = ref([])
const inputText = ref('')
const sending = ref(false)
const connected = ref(false)
const listRef = ref(null)
const inputRef = ref(null)

// ★ 修复 1：用普通对象存 ref，不走 reactive
//    组件实例不需要响应式追踪，而且 reactive 会深度代理
//    导致 defineExpose 的方法被包装成 Proxy 丢失
const botRefs = {}

let msgId = 0

// ★ 修复 2：独立的 ref 设置函数，用 markRaw 阻止 Vue 代理
function setBotRef(id, el) {
  if (el) {
    botRefs[id] = markRaw(el)
  }
}

// 获取当前 bot 消息组件的辅助函数
function getComp(botMsgId) {
  return botRefs[botMsgId] || null
}

onMounted(async () => {
  try {
    const res = await fetch('http://localhost:8000/api/health')
    connected.value = (await res.json()).status === 'ok'
  } catch { connected.value = false }
})

function scroll(smooth = true) {
  nextTick(() => listRef.value?.scrollTo({
    top: listRef.value.scrollHeight, behavior: smooth ? 'smooth' : 'instant'
  }))
}

function quickSend(t) { inputText.value = t; sendMessage() }
function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage() }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || sending.value) return

  messages.value.push({ role: 'user', content: text, id: ++msgId })
  inputText.value = ''
  sending.value = true
  scroll()

  const botMsg = reactive({
    role: 'bot', id: ++msgId, streaming: true, timeline: null
  })
  messages.value.push(botMsg)
  scroll(false)

  try {
    const res = await fetch('http://localhost:8000/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text }),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    const parser = createSSEParser()
    let cnt = 0

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      const rawChunk = decoder.decode(value, { stream: true })
      const events = parser.push(rawChunk)

      for (const evt of events) {
        // ★ 修复 3：用 getComp() 安全获取组件
        const comp = getComp(botMsg.id)
        if (!comp) continue

        switch (evt.event) {

          // ── 工作流节点 ──
          case 'node_start':
            if (!botMsg.timeline) botMsg.timeline = []
            if (!botMsg.timeline.find(n => n.id === evt.data.id)) {
              botMsg.timeline.push(evt.data)
              await nextTick()
            }
            comp.startNode(evt.data.id)
            break

          case 'node_end':
            comp.endNode(evt.data.id)
            break

          // ── 流式文本（消息区的纯文本） ──
          case 'text':
            comp.appendText(evt.data.chunk)
            if (++cnt % 5 === 0) scroll()
            break

          // ── ★★★ 流式卡片协议（v2） ──
          case 'card_start':
            comp.cardStart(evt.data.header)
            scroll()
            break

          case 'card_element':
            comp.cardElement(evt.data.element)
            scroll()
            break

          case 'card_text_start':
            comp.cardTextStart()
            break

          case 'card_text_chunk':
            comp.cardTextChunk(evt.data.chunk)
            if (++cnt % 3 === 0) scroll()
            break

          case 'card_text_end':
            comp.cardTextEnd()
            break

          case 'card_end':
            comp.cardEnd()
            scroll()
            break

          // ── 兼容旧版：完整卡片 JSON（v1 协议） ──
          case 'card':
            comp.appendCard(evt.data.card)
            scroll()
            break

          case 'done':
            botMsg.streaming = false
            break
        }
      }
    }

    // 处理 buffer 残留
    for (const evt of parser.flush()) {
      if (evt.event === 'done') botMsg.streaming = false
    }

  } catch (e) {
    console.error('SSE Error:', e)
    const comp = getComp(botMsg.id)
    if (comp) comp.appendText(`\n⚠️ 连接失败: ${e.message}`)
  } finally {
    sending.value = false
    scroll()
    inputRef.value?.focus()
  }
}
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC',
    'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
  background: #f0f2f5; overflow: hidden;
}
.app {
  max-width: 680px; margin: 0 auto; height: 100vh;
  display: flex; flex-direction: column; background: #f7f8fa;
}
.header {
  display: flex; align-items: center; padding: 14px 20px;
  background: #fff; border-bottom: 1px solid #eee; flex-shrink: 0; gap: 10px;
}
.header-left { display: flex; align-items: center; gap: 10px; flex: 1; }
.logo { font-size: 24px; }
.title { font-size: 17px; font-weight: 700; color: #1a1a1a; }
.version-badge {
  font-size: 11px; padding: 2px 8px; border-radius: 10px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: #fff; font-weight: 500;
}
.badge { font-size: 12px; padding: 4px 10px; border-radius: 12px; }
.badge.online  { background: #e6f4ea; color: #1e7e34; }
.badge.offline { background: #fce8e6; color: #d93025; }

.hint-bar {
  display: flex; gap: 6px; padding: 10px 20px; align-items: center;
  background: #fff; border-bottom: 1px solid #f0f0f0;
  overflow-x: auto; flex-shrink: 0; font-size: 13px; color: #666;
}
.hint-bar::-webkit-scrollbar { display: none; }
.hint-tag {
  flex-shrink: 0; padding: 4px 12px; border-radius: 14px;
  background: #f0f2f5; color: #444; cursor: pointer;
  transition: all 0.2s; font-size: 12px;
}
.hint-tag:hover { background: #e8f0fe; color: #1a73e8; }

.message-list {
  flex: 1; overflow-y: auto; padding: 20px;
  display: flex; flex-direction: column; gap: 20px;
}
.message-list::-webkit-scrollbar { width: 4px; }
.message-list::-webkit-scrollbar-thumb { background: #ddd; border-radius: 2px; }

.welcome { text-align: center; padding: 60px 20px; }
.welcome-icon { font-size: 48px; margin-bottom: 16px; }
.welcome-title { font-size: 20px; font-weight: 700; color: #1a1a1a; margin-bottom: 8px; }
.welcome-desc { font-size: 14px; color: #888; line-height: 1.8; }

.message-row.user { display: flex; justify-content: flex-end; }
.message-row.bot  { display: flex; justify-content: flex-start; }
.user-bubble {
  background: linear-gradient(135deg, #4f46e5, #7c3aed); color: #fff;
  padding: 10px 18px; border-radius: 14px 4px 14px 14px;
  max-width: 75%; font-size: 14px; line-height: 1.6;
  box-shadow: 0 2px 8px rgba(79,70,229,0.2);
}

.input-area { padding: 12px 20px 16px; background: #fff; border-top: 1px solid #eee; flex-shrink: 0; }
.input-wrapper {
  display: flex; align-items: flex-end; gap: 8px;
  background: #f5f5f5; border-radius: 14px;
  padding: 6px 6px 6px 16px; border: 1px solid #e8e8e8; transition: border-color 0.2s;
}
.input-wrapper:focus-within { border-color: #4f46e5; background: #fff; }
.input-wrapper textarea {
  flex: 1; border: none; outline: none; resize: none;
  font-size: 14px; font-family: inherit; line-height: 1.5;
  background: transparent; max-height: 120px; padding: 6px 0;
}
.send-btn {
  width: 36px; height: 36px; border-radius: 10px; border: none;
  background: #e8e8e8; color: #999; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.2s; flex-shrink: 0;
}
.send-btn.active {
  background: linear-gradient(135deg, #4f46e5, #7c3aed); color: #fff;
  box-shadow: 0 2px 8px rgba(79,70,229,0.3);
}
.send-btn:disabled { cursor: not-allowed; }
</style>
