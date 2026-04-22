<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  thinking: string
}>()

const expanded = ref(false)
</script>

<template>
  <div class="thinking-panel" v-if="thinking">
    <div class="thinking-header" @click="expanded = !expanded">
      <svg class="icon" :class="{ expanded }" width="12" height="12" viewBox="0 0 12 12" fill="none">
        <path d="M3 4.5L6 7.5L9 4.5" stroke="#595959" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <span>思考过程</span>
    </div>
    <div v-show="expanded" class="thinking-content">
      <pre>{{ thinking }}</pre>
    </div>
  </div>
</template>

<style scoped>
.thinking-panel {
  margin-bottom: 8px;
  border-radius: 6px;
  overflow: hidden;
}

.thinking-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: #f0f0f0;
  cursor: pointer;
  user-select: none;
  font-size: 13px;
  color: #595959;
}

.thinking-header:hover {
  background: #e8e8e8;
}

.icon {
  transition: transform 0.2s;
}

.icon.expanded {
  transform: rotate(180deg);
}

.thinking-content {
  padding: 10px 12px;
  background: #f5f5f5;
  border-left: 2px solid #d9d9d9;
}

.thinking-content pre {
  font-size: 13px;
  color: #666666;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: inherit;
  margin: 0;
}
</style>
