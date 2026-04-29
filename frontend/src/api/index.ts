import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Chat
export interface ChatRequest {
  text: string
  history?: string
  session_id?: string
}

export interface ChatResponse {
  intent: string
  type: string
  content: string
  sources?: any[]
  thread_id?: string
  l3_summary?: string
  slots?: Record<string, any>
  display_tags?: TagItem[]
  cases?: CaseItem[]
  tag_detail?: Record<string, any>
  case_detail?: CaseItem & { tags?: Array<{ tagName: string; tagCondition: string; reason?: string }> }
  suggestions?: string[]
}

export function sendChat(data: ChatRequest): Promise<ChatResponse> {
  return api.post('/chat', data, { timeout: 180000 }).then(res => res.data)
}

// Tags
export interface TagItem {
  index?: number
  tagName: string
  audience: string
  category: string
  subCategory: string
  field?: string
  tableName?: string
}

export interface TagSearchResponse {
  tags: Array<{
    tagName: string
    audience: string
    category: string
    subCategory: string
  }>
  count: number
}

export function searchTags(
  q?: string,
  audience?: string,
  category?: string
): Promise<TagSearchResponse> {
  return api
    .get('/tags', { params: { q, audience, category } })
    .then(res => res.data)
}

export function getTagDetail(name: string): Promise<any> {
  return api.get(`/tags/${encodeURIComponent(name)}`).then(res => res.data)
}

// Cases
export interface CaseItem {
  id: number
  caseName: string
  caseDesc?: string
  targetAudience: string
  marketingGoal: string
  executionDate?: string
  channel: string
  conversionRate: number
  tags?: Array<{ tagName: string; tagCondition: string }>
}

export interface CaseListResponse {
  cases: CaseItem[]
}

export function listCases(
  keyword?: string,
  audience?: string
): Promise<CaseListResponse> {
  return api
    .get('/cases', { params: { keyword, audience } })
    .then(res => res.data)
}

export function getCase(id: number): Promise<CaseItem> {
  return api.get(`/cases/${id}`).then(res => res.data)
}

// Audience Estimate
export interface TagCondition {
  tagName: string
  field?: string
  operator?: string
  value?: string
}

export interface EstimateRequest {
  audience: string
  tags: TagCondition[]
}

export interface EstimateResponse {
  totalUsers: number
  coveragePercent: number
  estimateSql: string
  fromMock: boolean
}

export function estimateAudience(data: EstimateRequest): Promise<EstimateResponse> {
  return api.post('/audience/estimate', data).then(res => res.data)
}

// Python service direct calls (for tag search when Java proxy is not ready)
const pythonApi = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

export function searchTagsDirect(
  query: string,
  audience?: string,
  category?: string,
  k: number = 50
): Promise<TagSearchResponse> {
  return pythonApi
    .post('/tags/search', { query, audience, category, k })
    .then(res => res.data)
}

export function getTagsByAudience(audience: string): Promise<{ tags: any[] }> {
  return pythonApi.get(`/tags/audience/${encodeURIComponent(audience)}`).then(res => res.data)
}
