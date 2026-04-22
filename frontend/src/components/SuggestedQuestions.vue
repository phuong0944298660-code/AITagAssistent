<script setup lang="ts">
const props = defineProps<{
  questions: string[]
}>()

const emit = defineEmits<{
  (e: 'click', question: string): void
}>()

function handleClick(q: string) {
  emit('click', q)
}
</script>

<template>
  <div class="suggested-questions" v-if="questions.length">
    <div class="sq-label">您可能会问：</div>
    <div class="sq-list">
      <button
        v-for="(q, i) in questions"
        :key="i"
        class="sq-btn"
        @click="handleClick(q)"
      >
        {{ q }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.suggested-questions {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #e8e8e8;
}

.sq-label {
  font-size: 12px;
  color: #8c8c8c;
  margin-bottom: 8px;
}

.sq-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sq-btn {
  padding: 6px 12px;
  background: #f5f5f5;
  border: 1px solid #e8e8e8;
  border-radius: 16px;
  font-size: 13px;
  color: #595959;
  cursor: pointer;
  transition: all 0.2s;
}

.sq-btn:hover {
  background: #e6f7ff;
  border-color: #91d5ff;
  color: #096dd9;
}
</style>
