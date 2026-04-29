<script setup lang="ts">
import { computed } from 'vue'
import ThinkingPanel from './ThinkingPanel.vue'
import TagListPanel from './TagListPanel.vue'
import SuggestedQuestions from './SuggestedQuestions.vue'
import type { ChatMessage } from '@/api/mock'

const props = defineProps<{
  message: ChatMessage
}>()

const emit = defineEmits<{
  (e: 'selectTag', payload: { index: number; tagName: string }): void
  (e: 'suggestClick', question: string): void
}>()

const isUser = computed(() => props.message.role === 'user')
const isAssistant = computed(() => props.message.role === 'assistant')
</script>

<template>
  <div class="message-row" :class="{ user: isUser, assistant: isAssistant }">
    <div class="avatar" v-if="isAssistant">
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
        <rect width="32" height="32" rx="8" fill="#1677ff"/>
        <path d="M10 20C10 16 14 14 16 14C18 14 22 16 22 20" stroke="white" stroke-width="2" stroke-linecap="round"/>
        <circle cx="12" cy="12" r="1.5" fill="white"/>
        <circle cx="20" cy="12" r="1.5" fill="white"/>
      </svg>
    </div>
    <div class="message-content">
      <ThinkingPanel v-if="message.thinking" :thinking="message.thinking" />
      <div class="bubble" :class="message.role">
        <div v-if="message.type === 'tag_list' && message.data?.display_tags">
          <div class="text-content">{{ message.content }}</div>
          <TagListPanel
            :tags="message.data.display_tags"
            @select="(payload) => emit('selectTag', payload)"
          />
        </div>
        <div v-else-if="message.type === 'tag_detail' && message.data?.tag_detail">
          <div class="tag-detail-card">
            <div class="tag-title">【{{ message.data.tag_detail.tagName }}】</div>
            <div class="tag-field"><span class="label">业务含义：</span>{{ message.data.tag_detail.businessMeaning }}</div>
            <div class="tag-field"><span class="label">业务口径：</span>{{ message.data.tag_detail.businessCaliber }}</div>
            <div class="tag-field"><span class="label">适用场景：</span>{{ message.data.tag_detail.applicableScenario }}</div>
            <div class="tag-field"><span class="label">所属客群：</span>{{ message.data.tag_detail.audience }}</div>
            <div class="tag-field"><span class="label">客户领域：</span>{{ message.data.tag_detail.category }} / {{ message.data.tag_detail.subCategory }}</div>
          </div>
        </div>
        <div v-else-if="message.type === 'case_list' && message.data?.cases">
          <div class="text-content">{{ message.content }}</div>
          <div class="case-list">
            <div v-for="c in message.data.cases" :key="c.id" class="case-card">
              <div class="case-name"><span v-if="c.index">{{ c.index }}. </span>{{ c.caseName }}（{{ c.targetAudience }}）</div>
              <div class="case-meta">目标：{{ c.marketingGoal }} | 渠道：{{ c.channel }} | 转化率：{{ c.conversionRate }}%</div>
              <div class="case-tags">
                <span v-for="(t, i) in c.tags" :key="i" class="case-tag">{{ t.tagName }} {{ t.tagCondition || t.condition }}</span>
              </div>
            </div>
          </div>
        </div>
        <div v-else-if="message.type === 'case_detail' && message.data?.case_detail">
          <div class="case-detail-card">
            <div class="case-name">{{ message.data.case_detail.caseName }}（{{ message.data.case_detail.targetAudience }}）</div>
            <div class="case-meta">目标：{{ message.data.case_detail.marketingGoal }} | 渠道：{{ message.data.case_detail.channel }} | 转化率：{{ message.data.case_detail.conversionRate }}%</div>
            <div v-if="message.data.case_detail.caseDesc" class="case-desc">{{ message.data.case_detail.caseDesc }}</div>
            <div class="case-detail-tags">
              <div v-for="(t, i) in message.data.case_detail.tags" :key="i" class="case-detail-tag">
                <div class="case-detail-tag-name">{{ i + 1 }}. {{ t.tagName }}</div>
                <div class="case-detail-tag-field"><span class="label">筛选条件：</span>{{ t.tagCondition }}</div>
                <div v-if="t.reason" class="case-detail-tag-field"><span class="label">支撑原因：</span>{{ t.reason }}</div>
              </div>
            </div>
          </div>
        </div>
        <div v-else-if="message.type === 'estimate' && message.data?.estimate">
          <div class="estimate-card">
            <div class="estimate-row"><span class="label">估算人数：</span><span class="highlight">{{ message.data.estimate.totalUsers.toLocaleString() }}</span> 人</div>
            <div class="estimate-row"><span class="label">占客群比例：</span>{{ message.data.estimate.percentage }}</div>
            <pre class="sql-block">{{ message.data.estimate.estimateSql }}</pre>
            <div class="mock-note">{{ message.data.estimate.note }}</div>
          </div>
        </div>
        <div v-else class="text-content">{{ message.content }}</div>
      </div>
      <SuggestedQuestions
        v-if="message.data?.suggestions"
        :questions="message.data.suggestions"
        @click="(q) => emit('suggestClick', q)"
      />
    </div>
  </div>
</template>

<style scoped>
.message-row {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
  animation: fadeIn 0.3s ease;
}

.message-row.user {
  flex-direction: row-reverse;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.avatar {
  flex-shrink: 0;
  margin-top: 4px;
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
}

.message-row.user .message-content {
  align-items: flex-end;
}

.bubble {
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-word;
}

.bubble.user {
  background: #1677ff;
  color: #fff;
}

.bubble.assistant {
  background: #fff;
  color: #262626;
  border: 1px solid #e8e8e8;
}

.text-content {
  white-space: pre-wrap;
}

.tag-detail-card {
  background: #fafafa;
  border-radius: 8px;
  padding: 12px 16px;
}

.tag-title {
  font-size: 15px;
  font-weight: 600;
  color: #1677ff;
  margin-bottom: 10px;
}

.tag-field {
  font-size: 13px;
  line-height: 1.8;
  color: #434343;
}

.tag-field .label {
  font-weight: 500;
  color: #262626;
}

.case-list {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.case-card,
.case-detail-card {
  background: #fafafa;
  border-radius: 8px;
  padding: 10px 14px;
  border-left: 3px solid #1677ff;
}

.case-name {
  font-weight: 600;
  font-size: 14px;
  color: #262626;
  margin-bottom: 4px;
}

.case-meta {
  font-size: 12px;
  color: #8c8c8c;
  margin-bottom: 6px;
}

.case-desc {
  font-size: 13px;
  color: #595959;
  margin: 8px 0;
}

.case-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.case-tag {
  font-size: 12px;
  padding: 2px 8px;
  background: #e6f7ff;
  color: #096dd9;
  border-radius: 4px;
}

.case-detail-tags {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
}

.case-detail-tag {
  background: #fff;
  border-radius: 6px;
  padding: 8px 10px;
  border: 1px solid #e8e8e8;
}

.case-detail-tag-name {
  font-size: 13px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 4px;
}

.case-detail-tag-field {
  font-size: 12px;
  color: #595959;
  line-height: 1.7;
}

.estimate-card {
  background: #fafafa;
  border-radius: 8px;
  padding: 12px 16px;
}

.estimate-row {
  font-size: 14px;
  margin-bottom: 8px;
}

.estimate-row .highlight {
  font-size: 20px;
  font-weight: 700;
  color: #1677ff;
}

.sql-block {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 10px 12px;
  border-radius: 6px;
  font-size: 12px;
  overflow-x: auto;
  margin: 8px 0;
}

.mock-note {
  font-size: 12px;
  color: #8c8c8c;
}
</style>
