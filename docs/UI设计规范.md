# DMP标签问答助手 — UI设计规范

> 版本：v1.0
> 日期：2026-04-20
> 适用范围：Vue3 前端层
> 关联文档：`需求文档.md`（功能需求）、`技术架构文档.md`（接口与数据格式）

---

## 一、设计原则

1. **对话优先**：主界面为聊天形态，所有功能场景通过自然语言对话触发，无需用户手动切换模式。
2. **信息分层**：AI 回复区分"思考过程"与"正式回答"，默认展示核心答案，细节可展开。
3. **交互即对话**：标签列表、案例卡片、估算结果均以可交互元素嵌入聊天流，用户点击即发送追问。
4. **图标统一**：全部使用 SVG 图标，禁止使用 Emoji。

---

## 二、聊天界面（ChatView.vue）

### 2.1 消息类型与布局

| 消息类型 | 视觉位置 | 样式特征 |
|---------|---------|---------|
| 用户消息 | 右侧 | 蓝色气泡，圆角 12px，最大宽度 70% |
| AI 消息 | 左侧 | 白色/浅灰气泡，圆角 12px，带 AI 头像 |
| 系统提示 | 居中 | 灰色小字，如"正在检索标签知识库..." |
| 澄清反问 | 左侧（AI 区域） | 浅黄色底色，提示用户补充信息 |

### 2.2 富文本支持

AI 消息支持 Markdown 渲染：
- 表格（标签详情结构化展示）
- 代码块（模拟 SQL 展示）
- 无序/有序列表
- 粗体、斜体

### 2.3 快捷操作

- **标签名称可点击**：点击后自动发送"什么是 XXX 标签？"的追问。
- **案例可展开**：案例列表中每个案例卡片可展开查看关联标签和筛选条件。
- **估算结果可保存**：人群估算结果支持"保存"按钮，存入当前会话上下文。
- **标签列表浏览模式**：AI 返回标签列表时，前端以**编号按钮**形式展示（`TagListPanel.vue`），用户可直接点击选择，无需手动输入编号。

### 2.4 联想问题（SuggestedQuestions.vue）

- **展示时机**：每轮 AI 回答完成后，在 AI 消息下方自动展示 3 条联想问题。
- **生成约束**：必须基于知识库中的真实标签/案例数据生成，禁止编造不存在的内容。
- **交互**：用户点击任一联想问题，该问题立即作为用户消息发送。
- **样式**：浅色小标签（chip）形式排列，hover 时高亮。

### 2.5 会话管理

- **新建会话**：顶部导航栏提供"新建会话"按钮，点击后清空当前上下文，生成新的 `sessionId`。
- **Demo 阶段**：会话历史仅保存在内存中，刷新页面后丢失。

---

## 三、深度思考过程展示（ThinkingPanel.vue）

### 3.1 交互设计

参考 Google Gemini 对话产品的思考过程 UI：

- **默认收起**：每轮 AI 回答默认只展示最终答案，思考过程折叠在一个可点击的区块中。
- **展开/收起**：用户点击"思考过程"标题栏即可展开或收起。
- **独立滚动**：思考过程区域过长时内部滚动，不影响整体消息流。

### 3.2 样式规范

| 元素 | 字体大小 | 颜色 | 背景 | 其他 |
|------|---------|------|------|------|
| 思考过程（Thinking） | 13px | `#8c8c8c`（灰色） | `#f5f5f5` | 左侧 2px 灰色边框 `#d9d9d9` |
| 正式回答（Answer） | 14px | `#262626`（深黑色） | 无特殊背景 | 正常阅读字体 |
| 折叠标题栏 | 13px | `#595959` | `#f0f0f0` | 带展开/收起箭头图标（SVG） |

### 3.3 内容来源

- 后端 `/api/chat` 返回的 `thinking` 字段（JSON 字符串），前端解析后渲染。
- 若 `thinking` 为空字符串或 `null`，则不展示该面板。
- 内容示例：
  - 意图识别结果（"用户意图为 tag_qa_list，分类关键词为'投诉'"）
  - 槽位填充状态（"客群槽位缺失，需要追问"）
  - 检索策略（"从后付费客群中检索投诉反馈类标签，共命中6条"）
  - 决策逻辑（"推荐标签依据：营销目标为5G升级，优先匹配终端信息和上网偏好类标签"）

---

## 四、图表与富媒体渲染（EChartsRenderer.vue）

### 4.1 使用场景与图表类型

| 场景 | 图表类型 | 说明 |
|------|---------|------|
| 人群估算结果 | 柱状图 / 饼图 | 各标签条件覆盖人数分布、占总客群比例 |
| 营销案例对比 | 折线图 / 柱状图 | 不同案例的转化率、触达人数趋势对比 |
| 标签分布概览 | 饼图 / 环形图 | 某客群下各一级/二级分类标签数量占比 |
| 多标签对比 | 表格 / 矩阵图 | 对比不同标签的业务含义、适用场景、覆盖人数 |

### 4.2 数据传递规范

- 后端在 API 响应的 `data.chartData` 字段中返回 ECharts 配置对象（或结构化数据）。
- 前端 `EChartsRenderer.vue` 组件接收后初始化 ECharts 实例。
- 若 `chartData` 为空，则按纯文本/Markdown 渲染，不显示图表区域。

### 4.3 交互规范

- **Tooltip**：鼠标悬停显示具体数值和说明。
- **Legend**：支持点击切换显示/隐藏某系列数据。
- **点击下钻**：饼图/柱状图支持点击下钻（如点击"投诉反馈"分类，触发该分类下的标签列表查询）。
- **响应式**：图表容器宽度自适应，高度固定（建议 300px）。

---

## 五、组件清单与职责

| 组件名 | 职责 | 依赖后端 API 路径 | 依赖字段 |
|--------|------|------------------|---------|
| ChatView.vue | 主聊天界面，消息流管理 | `POST /api/chat` | `sessionId`, `message` |
| ChatMessage.vue | 单条消息渲染（区分用户/AI/系统） | `POST /api/chat` | `content`, `type`, `thinking` |
| ThinkingPanel.vue | 思考过程展开/收起 | `POST /api/chat` | `thinking` |
| TagListPanel.vue | 标签列表编号按钮展示 | `POST /api/chat` | `data.display_tags` |
| TagCard.vue | 标签详情卡片 | `POST /api/chat` / `GET /api/tags/{name}` | `data.tag_detail` |
| CaseCard.vue | 案例卡片（可展开） | `GET /api/cases` | `id`, `caseName`, `targetAudience`, `tags` |
| EstimateResult.vue | 估算结果展示（含图表、SQL） | `POST /api/audience/estimate` | `totalUsers`, `percentage`, `estimateSql`, `data.chartData` |
| EChartsRenderer.vue | ECharts 图表渲染 | `POST /api/audience/estimate` / `POST /api/chat` | `data.chartData` |
| SuggestedQuestions.vue | 联想问题展示 | `GET /api/chat/suggestions` | `questions` |

---

## 六、布局与对齐规范

### 6.1 Flexbox 对齐原则

| 场景 | 父容器 align-items | 子元素处理 | 说明 |
|------|-------------------|-----------|------|
| 单行文本 + 图标并排 | `center` | 无需特殊处理 | 保证文字与图标视觉中线对齐 |
| 多行文本域 + 按钮 | `center` | textarea 设置 `padding: 4px 0` | 避免 `flex-end` 导致文字贴底 |
| 表单标签与输入框 | `center` | 统一 line-height | 确保不同高度元素水平中线对齐 |
| 顶部导航栏 | `center` | — | 图标、文字、按钮统一垂直居中 |

**反模式警告**：在输入框区域禁止使用 `align-items: flex-end`。当 textarea 高度变化时（多行输入），文字会贴到底部，视觉上极不专业。

### 6.2 输入框区域标准样式

```css
.input-wrapper {
  display: flex;
  align-items: center;        /* 关键：垂直居中，非 flex-end */
  gap: 8px;
  padding: 10px 14px;         /* 上下内边距 ≥10px，保证呼吸感 */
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
  padding: 4px 0;             /* 微调垂直内边距 */
  color: #262626;
  font-family: inherit;
}
```

### 6.3 间距系统（4px 基准）

| Token | 值 | 使用场景 |
|-------|-----|---------|
| space-xs | 4px | 图标与文字间隙、行内元素间距 |
| space-sm | 8px | 按钮内边距、组件内部小间隙 |
| space-md | 12px | 卡片内边距、消息气泡 padding |
| space-lg | 16px | 模块间距、页面边距 |
| space-xl | 20px | 大模块间距、侧边栏 header padding |
| space-2xl | 24px | 页面级间距 |

**规则**：所有间距必须是 4px 的整数倍，禁止出现 5px、7px、13px 等随意数值。

### 6.4 组件最小尺寸与触控

- 按钮最小尺寸：32×32px（桌面端），48×48px（移动端）。
- 可点击元素之间最小间隙：8px。
- 输入框最小高度：40px（单行），随内容自适应（多行）。

---

## 七、响应式与适配

- **桌面端**：聊天区域居中，最大宽度 960px，两侧留白。
- **移动端**：消息气泡宽度调整为 85%，图表高度调整为 240px，标签列表按钮改为垂直排列。
- **暗黑模式（预留）**：颜色变量通过 CSS 变量定义，后续可扩展。

---

## 八、常见视觉问题检查清单

在提交 UI 代码前，确认以下事项：

- [ ] 输入框文字是否垂直居中？（检查 `align-items: center`）
- [ ] 多行输入时，发送按钮是否仍与输入框中线对齐？
- [ ] 所有间距是否为 4px 的整数倍？
- [ ] 图标与相邻文字是否视觉中线对齐？
- [ ] 卡片/气泡内边距是否上下左右一致或有明确设计意图？
- [ ] hover、focus、active 状态是否有视觉反馈？
- [ ] 禁用状态是否同时改变颜色、cursor 和背景？
- [ ] 文字是否出现截断或溢出容器？
- [ ] 滚动条是否仅在需要时出现？
- [ ] 移动端触摸目标是否 ≥48×48px？
