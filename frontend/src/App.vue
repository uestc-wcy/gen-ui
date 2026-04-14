<template>
  <div class="app">
    <!-- 顶栏 -->
    <div class="header">
      <div class="header-left">
        <span class="logo">🤖</span>
        <span class="title">Coze 工作流 Demo</span>
      </div>
      <div class="header-right">
        <span class="badge" :class="connected ? 'online' : 'offline'">
          {{ connected ? '● DeepSeek 已连接' : '○ 未连接' }}
        </span>
      </div>
    </div>

    <!-- 提示条 -->
    <div class="hint-bar">
      💡 试试输入：<span class="hint-tag" @click="quickSend('北京天气怎么样')">天气查询</span>
      <span class="hint-tag"
            @click="quickSend('Translate: The future belongs to those who believe in the beauty of their dreams.')">翻译</span>
      <span class="hint-tag"
            @click="quickSend('帮我分析这段代码：for i in range(len(arr)): for j in range(i+1, len(arr)): if arr[i] > arr[j]: arr[i], arr[j] = arr[j], arr[i]')">代码分析</span>
      <span class="hint-tag" @click="quickSend('你好，介绍一下你自己')">通用对话</span>
    </div>

    <!-- 消息列表 -->
    <div class="message-list" ref="listRef">
      <!-- 欢迎消息 -->
      <div v-if="messages.length === 0" class="welcome">
        <div class="welcome-icon">🚀</div>
        <div class="welcome-title">欢迎使用 Coze 工作流 Demo</div>
        <div class="welcome-desc">基于 DeepSeek 大模型，支持流式文本 + 卡片混合输出</div>
      </div>

      <div
          v-for="(msg, idx) in messages"
          :key="msg.id"
          :class="['message-row', msg.role]"
      >
        <!-- 用户消息 -->
        <div v-if="msg.role === 'user'" class="user-bubble">
          {{ msg.content }}
        </div>

        <!-- Bot 消息 -->
        <BotMessage
            v-else
            :ref="el => { if (el) botMsgRefs[msg.id] = el }"
            :isStreaming="msg.streaming"
            :timeline="msg.timeline"
        />
      </div>
    </div>

    <!-- 输入区 -->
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
        <button
            class="send-btn"
            :class="{ active: inputText.trim() && !sending }"
            @click="sendMessage"
            :disabled="sending || !inputText.trim()"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M22 2L11 13M22 2L15 22L11 13M22 2L2 9L11 13"/>
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import {ref, reactive, nextTick, onMounted} from 'vue'
import BotMessage from './components/BotMessage.vue'
import {createSSEParser} from './utils/sse.js'

const messages = ref([])
const inputText = ref('')
const sending = ref(false)
const connected = ref(false)
const listRef = ref(null)
const inputRef = ref(null)
const botMsgRefs = reactive({})

let msgId = 0

// 检查后端连接
onMounted(async () => {
  try {
    const res = await fetch('http://localhost:8000/api/health')
    const data = await res.json()
    connected.value = data.status === 'ok'
  } catch {
    connected.value = false
  }
})

function scrollToBottom(smooth = true) {
  nextTick(() => {
    listRef.value?.scrollTo({
      top: listRef.value.scrollHeight,
      behavior: smooth ? 'smooth' : 'instant'
    })
  })
}

function quickSend(text) {
  inputText.value = text
  sendMessage()
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || sending.value) return

  // 1. 显示用户消息
  messages.value.push({role: 'user', content: text, id: ++msgId})
  inputText.value = ''
  sending.value = true
  scrollToBottom()

  // 2. 创建 Bot 消息占位
  const botMsg = reactive({
    role: 'bot',
    id: ++msgId,
    streaming: true,
    timeline: null,
  })
  messages.value.push(botMsg)
  scrollToBottom(false)

  // 3. 发起 SSE 请求
  try {
    const response = await fetch('http://localhost:8000/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: text}),
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    const parser = createSSEParser()
    let scrollCounter = 0

    while (true) {
      const {done, value} = await reader.read()
      if (done) break

      const chunk = decoder.decode(value, {stream: true})
      const events = parser.push(chunk)

      for (const evt of events) {
        const botComp = botMsgRefs[botMsg.id]
        if (!botComp) continue

        switch (evt.event) {

          case 'node_start':
            if (!botMsg.timeline) botMsg.timeline = []
            if (!botMsg.timeline.find(n => n.id === evt.data.id)) {
              botMsg.timeline.push({
                id: evt.data.id,
                name: evt.data.name,
                icon: evt.data.icon,
              })
              await nextTick()
            }
            botComp.startNode(evt.data.id)
            break

          case 'node_end':
            botComp.endNode(evt.data.id)
            break

          case 'text':
            // 🔑 核心：流式文本逐 chunk 追加
            botComp.appendText(evt.data.chunk)
            // 每 5 个 chunk 滚动一次（性能优化）
            if (++scrollCounter % 5 === 0) scrollToBottom()
            break

          case 'card':
            // 🔑 核心：卡片 JSON 一次性插入
            botComp.appendCard(evt.data.card)
            scrollToBottom()
            break

          case 'error':
            botComp.appendText(`\n⚠️ ${evt.data.message}`)
            break

          case 'done':
            botMsg.streaming = false
            break
        }
      }
    }

    // 处理残留
    for (const evt of parser.flush()) {
      if (evt.event === 'done') botMsg.streaming = false
      if (evt.event === 'error') {
        botMsgRefs[botMsg.id]?.appendText(`\n⚠️ ${evt.data.message}`)
      }
    }

  } catch (e) {
    console.error('SSE Error:', e)
    botMsgRefs[botMsg.id]?.appendText(`\n⚠️ 连接失败: ${e.message}`)
  } finally {
    sending.value = false
    scrollToBottom()
    inputRef.value?.focus()
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC',
  'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
  background: #f0f2f5;
  overflow: hidden;
}

.app {
  max-width: 680px;
  margin: 0 auto;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f7f8fa;
}

/* ── 顶栏 ── */
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  background: #fff;
  border-bottom: 1px solid #eee;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.logo {
  font-size: 24px;
}

.title {
  font-size: 17px;
  font-weight: 700;
  color: #1a1a1a;
}

.badge {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 12px;
}

.badge.online {
  background: #e6f4ea;
  color: #1e7e34;
}

.badge.offline {
  background: #fce8e6;
  color: #d93025;
}

/* ── 提示条 ── */
.hint-bar {
  display: flex;
  gap: 6px;
  padding: 10px 20px;
  background: #fff;
  border-bottom: 1px solid #f0f0f0;
  overflow-x: auto;
  flex-shrink: 0;
  font-size: 13px;
  color: #666;
}

.hint-bar::-webkit-scrollbar {
  display: none;
}

.hint-tag {
  flex-shrink: 0;
  padding: 4px 12px;
  border-radius: 14px;
  background: #f0f2f5;
  color: #444;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 12px;
}

.hint-tag:hover {
  background: #e8f0fe;
  color: #1a73e8;
}

/* ── 消息列表 ── */
.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.message-list::-webkit-scrollbar {
  width: 4px;
}

.message-list::-webkit-scrollbar-thumb {
  background: #ddd;
  border-radius: 2px;
}

.welcome {
  text-align: center;
  padding: 60px 20px;
}

.welcome-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.welcome-title {
  font-size: 20px;
  font-weight: 700;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.welcome-desc {
  font-size: 14px;
  color: #888;
}

/* ── 消息行 ── */
.message-row.user {
  display: flex;
  justify-content: flex-end;
}

.message-row.bot {
  display: flex;
  justify-content: flex-start;
}

.user-bubble {
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  color: #fff;
  padding: 10px 18px;
  border-radius: 14px 4px 14px 14px;
  max-width: 75%;
  font-size: 14px;
  line-height: 1.6;
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.2);
}

/* ── 输入区 ── */
.input-area {
  padding: 12px 20px 16px;
  background: #fff;
  border-top: 1px solid #eee;
  flex-shrink: 0;
}

.input-wrapper {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  background: #f5f5f5;
  border-radius: 14px;
  padding: 6px 6px 6px 16px;
  border: 1px solid #e8e8e8;
  transition: border-color 0.2s;
}

.input-wrapper:focus-within {
  border-color: #4f46e5;
  background: #fff;
}

.input-wrapper textarea {
  flex: 1;
  border: none;
  outline: none;
  resize: none;
  font-size: 14px;
  font-family: inherit;
  line-height: 1.5;
  background: transparent;
  max-height: 120px;
  padding: 6px 0;
}

.send-btn {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  border: none;
  background: #e8e8e8;
  color: #999;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  flex-shrink: 0;
}

.send-btn.active {
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  color: #fff;
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.3);
}

.send-btn:disabled {
  cursor: not-allowed;
}
</style>
