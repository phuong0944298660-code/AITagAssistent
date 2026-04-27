<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  tags: { index: number; tagName: string; subCategory: string }[]
}>()

const emit = defineEmits<{
  (e: 'select', payload: { index: number; tagName: string }): void
}>()

function handleSelect(index: number, tagName: string) {
  emit('select', { index, tagName })
}

const groupedTags = computed(() => {
  const map = new Map<string, typeof props.tags>()
  for (const tag of props.tags) {
    if (!map.has(tag.subCategory)) {
      map.set(tag.subCategory, [])
    }
    map.get(tag.subCategory)!.push(tag)
  }
  return Array.from(map.entries()).map(([subCategory, tags]) => ({
    subCategory,
    tags
  }))
})
</script>

<template>
  <div class="tag-list-panel">
    <div class="tag-group" v-for="group in groupedTags" :key="group.subCategory">
      <div class="group-title">{{ group.subCategory }}</div>
      <div class="tag-buttons">
        <button
          v-for="(tag, i) in group.tags"
          :key="tag.index ?? i"
          class="tag-btn"
          @click="handleSelect(tag.index ?? (i + 1), tag.tagName)"
        >
          <span class="tag-index">{{ tag.index ?? (i + 1) }}.</span>
          {{ tag.tagName }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tag-list-panel {
  margin: 8px 0;
}

.tag-group {
  margin-bottom: 12px;
}

.group-title {
  font-size: 13px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 8px;
  padding-left: 4px;
}

.tag-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  background: #ffffff;
  border: 1px solid #d9d9d9;
  border-radius: 6px;
  font-size: 13px;
  color: #262626;
  cursor: pointer;
  transition: all 0.2s;
  text-align: left;
}

.tag-btn:hover {
  border-color: #409eff;
  color: #409eff;
  background: #f0f9ff;
}

.tag-index {
  font-weight: 600;
  color: #8c8c8c;
}
</style>
