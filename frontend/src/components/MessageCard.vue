<template>
  <div class="message-card card-enter">
    <div class="card-header" :class="'header-' + card.header.template">
      {{ card.header.title }}
    </div>
    <div class="card-body">
      <component
          v-for="(el, i) in card.elements"
          :key="i"
          :is="componentMap[el.type] || ElText"
          :data="el"
      />
    </div>
  </div>
</template>

<script setup>
import {markRaw} from 'vue'
import ElText from './elements/ElText.vue'
import ElDivider from './elements/ElDivider.vue'
import ElButton from './elements/ElButton.vue'

defineProps({card: {type: Object, required: true}})

// 🔑 组件映射表 = Coze 客户端的渲染器注册表
const componentMap = {
  text: markRaw(ElText),
  divider: markRaw(ElDivider),
  button: markRaw(ElButton),
}
</script>

<style scoped>
.message-card {
  width: 100%;
  max-width: 380px;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 16px rgba(0, 0, 0, 0.06);
  background: #fff;
  margin: 8px 0;
  border: 1px solid #f0f0f0;
}

.card-enter {
  animation: cardIn 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes cardIn {
  from {
    opacity: 0;
    transform: translateY(16px) scale(0.96);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.card-header {
  padding: 11px 16px;
  color: #fff;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 0.3px;
}

.header-blue {
  background: linear-gradient(135deg, #1565c0, #42a5f5);
}

.header-green {
  background: linear-gradient(135deg, #2e7d32, #66bb6a);
}

.header-orange {
  background: linear-gradient(135deg, #e65100, #ffa726);
}

.card-body {
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
</style>
