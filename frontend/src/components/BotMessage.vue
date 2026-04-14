<template>
  <div class="bot-message">
    <!-- 工作流进度条 -->
    <WorkflowTimeline
        v-if="timeline"
        ref="timelineRef"
        :nodeDefs="timeline"
    />

    <!-- 混合内容区：文本段 + 卡片段 -->
    <div class="message-content">
      <template v-for="(seg, i) in segments" :key="i">
        <!-- 文本段 -->
        <div v-if="seg.type === 'text'" class="text-segment" v-html="formatText(seg.content)"></div>
        <!-- 卡片段 -->
        <MessageCard v-else-if="seg.type === 'card'" :card="seg.data"/>
      </template>

      <!-- 🔑 流式光标：正在接收文本时显示 -->
      <span v-if="isStreaming" class="streaming-cursor">▌</span>
    </div>
  </div>
</template>

<script setup>
import {ref, reactive, nextTick} from 'vue'
import WorkflowTimeline from './WorkflowTimeline.vue'
import MessageCard from './MessageCard.vue'

const props = defineProps({
  isStreaming: Boolean,
  timeline: Array,
})

// 🔑 segments：一条 bot 消息内的所有内容片段
// 这就是 Coze 实现「文本和卡片混排」的核心数据结构
const segments = reactive([])
const timelineRef = ref(null)

/**
 * 追加文本 chunk
 * 智能合并：如果最后一段是 text 则追加，否则新建
 */
function appendText(chunk) {
  const last = segments[segments.length - 1]
  if (last && last.type === 'text') {
    last.content += chunk
  } else {
    segments.push({type: 'text', content: chunk})
  }
}

/**
 * 追加卡片（完整 JSON，一次性插入为新 segment）
 */
function appendCard(cardData) {
  segments.push({type: 'card', data: cardData})
}

function startNode(id) {
  timelineRef.value?.startNode(id)
}

function endNode(id) {
  timelineRef.value?.endNode(id)
}

function formatText(text) {
  if (!text) return ''
  return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br>')
}

defineExpose({appendText, appendCard, startNode, endNode})
</script>

<style scoped>
.bot-message {
  max-width: 440px;
}

.message-content {
  background: #fff;
  border-radius: 2px 12px 12px 12px;
  padding: 14px 18px;
  box-shadow: 0 1px 8px rgba(0, 0, 0, 0.05);
  font-size: 14px;
  line-height: 1.75;
  border: 1px solid #f0f0f0;
}

.text-segment {
  color: #333;
  word-break: break-word;
}

/* 🔑 流式光标动画 —— 模拟打字效果 */
.streaming-cursor {
  display: inline-block;
  color: #1a73e8;
  font-weight: 300;
  font-size: 15px;
  animation: blink 0.7s step-end infinite;
  margin-left: 2px;
  vertical-align: text-bottom;
}

@keyframes blink {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}
</style>
