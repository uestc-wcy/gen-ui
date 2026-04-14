<template>
  <div class="bot-message">
    <WorkflowTimeline v-if="timeline" ref="timelineRef" :nodeDefs="timeline" />

    <div class="message-content">
      <!-- ★ 唯一的 v-for：文本和卡片按到达顺序渲染 -->
      <template v-for="(seg, i) in segments" :key="i">
        <!-- 文本段 -->
        <div v-if="seg.type === 'text'" class="text-segment" v-html="formatText(seg.content)"></div>
        <!-- 流式卡片段 -->
        <MessageCard v-else-if="seg.type === 'streaming-card'" :cardState="seg" />
      </template>

      <!-- 光标：只有最后一段是纯文本时才显示（卡片内有自己的光标） -->
      <span v-if="showCursor" class="streaming-cursor">▌</span>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, computed, nextTick } from 'vue'
import WorkflowTimeline from './WorkflowTimeline.vue'
import MessageCard from './MessageCard.vue'

const props = defineProps({
  isStreaming: Boolean,
  timeline: Array,
})

// ★ 核心：统一的有序 segments 数组
// 元素类型：
//   { type: 'text',            content: '...' }
//   { type: 'streaming-card',  header: {...}, elements: [...], loading: bool, currentStreamIndex: number }
const segments = reactive([])
const timelineRef = ref(null)

// 光标显示逻辑：正在流式 且 最后一段是纯文本
const showCursor = computed(() => {
  if (!props.isStreaming) return false
  const last = segments[segments.length - 1]
  return last && last.type === 'text'
})

// ── 文本操作 ──
function appendText(chunk) {
  const last = segments[segments.length - 1]
  if (last && last.type === 'text') {
    last.content += chunk
  } else {
    segments.push({ type: 'text', content: chunk })
  }
}

// ── ★ 流式卡片操作 ──

/** 获取最后一个卡片段（当前正在构建的） */
function getLastCard() {
  for (let i = segments.length - 1; i >= 0; i--) {
    if (segments[i].type === 'streaming-card') return segments[i]
  }
  return null
}

/**
 * ★ cardStart：在 segments 中追加一个新的卡片段
 * 前端 v-for 会立刻为它创建一个新的 MessageCard 组件
 * 不再复用同一个卡片组件，彻底解决"卡片消失"问题
 */
function cardStart(header) {
  segments.push(reactive({
    type: 'streaming-card',
    header: { title: header.title, template: header.template || 'blue' },
    elements: [],
    loading: true,
    currentStreamIndex: -1,
  }))
}

function cardElement(element) {
  const card = getLastCard()
  if (card) card.elements.push({ ...element })
}

function cardTextStart() {
  const card = getLastCard()
  if (card) {
    card.elements.push({ type: 'text', content: '', streaming: true })
    card.currentStreamIndex = card.elements.length - 1
  }
}

function cardTextChunk(chunk) {
  const card = getLastCard()
  if (card) {
    const idx = card.currentStreamIndex
    if (idx >= 0 && idx < card.elements.length) {
      card.elements[idx].content += chunk
    }
  }
}

function cardTextEnd() {
  const card = getLastCard()
  if (card) {
    const idx = card.currentStreamIndex
    if (idx >= 0 && idx < card.elements.length) {
      card.elements[idx].streaming = false
    }
    card.currentStreamIndex = -1
  }
}

function cardEnd() {
  const card = getLastCard()
  if (card) card.loading = false
}

// ── 兼容旧版：完整卡片 JSON 一次性渲染 ──
function appendCard(cardData) {
  segments.push(reactive({
    type: 'streaming-card',
    header: { ...(cardData.header || {}) },
    elements: [...(cardData.elements || [])],
    loading: false,
    currentStreamIndex: -1,
  }))
}

// ── 工作流节点 ──
function startNode(id) { timelineRef.value?.startNode(id) }
function endNode(id)   { timelineRef.value?.endNode(id) }

function formatText(text) {
  if (!text) return ''
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>')
}

defineExpose({
  appendText, appendCard,
  cardStart, cardElement, cardTextStart, cardTextChunk, cardTextEnd, cardEnd,
  startNode, endNode,
})
</script>

<style scoped>
.bot-message { max-width: 440px; }
.message-content {
  background: #fff; border-radius: 2px 12px 12px 12px;
  padding: 14px 18px; box-shadow: 0 1px 8px rgba(0,0,0,0.05);
  font-size: 14px; line-height: 1.75; border: 1px solid #f0f0f0;
}
.text-segment { color: #333; word-break: break-word; }
.streaming-cursor {
  display: inline-block; color: #1a73e8; font-weight: 300; font-size: 15px;
  animation: blink 0.7s step-end infinite; margin-left: 2px; vertical-align: text-bottom;
}
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
</style>
