# 漫游标签识别优化设计

## 背景

用户询问"有哪些预付费漫游标签"时，系统返回了属于"位置偏好"分类的香港境内驻留标签（如"在故宫博物館驻留的天数"），而非真正的漫游标签（出境漫游行为）。

根本原因：
1. 向量检索中"漫游"与"驻留"语义相近，召回了大量驻留标签。
2. 向量库缺乏区分"漫游"与"驻留"的结构化标识。

## 目标

- 当用户明确询问"漫游"相关标签时，只返回真正的漫游标签（出境行为）。
- 当用户询问"驻留"/"逗留"相关标签时，只返回香港境内位置偏好标签。
- 在 RAG 问答和 Agent 推荐中，LLM 能够严格区分漫游与驻留的业务语义。

## 方案概述

采用"提示词强化 + 向量库标识 + 检索自动过滤"的组合方案。

## 详细设计

### 1. 数据层：向量库 metadata 增强

**文件**：`backend/python/app/vector_store.py`

在 `build_documents()` 中，为每个标签的 metadata 增加 `is_roaming` 字段：

| 标签名称特征 | `is_roaming` 值 |
|---|---|
| 包含"漫游" | `true` |
| 包含"驻留"或"逗留" | `false` |
| 其他标签 | **不设该字段** |

其他标签不设该字段，是为了避免误过滤（如"漫游服务投诉"属于投诉反馈，用户问漫游时仍应能搜到）。

```python
def _is_roaming_tag(tag_name: str) -> Optional[bool]:
    if "漫游" in tag_name:
        return True
    if "驻留" in tag_name or "逗留" in tag_name:
        return False
    return None
```

metadata 更新为：
```python
metadata = {
    "tag_name": tag_name,
    "audience": audience,
    "category": category,
    "sub_category": sub_category,
    "field": field,
    "table_name": table_name,
}
roaming_flag = _is_roaming_tag(tag_name)
if roaming_flag is not None:
    metadata["is_roaming"] = roaming_flag
```

### 2. 检索层：自动语义过滤

**文件**：`backend/python/app/orchestrator.py`

在 `tag_qa_list` 意图分发逻辑中，根据提取到的 `keywords` 自动附加 Chroma metadata filter：

```python
elif intent == "tag_qa_list":
    audience = slots.get("audience")
    category = slots.get("category")
    keywords = slots.get("keywords") or ""
    query = keywords or category or ""
    filters = {}
    if audience:
        filters["audience"] = audience
    if category:
        filters["category"] = category
    # 漫游/驻留语义过滤
    if "漫游" in keywords:
        filters["is_roaming"] = True
    elif "驻留" in keywords or "逗留" in keywords:
        filters["is_roaming"] = False
    docs = search_tags(query, k=50, filters=filters if filters else None)
```

这样当用户问"有哪些预付费漫游标签"时：
- LLM 提取 `keywords="漫游"`
- 检索层自动附加 `{"is_roaming": True}`
- 只召回 242 个漫游标签，彻底排除 364 个驻留标签。

### 3. 提示词层：RAG + Agent 漫游语义约定

#### 3.1 RAG System Prompt

**文件**：`backend/python/app/rag.py`

在 `_SYSTEM_PROMPT` 中追加业务语义约定：

```
重要业务语义约定：在本系统中，"漫游"仅指用户离开香港境外的漫游行为。
香港境内各子区域（如商场、医院、景点等）的驻留天数标签属于"位置偏好"，不属于漫游。
回答用户问题时，请严格区分。
```

#### 3.2 Agent System Prompt

**文件**：`backend/python/app/agent.py`

在 `_SYSTEM_PROMPT` 中追加同样的业务语义约定。

#### 3.3 Agent 工具描述

**文件**：`backend/python/app/agent.py`

在 `search_tags_by_audience` 和 `search_tags_by_category` 的 docstring 中增加：

```
注意：香港境内各区域的驻留/逗留标签属于"位置偏好"，不属于漫游。
漫游标签名称中明确包含"漫游"字样（如"漫游亚洲漫出次数"）。
请根据用户问题准确区分。
```

#### 3.4 意图识别槽位提取（保持不变）

`orchestrator.py` 的 `_INTENT_SLOT_PROMPT` 中第120行的现有约定已足够精确，无需修改。

### 4. 部署：向量库重建策略

现有 Chroma collection 中的文档没有 `is_roaming` metadata，需要重建。

**步骤**：
1. 修改代码后，手动删除 `./data/chroma_db` 目录。
2. 重启 Python 服务，`init_vector_store()` 会自动检测到空库并从 Excel 重新初始化（2166条）。
3. 在 `init_vector_store()` 中增加 `force: bool = False` 参数，方便管理端点触发重建：
   ```python
   def init_vector_store(force: bool = False) -> Chroma:
       store = get_vector_store()
       count = store._collection.count()
       if count > 0 and not force:
           ...
   ```

## 改动范围

| 文件 | 改动内容 |
|---|---|
| `backend/python/app/vector_store.py` | `build_documents()` 增加 `is_roaming` metadata；`init_vector_store()` 增加 `force` 参数 |
| `backend/python/app/orchestrator.py` | `tag_qa_list` dispatch 增加 `is_roaming` filter |
| `backend/python/app/rag.py` | System Prompt 追加漫游语义约定 |
| `backend/python/app/agent.py` | System Prompt + 工具 docstring 追加漫游语义约定 |
| `./data/chroma_db` | 删除并重建 |

**不改动**：Java 后端、Vue 前端、Excel 源文件结构。

## 验收标准

1. 用户问"有哪些预付费漫游标签"，返回的结果中只包含标签名含"漫游"的标签，不出现任何含"驻留"/"逗留"的标签。
2. 用户问"有哪些后付费驻留标签"，返回的结果中只包含标签名含"驻留"/"逗留"的标签。
3. RAG 问答"什么是漫游标签"时，回答中明确区分漫游（出境）与驻留（香港境内）。
4. Agent 推荐漫游相关标签时，不推荐驻留标签。
