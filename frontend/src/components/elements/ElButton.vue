<template>
  <a :href="data.url" target="_blank" class="el-button" @click.stop>
    {{ data.text }}
    <span class="btn-arrow">→</span>
  </a>
</template>
<script setup>defineProps({data: Object})</script>
<style scoped>
.el-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 16px;
  background: #f0f7ff;
  color: #1a73e8;
  text-decoration: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
  border: 1px solid #d2e3fc;
}

.el-button:hover {
  background: #d2e3fc;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(26, 115, 232, 0.15);
}

.el-button + .el-button {
  margin-top: 8px;
}

.btn-arrow {
  font-size: 16px;
  transition: transform 0.2s;
}

.el-button:hover .btn-arrow {
  transform: translateX(3px);
}
</style>
