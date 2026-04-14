<template>
  <div class="workflow-timeline">
    <div
      v-for="node in nodes"
      :key="node.id"
      class="wf-node"
      :class="node.status"
    >
      <span class="wf-icon">{{ node.icon }}</span>
      <span class="wf-name">{{ node.name }}</span>
      <!-- 运行中：旋转动画 -->
      <span v-if="node.status === 'running'" class="wf-status">
        <span class="spinner" />
      </span>
      <span v-else-if="node.status === 'done'" class="wf-status done">✅</span>
      <span v-else class="wf-status pending" />
    </div>
  </div>
</template>

<script setup>
import { reactive } from 'vue'

const props = defineProps({
  nodeDefs: { type: Array, default: () => [] }
})

const nodes = reactive(
  props.nodeDefs.map(n => ({ ...n, status: 'pending' }))
)

function startNode(id) {
  const n = nodes.find(n => n.id === id)
  if (n) n.status = 'running'
}

function endNode(id) {
  const n = nodes.find(n => n.id === id)
  if (n) n.status = 'done'
}

defineExpose({ startNode, endNode })
</script>

<style scoped>
.workflow-timeline {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  padding: 4px 0 8px;
  margin-bottom: 4px;
}
.wf-node {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 14px;
  font-size: 12px;
  background: #f5f5f5;
  border: 1px solid #e8e8e8;
  transition: all 0.3s ease;
}
.wf-node.running {
  background: #e8f0fe;
  border-color: #aecbfa;
}
.wf-node.done {
  background: #e6f4ea;
  border-color: #a8dab5;
}
.wf-icon { font-size: 13px; }
.wf-name { color: #555; }
.wf-node.done .wf-name { color: #333; }
.wf-status { display: inline-flex; align-items: center; }
.wf-status.pending { width: 12px; height: 12px; border-radius: 50%; background: #ddd; }
.wf-status.done { font-size: 11px; }

/* CSS 旋转动画 */
.spinner {
  display: inline-block;
  width: 10px; height: 10px;
  border: 2px solid #aecbfa;
  border-top-color: #1a73e8;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
