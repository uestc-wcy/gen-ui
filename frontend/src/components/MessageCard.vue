<template>
  <div class="message-card card-enter" :class="{ 'card-loading': cardState.loading }">
    <!-- Header -->
    <div class="card-header" :class="'header-' + cardState.header.template">
      <span class="header-text">{{ cardState.header.title }}</span>
      <!-- 加载中指示器 -->
      <span v-if="cardState.loading" class="header-loading">
        <span class="dot" /><span class="dot" /><span class="dot" />
      </span>
    </div>

    <!-- Body -->
    <div class="card-body">
      <!-- 元素列表：带入场动画 -->
      <transition-group name="element-fade" tag="div" class="elements-wrapper">
        <component
          v-for="(el, i) in cardState.elements"
          :key="i"
          :is="componentMap[el.type] || ElText"
          :data="el"
        />
      </transition-group>

      <!-- 骨架屏：卡片 loading 时显示 -->
      <div v-if="cardState.loading" class="skeleton-lines">
        <div class="skeleton-line" style="width:80%" />
        <div class="skeleton-line" style="width:60%" />
        <div class="skeleton-line" style="width:90%" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { markRaw } from 'vue'
import ElText from './elements/ElText.vue'
import ElDivider from './elements/ElDivider.vue'
import ElButton from './elements/ElButton.vue'

// ★ 组件映射表
const componentMap = {
  text:    markRaw(ElText),
  divider: markRaw(ElDivider),
  button:  markRaw(ElButton),
}

/**
 * ★ 纯展示组件：所有状态通过 prop 传入
 * 不再需要 defineExpose，不再需要内部 reactive 状态
 * 不再需要 ref 调用，彻底消除 markRaw/proxy 问题
 */
defineProps({
  cardState: { type: Object, required: true }
})
</script>

<style scoped>
.message-card {
  width: 100%; max-width: 400px;
  border-radius: 12px; overflow: hidden;
  box-shadow: 0 2px 16px rgba(0,0,0,0.06);
  background: #fff; margin: 8px 0;
  border: 1px solid #f0f0f0;
}
.card-enter { animation: cardIn 0.4s cubic-bezier(0.16, 1, 0.3, 1); }
@keyframes cardIn {
  from { opacity: 0; transform: translateY(16px) scale(0.96); }
  to   { opacity: 1; transform: translateY(0) scale(1); }
}

/* ── Header ── */
.card-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 11px 16px; color: #fff;
  font-weight: 600; font-size: 14px;
}
.header-blue   { background: linear-gradient(135deg, #1565c0, #42a5f5); }
.header-green  { background: linear-gradient(135deg, #2e7d32, #66bb6a); }
.header-orange { background: linear-gradient(135deg, #e65100, #ffa726); }
.header-loading { display: flex; gap: 4px; }
.dot {
  width: 5px; height: 5px; border-radius: 50%;
  background: rgba(255,255,255,0.6);
  animation: dotPulse 1.2s ease-in-out infinite;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes dotPulse {
  0%, 100% { opacity: 0.3; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1.2); }
}

/* ── Body ── */
.card-body { padding: 12px 16px; }
.elements-wrapper { display: flex; flex-direction: column; gap: 3px; }

/* ★ 元素入场动画 */
.element-fade-enter-active {
  transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
}
.element-fade-enter-from {
  opacity: 0;
  transform: translateX(-12px);
}

/* ── 骨架屏 ── */
.skeleton-lines { display: flex; flex-direction: column; gap: 8px; padding: 4px 0; }
.skeleton-line {
  height: 14px; border-radius: 6px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}
@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
</style>
