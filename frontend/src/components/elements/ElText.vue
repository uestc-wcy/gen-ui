<template>
  <div class="el-text">
    <span v-html="formatted"></span>
    <!-- ★ 卡片内流式文本也显示光标 -->
    <span v-if="data.streaming" class="in-card-cursor">▌</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ data: Object })

const formatted = computed(() => {
  let text = props.data.content || ''
  text = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  return text.replace(/\n/g, '<br>')
})
</script>

<style scoped>
.el-text { font-size: 14px; color: #333; line-height: 1.7; word-break: break-word; }

/* ★ 卡片内的流式光标 */
.in-card-cursor {
  display: inline;
  color: inherit;
  font-weight: 300;
  animation: cursorBlink 0.7s step-end infinite;
  margin-left: 1px;
}
@keyframes cursorBlink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
</style>
