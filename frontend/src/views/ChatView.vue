<script setup lang="ts">
import { ref, nextTick, computed } from 'vue'
import ChatMessage from '@/components/ChatMessage.vue'
import type { ChatMessage as ChatMessageType } from '@/api/mock'
import { generateSessionId, mockSuggestions } from '@/api/mock'
import { sendChat } from '@/api/index'

interface Session {
  id: string
  title: string
  messages: ChatMessageType[]
  updatedAt: number
}

const sidebarCollapsed = ref(false)

const sessions = ref<Session[]>([
  {
    id: generateSessionId(),
    title: '投诉标签查询',
    messages: [],
    updatedAt: Date.now()
  },
  {
    id: generateSessionId(),
    title: '5G套餐推广案例',
    messages: [],
    updatedAt: Date.now() - 3600000
  },
  {
    id: generateSessionId(),
    title: '人群估算测试',
    messages: [],
    updatedAt: Date.now() - 86400000
  }
])

const sessionId = ref(generateSessionId())
const threadId = ref<string | undefined>(undefined)
const messages = ref<ChatMessageType[]>([
  {
    id: 'welcome',
    role: 'assistant',
    content: '您好，我是 DMP 标签问答助手。\n\n我可以帮您：\n1. 查询标签资产信息（含义、口径、适用场景）\n2. 查询历史营销案例及所用标签\n3. 根据营销目标推荐合适的标签\n4. 估算标签组合的人群规模\n\n请问有什么可以帮您的？',
    type: 'text',
    data: { suggestions: mockSuggestions }
  }
])
const inputValue = ref('')
const loading = ref(false)
const messagesEnd = ref<HTMLDivElement | null>(null)

function scrollToBottom() {
  nextTick(() => {
    messagesEnd.value?.scrollIntoView({ behavior: 'smooth' })
  })
}

function generateId() {
  return `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function getSessionTitle(msgs: ChatMessageType[]): string {
  const firstUser = msgs.find(m => m.role === 'user')
  if (firstUser) {
    const text = firstUser.content.slice(0, 20)
    return text.length < firstUser.content.length ? text + '...' : text
  }
  return '新会话'
}

function buildHistory(msgs: ChatMessageType[]): string {
  // Build last 3 turns of history for intent classifier
  const recent = msgs.slice(-6)
  return recent.map(m => `${m.role}: ${m.content}`).join('\n')
}

function getSuggestions(intent: string, type: string, serverSuggestions?: string[]): string[] {
  if (serverSuggestions?.length) {
    return serverSuggestions
  }
  if (type === 'clarify') {
    return ['后付费', '预付费', '家宽']
  }
  if (intent === 'tag_qa') {
    return ['这个标签的业务口径是什么？', '还有哪些类似的标签？', '这个标签在营销案例中怎么用的？']
  }
  if (intent === 'tag_recommend') {
    return ['再推荐一些', '查看详情', '用这个标签组合估算人群']
  }
  if (intent === 'case_query') {
    return ['查看某个案例用了哪些标签', '还有其他的吗？', '用这个标签组合估算人群']
  }
  if (intent === 'case_detail' || type === 'case_detail') {
    return ['用这些标签估算人群', '推荐类似案例', '解释第1个标签']
  }
  return ['投诉标签有哪些？', '查询5G推广的案例', '我想做一个套餐推广']
}

async function sendMessage(text: string) {
  if (!text.trim()) return

  messages.value.push({
    id: generateId(),
    role: 'user',
    content: text,
    type: 'text'
  })
  inputValue.value = ''
  scrollToBottom()

  loading.value = true

  try {
    const resp = await sendChat({
      text,
      history: buildHistory(messages.value),
      session_id: threadId.value || sessionId.value
    })

    // Update thread_id from agent response
    if (resp.thread_id) {
      threadId.value = resp.thread_id
    }

    const reply: ChatMessageType = {
      id: generateId(),
      role: 'assistant',
      content: resp.content || '',
      type: resp.type as any,
      data: {
        sources: resp.sources,
        thread_id: resp.thread_id,
        l3_summary: resp.l3_summary,
        display_tags: resp.type === 'tag_list' ? resp.display_tags : undefined,
        cases: resp.type === 'case_list' ? resp.cases : undefined,
        tag_detail: resp.type === 'tag_detail' ? resp.tag_detail : undefined,
        case_detail: resp.type === 'case_detail' ? resp.case_detail : undefined,
        suggestions: getSuggestions(resp.intent, resp.type, resp.suggestions)
      }
    }

    messages.value.push(reply)
  } catch (err: any) {
    messages.value.push({
      id: generateId(),
      role: 'assistant',
      content: '请求失败，请稍后重试。' + (err.message ? ` (${err.message})` : ''),
      type: 'text'
    })
  } finally {
    loading.value = false
    scrollToBottom()

    const current = sessions.value.find(s => s.id === sessionId.value)
    if (current) {
      current.title = getSessionTitle(messages.value)
      current.updatedAt = Date.now()
    }
  }
}

function handleSelectTag(payload: { index: number; tagName: string }) {
  if (!payload || payload.index == null) return
  sendMessage(`${payload.index}. ${payload.tagName}`)
}

function handleSuggestClick(question: string) {
  sendMessage(question)
}

function newSession() {
  const newId = generateSessionId()
  sessionId.value = newId
  threadId.value = undefined
  sessions.value.unshift({
    id: newId,
    title: '新会话',
    messages: [],
    updatedAt: Date.now()
  })
  messages.value = [
    {
      id: 'welcome',
      role: 'assistant',
      content: '您好，我是 DMP 标签问答助手。\n\n我可以帮您：\n1. 查询标签资产信息（含义、口径、适用场景）\n2. 查询历史营销案例及所用标签\n3. 根据营销目标推荐合适的标签\n4. 估算标签组合的人群规模\n\n请问有什么可以帮您的？',
      type: 'text',
      data: { suggestions: mockSuggestions }
    }
  ]
}

function switchSession(id: string) {
  if (id === sessionId.value) return
  const target = sessions.value.find(s => s.id === id)
  if (target) {
    sessionId.value = id
    threadId.value = undefined
    messages.value = target.messages.length > 0 ? target.messages : [
      {
        id: 'welcome',
        role: 'assistant',
        content: `继续：${target.title}\n\n请问有什么可以帮您的？`,
        type: 'text'
      }
    ]
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage(inputValue.value)
  }
}

const timeLabel = (ts: number) => {
  const now = Date.now()
  const diff = now - ts
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return `${Math.floor(diff / 86400000)}天前`
}
</script>

<template>
  <div class="app-layout" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
    <!-- 左侧边栏 -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <button class="toggle-btn" @click="sidebarCollapsed = !sidebarCollapsed" title="收起/展开">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
            <path d="M3 4.5H15M3 9H15M3 13.5H15" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
        </button>
        <button class="new-chat-btn" @click="newSession" title="新建会话">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
            <path d="M8 1V15M1 8H15" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
        </button>
      </div>

      <div class="sidebar-content">
        <div class="nav-section">
          <router-link to="/" class="nav-item" :class="{ active: $route.path === '/' }" @click="sidebarCollapsed = false">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" class="nav-icon">
              <path d="M14 8C14 11.3137 11.3137 14 8 14C4.68629 14 2 11.3137 2 8C2 4.68629 4.68629 2 8 2C11.3137 2 14 4.68629 14 8Z" stroke="currentColor" stroke-width="1.2"/>
              <path d="M5 8.5L7 10.5L11 6.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            <span class="nav-label">对话助手</span>
          </router-link>
          <router-link to="/tags" class="nav-item" :class="{ active: $route.path === '/tags' }" @click="sidebarCollapsed = false">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" class="nav-icon">
              <circle cx="7" cy="7" r="5.5" stroke="currentColor" stroke-width="1.2"/>
              <path d="M11 11L14 14" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
            <span class="nav-label">标签检索</span>
          </router-link>
          <router-link to="/cases" class="nav-item" :class="{ active: $route.path === '/cases' }" @click="sidebarCollapsed = false">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" class="nav-icon">
              <path d="M3 3H13V13H3V3Z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
              <path d="M6 7H10" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <path d="M6 10H10" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
            <span class="nav-label">案例库</span>
          </router-link>
        </div>

        <div class="session-section-title">最近会话</div>
        <div class="session-list">
          <div
            v-for="s in sessions"
            :key="s.id"
            class="session-item"
            :class="{ active: s.id === sessionId }"
            @click="switchSession(s.id)"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" class="session-icon">
              <path d="M14 8C14 11.3137 11.3137 14 8 14C4.68629 14 2 11.3137 2 8C2 4.68629 4.68629 2 8 2C11.3137 2 14 4.68629 14 8Z" stroke="currentColor" stroke-width="1.2"/>
              <path d="M5 8.5L7 10.5L11 6.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            <div class="session-info">
              <div class="session-title">{{ s.title }}</div>
              <div class="session-time">{{ timeLabel(s.updatedAt) }}</div>
            </div>
          </div>
        </div>
      </div>
    </aside>

    <!-- 主内容区 -->
    <main class="main-content">
      <header class="chat-header">
        <div class="header-left">
          <svg width="28" height="28" viewBox="0 0 32 32" fill="none">
            <rect width="32" height="32" rx="8" fill="#1677ff"/>
            <path d="M10 20C10 16 14 14 16 14C18 14 22 16 22 20" stroke="white" stroke-width="2" stroke-linecap="round"/>
            <circle cx="12" cy="12" r="1.5" fill="white"/>
            <circle cx="20" cy="12" r="1.5" fill="white"/>
          </svg>
          <span class="title">DMP 标签问答助手</span>
        </div>
      </header>

      <div class="messages-area">
        <div class="messages-container">
          <ChatMessage
            v-for="msg in messages"
            :key="msg.id"
            :message="msg"
            @select-tag="handleSelectTag"
            @suggest-click="handleSuggestClick"
          />

          <div v-if="loading" class="loading-row">
            <div class="avatar">
              <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
                <rect width="32" height="32" rx="8" fill="#1677ff"/>
                <path d="M10 20C10 16 14 14 16 14C18 14 22 16 22 20" stroke="white" stroke-width="2" stroke-linecap="round"/>
                <circle cx="12" cy="12" r="1.5" fill="white"/>
                <circle cx="20" cy="12" r="1.5" fill="white"/>
              </svg>
            </div>
            <div class="loading-bubble">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
            </div>
          </div>

          <div ref="messagesEnd"></div>
        </div>
      </div>

      <div class="input-area">
        <div class="input-wrapper">
          <textarea
            v-model="inputValue"
            class="chat-input"
            placeholder="请输入您的问题..."
            rows="1"
            @keydown="onKeydown"
            @input="(e) => {
              const target = e.target as HTMLTextAreaElement
              target.style.height = 'auto'
              target.style.height = target.scrollHeight + 'px'
            }"
          ></textarea>
          <button
            class="send-btn"
            :disabled="!inputValue.trim() || loading"
            @click="sendMessage(inputValue)"
          >
            <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
              <path d="M16.5 1.5L8.25 16.5L6 9L1.5 6L16.5 1.5Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M6 9L16.5 1.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
        <div class="input-hint">Enter 发送，Shift+Enter 换行</div>
      </div>
    </main>
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  width: 100vw;
  height: 100vh;
  background: #f5f7fa;
}

/* 左侧边栏 */
.sidebar {
  width: 260px;
  min-width: 260px;
  background: #fff;
  border-right: 1px solid #e8e8e8;
  display: flex;
  flex-direction: column;
  transition: all 0.25s ease;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  flex-shrink: 0;
}

.toggle-btn,
.new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: #595959;
  cursor: pointer;
  transition: all 0.2s;
}

.toggle-btn:hover,
.new-chat-btn:hover {
  background: #f5f5f5;
  color: #262626;
}

.sidebar-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px 10px;
}

.nav-section {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: 12px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s;
  color: #434343;
  text-decoration: none;
  font-size: 13px;
}

.nav-item:hover {
  background: #f5f5f5;
  color: #262626;
}

.nav-item.active {
  background: #e6f7ff;
  color: #096dd9;
  font-weight: 500;
}

.nav-icon {
  flex-shrink: 0;
  opacity: 0.6;
}

.nav-item.active .nav-icon {
  opacity: 1;
}

.session-section-title {
  font-size: 11px;
  color: #8c8c8c;
  font-weight: 500;
  padding: 0 12px;
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.session-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s;
  color: #434343;
}

.session-item:hover {
  background: #f5f5f5;
}

.session-item.active {
  background: #e6f7ff;
  color: #096dd9;
}

.session-icon {
  flex-shrink: 0;
  opacity: 0.6;
}

.session-item.active .session-icon {
  opacity: 1;
}

.session-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.session-title {
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-time {
  font-size: 11px;
  color: #8c8c8c;
}

.session-item.active .session-time {
  color: #69b1ff;
}

/* 收起状态 */
.app-layout.sidebar-collapsed .sidebar {
  width: 0;
  min-width: 0;
  overflow: hidden;
  border-right: none;
}

/* 主内容区 */
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: #fff;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  border-bottom: 1px solid #e8e8e8;
  background: #fff;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.title {
  font-size: 16px;
  font-weight: 600;
  color: #262626;
}

.messages-area {
  flex: 1;
  overflow-y: auto;
  display: flex;
  justify-content: center;
  align-items: flex-start;
}

.messages-container {
  width: 100%;
  max-width: 800px;
  padding: 16px 20px;
}

.loading-row {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
  animation: fadeIn 0.3s ease;
}

.loading-bubble {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 12px 16px;
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 12px;
}

.dot {
  width: 6px;
  height: 6px;
  background: #bfbfbf;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.dot:nth-child(1) { animation-delay: -0.32s; }
.dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); }
  40% { transform: scale(1); }
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.input-area {
  padding: 12px 20px 20px;
  border-top: 1px solid #e8e8e8;
  background: #fff;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.input-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  max-width: 800px;
  padding: 10px 14px;
  background: #f5f5f5;
  border-radius: 12px;
  border: 1px solid transparent;
  transition: border-color 0.2s, background 0.2s;
}

.input-wrapper:focus-within {
  border-color: #1677ff;
  background: #fff;
}

.chat-input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 14px;
  line-height: 1.5;
  resize: none;
  max-height: 120px;
  min-height: 22px;
  padding: 4px 0;
  color: #262626;
  font-family: inherit;
}

.chat-input::placeholder {
  color: #bfbfbf;
}

.send-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  background: #1677ff;
  border: none;
  border-radius: 8px;
  color: #fff;
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.2s;
}

.send-btn:hover:not(:disabled) {
  background: #4096ff;
}

.send-btn:disabled {
  background: #bfbfbf;
  cursor: not-allowed;
}

.input-hint {
  text-align: center;
  font-size: 11px;
  color: #bfbfbf;
  margin-top: 6px;
  width: 100%;
}

/* 响应式 */
@media (max-width: 768px) {
  .sidebar {
    position: absolute;
    z-index: 100;
    height: 100%;
    box-shadow: 2px 0 8px rgba(0,0,0,0.08);
  }

  .app-layout.sidebar-collapsed .sidebar {
    width: 0;
    box-shadow: none;
  }
}
</style>
