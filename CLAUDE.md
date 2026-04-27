# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DMP标签问答助手 —— 香港移动运营商的对话式标签智能助手 Demo。目标用户是运营商业务部门（市场/营销人员）和大数据标签管理员。项目解决的核心痛点：查询标签资产需要登录独立标签平台，查询营销案例需要前往 IOP 系统，流程分散。

四大功能场景：
1. 标签资产问答（RAG）—— 自然语言查标签含义、口径、适用场景。
2. 标签分类列表浏览 + 详情展开 —— 用户问"投诉标签有哪些"，确认客群后罗列列表，用户点击/输入编号查看详情。
3. 历史营销案例查询 —— 案例检索 + 关联标签展示。
4. 营销标签智能推荐（Agent）—— 根据营销目标 + 客群推荐标签。
5. 标签组合人群数量估算（Mock）—— 假数据展示人数 + 模拟 SQL。

## Architecture

三层架构：

```
Vue3 前端  --REST-->  Spring Boot Java 后端  --REST-->  Python FastAPI AI 服务
                                              |
                                              v
                                          MySQL + Chroma
```

- **前端层**：Vue3 + Vite + Axios。主界面是聊天界面（`ChatView.vue`），支持标签列表按钮选择、联想问题点击追问、深度思考过程展示（`ThinkingPanel.vue`）、ECharts 图表渲染（`EChartsRenderer.vue`）。
- **后端层**：Spring Boot 3.x + JPA + MySQL。职责：业务 API、意图路由分发、案例/估算 Mock 数据管理、HTTP Client 调用 Python AI 服务。
- **AI 服务层**：FastAPI + LangChain + Chroma。职责：意图识别（IntentClassifier）、RAG 问答、Agent 标签推荐、Embedding 生成（bge-m3）、联想问题生成、Token 预算管理与上下文压缩。
- **数据层**：MySQL（案例表、估算 Mock 表）+ Chroma（标签向量库，2166 条）+ Excel（源文件 `docs/DMP标签宽表_20250724_全量标签_在线标签(临时).xlsx`）。

## Agent Orchestration

采用"中枢路由 + 子智能体"模式，参考 Dify/Coze 编排：

```
用户输入 → Node-1 IntentClassifier（意图识别）→ 分发到子节点
  ├── Node-2a TagQA Detail Agent（标签详情问答，RAG）
  ├── Node-2b TagQA List Agent（标签列表浏览 + 详情展开）
  ├── Node-3 CaseQuery Module（案例查询，Java 直接查 MySQL）
  ├── Node-4 TagRecommend Agent（标签推荐，多轮 Agent）
  ├── Node-5 AudienceEstimate Module（人群估算，Java Mock）
  └── Node-6 Chitchat Handler（兜底）
```

意图分类：`tag_qa` | `tag_qa_list` | `case_query` | `tag_recommend` | `audience_estimate` | `chitchat` | `unclear`

**意图识别核心原则（Node-1）**：
- **LLM 语义驱动，禁止规则匹配**：意图识别完全由 LLM 语义理解驱动，不采用关键词匹配、正则等硬编码方式。
- **槽位填充（Slot Filling）**：LLM 负责从用户输入中提取所有实体（客群、标签名、分类关键词、营销目标等），未提取到的槽位标记为 `null`。
- **查询改写/扩写/分解**：LLM 按需将口语化/模糊/多意图的用户问题改写为标准问题，或分解为子问题列表。
- **槽位缺失追问**：如果必需槽位缺失（如 tag_recommend 缺失 audience），意图识别节点直接返回 `needs_clarification: true` 和 LLM 动态生成的追问，不进入子智能体。

**标签列表浏览（tag_qa_list）多轮状态机**：
`qa_list_init` → `qa_list_audience_awaiting`（反问客群，由 LLM 根据缺失槽位生成）→ `qa_list_shown`（展示编号列表）→ `qa_detail_shown`（展示详情）→ `qa_detail_followup`（追问）

用户选择解析（系统层正则，不经过 LLM）：匹配 "1"、"第一个"、"第3个"、"那第3个呢"等，从短期记忆中 `display_tags` 解析指代。

## Four-Layer Memory Model

| 层级 | 名称 | 载体 | 生命周期 | 用途 | 生成机制 |
|------|------|------|---------|------|---------|
| L1 固定记忆 | 向量库(Chroma) / MySQL / 代码配置 | 永久 | 标签知识库(2166条)、案例库、System Prompt | 系统初始化加载 |
| L2 长期记忆 | 向量库(Chroma) | 永久，跨会话累积 | 用户偏好画像（常查客群、关注领域、历史成功推荐） | **每次会话结束后**，LLM 自动从会话摘要中提炼，写入 Chroma |
| L3 短期记忆 | 向量库(Chroma) | 用户不删除则永久保存 | **同一会话**的压缩摘要（主题、槽位、关键决策、最终结果） | **每5轮对话结束后触发一次压缩**（异步执行，不阻塞响应），将最近5轮原始对话增量压缩并更新到会话摘要，写入 Chroma。用户删除会话则清除 |
| L4 瞬时记忆 | Redis（${REDIS_HOST}:6379, db=10） | TTL=24h | 最近5轮**原始对话**、工具调用记录、关键决策节点 | 每轮对话实时读写，24h 后自动过期 |

## Critical Constraints

- **禁止无中生有**：所有回答必须来源于数据库/向量库中的真实数据。Node-2a/2b/4 的提示词中必须注入 `retrieved_tags` / `available_tags` / `display_tags` 作为上下文，LLM 无法访问外部知识。
- 标签列表浏览时，列表写入 L4 瞬时记忆（Redis）后，详情直接从 L4 读取，保证多轮一致性。每轮对话结束后实时增量压缩更新 L3 短期记忆（Chroma）。
- **数据库操作范围约束**：MySQL 使用的是公司现有数据库（由环境变量 `MYSQL_URL` 配置）。严禁修改或删除任何已有数据库、表或数据。所有增删改操作仅限 `aitag_demo` 库下的 `marketing_case`、`case_tag_relation`、`audience_estimate_mock` 三张表。
- 图标统一使用 SVG，不使用 Emoji。
- API Key 通过环境变量注入，禁止硬编码。

## Thinking UI & Rich Rendering

- **ThinkingPanel.vue**：每轮 AI 回答默认收起思考过程，用户可点击展开。思考内容字体 13px 灰色，最终答案 14px 黑色，参考 Gemini 风格。
- **EChartsRenderer.vue**：人群估算结果使用柱状图/饼图展示；营销案例对比使用折线图/柱状图。后端通过 `data.chartData` 传递 ECharts 配置。

## Token Budget Management

基于 Qwen3-Omni-30B 的 128K 上下文，固定预算分配：

| 层级 | Token 上限 | 内容 |
|------|-----------|------|
| L1 固定记忆 | 3K | System Prompt + 检索上下文 |
| L2 长期记忆 | 1.5K | 用户画像 |
| L3 短期记忆 | 2K | 会话摘要 |
| L4 瞬时记忆 | 5K | 最近5轮原始对话 |
| 检索上下文 | 4K | RAG/Agent 召回 |
| 思考过程 | 5K | LLM 内部推理 |
| 最终答案 | 5K | 输出内容 |
| 缓存余量 | 3.5K | 安全缓冲 |

溢出时立即调用 LLM 压缩，优先压缩 L3 > L4 > L2 > 检索上下文。

## Development Commands

### Python AI Service

```bash
cd backend-python
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

环境变量（`.env`）：
```bash
LLM_BASE_URL=${LLM_BASE_URL}
LLM_API_KEY=${LLM_API_KEY}
LLM_MODEL=Qwen3-Omni-30B-A3B-Instruct
EMBEDDING_MODEL=bge-m3
VECTOR_DB_PATH=./data/chroma_db
EXCEL_PATH=../docs/DMP标签宽表_20250724_全量标签_在线标签(临时).xlsx
REDIS_HOST=${REDIS_HOST}
REDIS_PASSWORD=${REDIS_PASSWORD}
```

### Java Backend

```bash
cd backend/java
./mvnw spring-boot:run
```

MySQL 配置（通过环境变量注入，`application.yml` 中已使用占位符）：
```yaml
spring.datasource.url: ${MYSQL_URL}
spring.datasource.username: ${MYSQL_USERNAME}
spring.datasource.password: ${MYSQL_PASSWORD}
ai.python-service-url: ${PYTHON_SERVICE_URL:http://localhost:8000}
```

### Vue Frontend

```bash
cd frontend
npm install
npm run dev
```

### Docker Compose (optional)

```bash
docker-compose up
```

## Key Files

- `docs/需求文档.md` — PRD，含完整智能体编排设计、四层记忆模型、提示词初稿。
- `docs/技术架构文档.md` — 技术架构，含 API 设计、数据库设计、部署方案。
- `docs/UI设计规范.md` — 前端 UI 设计规范，含 ThinkingPanel、EChartsRenderer、组件清单、响应式适配。
- `docs/DMP标签宽表_20250724_全量标签_在线标签(临时).xlsx` — 标签知识库源数据（2166 条）。

## Tag Data Structure

关键字段（来自 Excel）：
- `标签中类` — 客群：后付费(1506)、预付费(532)、家宽(94)、携号离网(24)、漫入(10)
- `标签名称` — 中文标签名
- `业务含义` — 标签解释
- `适用场景` — 使用场景
- `客户领域分类` / `客户领域二级分类` — 一级/二级分类
- `字段` / `英文表名` — 生成模拟 SQL 用

## Development Conventions

### Directory Structure

- **前端代码**统一放在 `frontend/`（不是 `frontend-vue/`）。
- **后端代码**统一放在 `backend/`（不是 `backend-java/` / `backend-python/`），内部用 `backend/java/` 和 `backend/python/` 区分。

### Network Environment

- MySQL、大模型 API、Redis 均为公司内网资源，地址通过环境变量配置（`MYSQL_URL`、`LLM_BASE_URL`、`REDIS_HOST`）。
- **如果连不通，先检查 VPN 是否开启**，告知用户即可。**不自动 fallback 到其他技术方案**（如本地 SQLite、内存缓存、离线模型等）。
- 这是公司部署的开源模型，API 稳定性有保障。

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore

