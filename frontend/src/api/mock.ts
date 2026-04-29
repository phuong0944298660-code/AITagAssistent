export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  thinking?: string
  type?: 'text' | 'clarify' | 'tag_list' | 'tag_detail' | 'case_list' | 'case_detail' | 'estimate' | 'suggested'
  data?: any
}

export const mockTagList = [
  { index: 1, tagName: '3个月内投诉工单数量', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' },
  { index: 2, tagName: '1个月内查询"账户服务误差"相关个案数量', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' },
  { index: 3, tagName: '12个月内有"漫游服务收费争议"相关投诉个案', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' },
  { index: 4, tagName: '1个月内有"漫游服务收费争议"相关查询个案', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' },
  { index: 5, tagName: '24个月内查询"漫游服务收费争议"相关个案数量', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' },
  { index: 6, tagName: '3个月内投诉"账户服务误差"相关个案数量', audience: '后付费', category: '服务管理', subCategory: '投诉反馈' }
]

export const mockTagDetail = {
  tagName: '3个月内投诉工单数量',
  businessMeaning: '反映客户对服务的不满程度和潜在流失风险。',
  businessCaliber: '本月减3个月至上个月这段时间内投诉工单数量。',
  applicableScenario: '客户满意度提升策略制定和流失预警模型。',
  audience: '后付费大众客户',
  category: '服务管理',
  subCategory: '投诉反馈',
  field: 'kpi_3_3_val',
  tableName: 'tw_lab_post_cph_sum_m'
}

export const mockCases = [
  {
    id: 1,
    caseName: '5G套餐升档精准营销',
    targetAudience: '后付费',
    marketingGoal: '提升5G套餐渗透率',
    channel: '短信+APP Push',
    conversionRate: 3.20,
    tags: [
      { tagName: '最近三个月换机次数', condition: '>= 1' },
      { tagName: '是否开通国际漫游', condition: '= 是' }
    ]
  }
]

export const mockEstimate = {
  totalUsers: 12450,
  audienceTotal: 1500000,
  percentage: '0.83%',
  estimateSql: 'SELECT COUNT(DISTINCT msisdn) FROM tw_lab_post_cph_sum_m WHERE kpi_3_3_val >= 3;',
  isMock: true,
  note: 'Demo 估算结果，非真实数据'
}

export const mockSuggestions = [
  '这个标签的业务口径是什么？',
  '还有哪些投诉相关的标签？',
  '这个标签在营销案例中怎么用的？'
]

let sessionId = 0
export function generateSessionId(): string {
  return `session-${++sessionId}-${Date.now()}`
}
