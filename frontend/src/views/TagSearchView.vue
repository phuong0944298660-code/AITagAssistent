<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { searchTags, type TagSearchResponse } from '@/api/index'

const searchQuery = ref('')
const selectedAudience = ref('全部')
const selectedCategory = ref('全部')
const tags = ref<TagSearchResponse['tags']>([])
const loading = ref(false)
const error = ref('')

const audiences = ['全部', '后付费', '预付费', '家宽']
const categories = ['全部', '服务管理', '持有产品', '身份背景', '业务往来']

const filteredTags = computed(() => {
  let result = tags.value
  if (selectedAudience.value !== '全部') {
    result = result.filter(tag => tag.audience === selectedAudience.value)
  }
  if (selectedCategory.value !== '全部') {
    result = result.filter(tag => tag.category === selectedCategory.value)
  }
  if (searchQuery.value) {
    result = result.filter(tag => tag.tagName.includes(searchQuery.value))
  }
  return result.map((tag, idx) => ({ ...tag, index: idx + 1 }))
})

async function fetchTags() {
  loading.value = true
  error.value = ''
  try {
    const resp = await searchTags('', selectedAudience.value !== '全部' ? selectedAudience.value : undefined, selectedCategory.value !== '全部' ? selectedCategory.value : undefined)
    tags.value = resp.tags || []
  } catch (err: any) {
    error.value = err.message || '加载失败'
    tags.value = []
  } finally {
    loading.value = false
  }
}

watch([selectedAudience, selectedCategory], fetchTags, { immediate: true })

function resetFilters() {
  searchQuery.value = ''
  selectedAudience.value = '全部'
  selectedCategory.value = '全部'
}
</script>

<template>
  <div class="tag-search-page">
    <nav class="top-nav">
      <router-link to="/" class="back-link">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
          <path d="M10 12L6 8L10 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        返回对话
      </router-link>
      <span class="nav-separator">/</span>
      <span class="nav-current">标签检索</span>
    </nav>

    <header class="page-header">
      <h1 class="page-title">标签资产检索</h1>
      <p class="page-desc">搜索并浏览 DMP 标签宽表中的标签资产信息</p>
    </header>

    <div class="search-section">
      <div class="search-input-wrapper">
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none" class="search-icon">
          <circle cx="8" cy="8" r="5.5" stroke="currentColor" stroke-width="1.5"/>
          <path d="M12.5 12.5L16 16" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </svg>
        <input
          v-model="searchQuery"
          type="text"
          class="search-input"
          placeholder="输入标签名称关键词搜索..."
        />
      </div>

      <div class="filter-row">
        <div class="filter-group">
          <label class="filter-label">客群</label>
          <div class="filter-options">
            <button
              v-for="a in audiences"
              :key="a"
              class="filter-btn"
              :class="{ active: selectedAudience === a }"
              @click="selectedAudience = a"
            >
              {{ a }}
            </button>
          </div>
        </div>
        <div class="filter-group">
          <label class="filter-label">领域分类</label>
          <div class="filter-options">
            <button
              v-for="c in categories"
              :key="c"
              class="filter-btn"
              :class="{ active: selectedCategory === c }"
              @click="selectedCategory = c"
            >
              {{ c }}
            </button>
          </div>
        </div>
        <button class="reset-btn" @click="resetFilters">重置</button>
      </div>
    </div>

    <div class="result-section">
      <div class="result-header">
        <span class="result-count">共找到 {{ filteredTags.length }} 个标签</span>
        <span v-if="loading" class="loading-text">加载中...</span>
      </div>

      <div v-if="error" class="error-state">{{ error }}</div>

      <div class="tag-table">
        <div class="table-header">
          <div class="th" style="width: 60px">序号</div>
          <div class="th" style="flex: 1">标签名称</div>
          <div class="th" style="width: 100px">客群</div>
          <div class="th" style="width: 120px">一级分类</div>
          <div class="th" style="width: 120px">二级分类</div>
        </div>
        <div
          v-for="tag in filteredTags"
          :key="tag.index"
          class="table-row"
        >
          <div class="td" style="width: 60px">{{ tag.index }}</div>
          <div class="td" style="flex: 1; font-weight: 500; color: #262626">{{ tag.tagName }}</div>
          <div class="td" style="width: 100px">
            <span class="audience-badge">{{ tag.audience }}</span>
          </div>
          <div class="td" style="width: 120px">{{ tag.category }}</div>
          <div class="td" style="width: 120px">{{ tag.subCategory }}</div>
        </div>
        <div v-if="filteredTags.length === 0 && !loading && !error" class="empty-state">
          未找到匹配的标签，请调整搜索条件
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tag-search-page {
  max-width: 960px;
  margin: 0 auto;
  padding: 24px;
}

.top-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  font-size: 13px;
}

.back-link {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #595959;
  text-decoration: none;
  transition: color 0.2s;
}

.back-link:hover {
  color: #1677ff;
}

.nav-separator {
  color: #bfbfbf;
}

.nav-current {
  color: #262626;
  font-weight: 500;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 24px;
  font-weight: 600;
  color: #262626;
  margin: 0 0 8px;
}

.page-desc {
  font-size: 14px;
  color: #8c8c8c;
  margin: 0;
}

.search-section {
  background: #fff;
  border-radius: 12px;
  padding: 16px 20px;
  border: 1px solid #e8e8e8;
  margin-bottom: 16px;
}

.search-input-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: #f5f5f5;
  border-radius: 10px;
  margin-bottom: 16px;
}

.search-icon {
  color: #8c8c8c;
  flex-shrink: 0;
}

.search-input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 14px;
  color: #262626;
  font-family: inherit;
}

.search-input::placeholder {
  color: #bfbfbf;
}

.filter-row {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

.filter-label {
  font-size: 13px;
  color: #595959;
  font-weight: 500;
  white-space: nowrap;
}

.filter-options {
  display: flex;
  gap: 6px;
}

.filter-btn {
  padding: 5px 12px;
  font-size: 13px;
  border: 1px solid #e8e8e8;
  border-radius: 6px;
  background: #fff;
  color: #595959;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.filter-btn:hover {
  border-color: #1677ff;
  color: #1677ff;
}

.filter-btn.active {
  background: #e6f7ff;
  border-color: #1677ff;
  color: #096dd9;
  font-weight: 500;
}

.reset-btn {
  padding: 5px 14px;
  font-size: 13px;
  border: none;
  border-radius: 6px;
  background: #f5f5f5;
  color: #595959;
  cursor: pointer;
  transition: all 0.2s;
  margin-left: auto;
  font-family: inherit;
}

.reset-btn:hover {
  background: #e8e8e8;
  color: #262626;
}

.result-section {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8e8e8;
  overflow: hidden;
}

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  border-bottom: 1px solid #f0f0f0;
  background: #fafafa;
}

.result-count {
  font-size: 13px;
  color: #595959;
  font-weight: 500;
}

.loading-text {
  font-size: 13px;
  color: #8c8c8c;
}

.error-state {
  padding: 40px;
  text-align: center;
  color: #ff4d4f;
  font-size: 14px;
}

.tag-table {
  display: flex;
  flex-direction: column;
}

.table-header {
  display: flex;
  padding: 10px 20px;
  background: #fafafa;
  border-bottom: 1px solid #f0f0f0;
  font-size: 12px;
  color: #8c8c8c;
  font-weight: 500;
}

.table-row {
  display: flex;
  padding: 12px 20px;
  border-bottom: 1px solid #f5f5f5;
  font-size: 13px;
  color: #434343;
  transition: background 0.15s;
  align-items: center;
}

.table-row:hover {
  background: #f5f7fa;
}

.th, .td {
  padding-right: 12px;
}

.th:last-child, .td:last-child {
  padding-right: 0;
}

.audience-badge {
  display: inline-block;
  padding: 2px 8px;
  background: #e6f7ff;
  color: #096dd9;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.empty-state {
  padding: 40px;
  text-align: center;
  color: #8c8c8c;
  font-size: 14px;
}

@media (max-width: 768px) {
  .tag-search-page {
    padding: 16px;
  }

  .filter-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .reset-btn {
    margin-left: 0;
  }

  .table-header {
    display: none;
  }

  .table-row {
    flex-direction: column;
    gap: 4px;
    padding: 12px 16px;
    align-items: flex-start;
  }

  .td {
    width: auto !important;
    padding-right: 0;
  }
}
</style>
