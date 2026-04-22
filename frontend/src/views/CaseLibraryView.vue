<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { listCases, type CaseItem } from '@/api/index'

const cases = ref<CaseItem[]>([])
const loading = ref(false)
const error = ref('')
const expandedCaseId = ref<number | null>(null)

async function fetchCases() {
  loading.value = true
  error.value = ''
  try {
    const resp = await listCases()
    cases.value = resp.cases || []
  } catch (err: any) {
    error.value = err.message || '加载失败'
    cases.value = []
  } finally {
    loading.value = false
  }
}

onMounted(fetchCases)

function toggleExpand(id: number) {
  expandedCaseId.value = expandedCaseId.value === id ? null : id
}
</script>

<template>
  <div class="case-library-page">
    <nav class="top-nav">
      <router-link to="/" class="back-link">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
          <path d="M10 12L6 8L10 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        返回对话
      </router-link>
      <span class="nav-separator">/</span>
      <span class="nav-current">案例库</span>
    </nav>

    <header class="page-header">
      <h1 class="page-title">营销案例库</h1>
      <p class="page-desc">查询历史营销案例及所使用的标签组合</p>
    </header>

    <div v-if="loading" class="loading-state">加载中...</div>
    <div v-else-if="error" class="error-state">{{ error }}</div>

    <div class="case-list">
      <div
        v-for="c in cases"
        :key="c.id"
        class="case-card"
        :class="{ expanded: expandedCaseId === c.id }"
      >
        <div class="case-header" @click="toggleExpand(c.id)">
          <div class="case-header-left">
            <div class="case-name">{{ c.caseName }}</div>
            <div class="case-meta-row">
              <span class="meta-badge audience">{{ c.targetAudience }}</span>
              <span class="meta-badge goal">{{ c.marketingGoal }}</span>
              <span class="meta-badge channel">{{ c.channel }}</span>
            </div>
          </div>
          <div class="case-header-right">
            <span class="conversion-rate">转化率 {{ c.conversionRate }}%</span>
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              class="expand-icon"
              :class="{ rotated: expandedCaseId === c.id }"
            >
              <path d="M4 6L8 10L12 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
        </div>

        <div v-if="expandedCaseId === c.id" class="case-detail">
          <div v-if="c.caseDesc" class="detail-section">
            <div class="detail-label">案例描述</div>
            <div class="detail-text">{{ c.caseDesc }}</div>
          </div>
          <div class="detail-section">
            <div class="detail-label">所用标签</div>
            <div class="tag-list">
              <div v-for="(t, i) in c.tags" :key="i" class="detail-tag">
                <span class="tag-name">{{ t.tagName }}</span>
                <span class="tag-condition">{{ t.tagCondition }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="cases.length === 0 && !loading && !error" class="empty-state">
      暂无案例数据
    </div>
  </div>
</template>

<style scoped>
.case-library-page {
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

.loading-state,
.error-state {
  padding: 40px;
  text-align: center;
  font-size: 14px;
  color: #8c8c8c;
}

.error-state {
  color: #ff4d4f;
}

.case-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.case-card {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8e8e8;
  overflow: hidden;
  transition: box-shadow 0.2s;
}

.case-card:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.case-card.expanded {
  border-color: #1677ff;
}

.case-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  cursor: pointer;
  transition: background 0.15s;
}

.case-header:hover {
  background: #f5f7fa;
}

.case-header-left {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.case-name {
  font-size: 15px;
  font-weight: 600;
  color: #262626;
}

.case-meta-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.meta-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.meta-badge.audience {
  background: #e6f7ff;
  color: #096dd9;
}

.meta-badge.goal {
  background: #f6ffed;
  color: #389e0d;
}

.meta-badge.channel {
  background: #fff7e6;
  color: #d46b08;
}

.case-header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.conversion-rate {
  font-size: 14px;
  font-weight: 600;
  color: #1677ff;
}

.expand-icon {
  color: #8c8c8c;
  transition: transform 0.2s;
}

.expand-icon.rotated {
  transform: rotate(180deg);
}

.case-detail {
  padding: 0 20px 16px;
  border-top: 1px solid #f0f0f0;
  animation: slideDown 0.2s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.detail-section {
  padding-top: 12px;
}

.detail-label {
  font-size: 12px;
  color: #8c8c8c;
  font-weight: 500;
  margin-bottom: 8px;
}

.detail-text {
  font-size: 13px;
  color: #434343;
  line-height: 1.6;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.detail-tag {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #f5f5f5;
  border-radius: 8px;
  font-size: 13px;
}

.tag-name {
  color: #262626;
  font-weight: 500;
}

.tag-condition {
  color: #1677ff;
  font-weight: 600;
  background: #e6f7ff;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.empty-state {
  padding: 40px;
  text-align: center;
  color: #8c8c8c;
  font-size: 14px;
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8e8e8;
}

@media (max-width: 768px) {
  .case-library-page {
    padding: 16px;
  }

  .case-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .case-header-right {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
