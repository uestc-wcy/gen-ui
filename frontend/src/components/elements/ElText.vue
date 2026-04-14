<template>
  <div class="el-text" v-html="formatted"></div>
</template>

<script setup>
import {computed} from 'vue'

const props = defineProps({data: Object})

// 简单的 Markdown-like 格式化
const formatted = computed(() => {
  let text = props.data.content || ''
  // 转义 HTML
  text = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  // \n → <br>
  text = text.replace(/\n/g, '<br>')
  // **bold**
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  return text
})
</script>

<style scoped>
.el-text {
  font-size: 14px;
  color: #333;
  line-height: 1.7;
  word-break: break-word;
}
</style>
