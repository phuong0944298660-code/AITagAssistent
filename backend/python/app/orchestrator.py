"""
Central orchestrator (中枢路由层) for DMP Tag Assistant.

Responsibilities:
1. LLM-driven intent recognition + slot extraction
2. Clarification state machine with LLM slot backfill
3. Off-topic detection (答非所问) → reset and re-classify
4. One-shot multi-slot questioning
5. Sub-agent dispatching
"""

import json
import os
from typing import Any, Optional

import httpx
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate

from app.config import settings
from app.memory import (
    get_pending_slots,
    set_pending_slots,
    clear_pending_slots,
    append_l4_message,
    get_l4_messages,
    increment_turn_count,
    get_turn_count,
    compress_session,
    get_l3_summary,
    reset_turn_count,
    set_display_tags,
    get_display_tags,
    set_display_cases,
    get_display_cases,
)
from app.rag import rag_query
from app.vector_store import search_tags, get_vector_store
from app.agent import run_tag_recommend_agent

# ============================================================
# Configuration
# ============================================================

JAVA_BASE_URL = os.getenv("JAVA_SERVICE_URL", "http://localhost:8080")

SLOT_SCHEMA = {
    "tag_recommend": {
        "required": ["audience", "goal"],
        "optional": ["category"],
        "description": "为用户推荐适合营销目标的标签",
    },
    "tag_qa_list": {
        "required": ["audience"],
        "optional": ["category", "keywords"],
        "description": "列出某客群下的标签列表",
    },
    "tag_qa": {
        "required": [],
        "optional": ["keywords", "audience"],
        "description": "回答标签含义、口径、适用场景",
    },
    "case_query": {
        "required": [],
        "optional": ["keywords", "audience"],
        "description": "查询历史营销案例",
    },
    "audience_estimate": {
        "required": [],
        "optional": ["audience", "tags"],
        "description": "估算标签组合覆盖的人群数量",
    },
    "chitchat": {
        "required": [],
        "optional": [],
        "description": "闲聊、打招呼、无关内容",
    },
}

VALID_AUDIENCES = ["后付费", "预付费", "家宽", "携号离网", "漫入"]

# ============================================================
# LLM
# ============================================================

_orchestrator_llm: Optional[ChatOpenAI] = None


def _get_llm() -> ChatOpenAI:
    global _orchestrator_llm
    if _orchestrator_llm is None:
        _orchestrator_llm = ChatOpenAI(
            model=settings.llm_model,
            openai_api_base=settings.llm_base_url,
            openai_api_key=settings.llm_api_key,
            temperature=0.2,
            max_tokens=2048,
        )
    return _orchestrator_llm


# ============================================================
# Prompts
# ============================================================

_INTENT_SLOT_PROMPT = """你是 DMP 标签问答助手的意图识别与槽位提取专家。请分析用户输入，判断意图并提取所有相关槽位。

## 可能的意图
- tag_qa：用户询问某个标签的含义、口径、适用场景（如"什么是投诉标签？"）
- tag_qa_list：用户想浏览某类标签列表（如"后付费有哪些投诉标签？"）
- case_query：用户想查询历史营销案例（如"查一下5G推广的案例"）
- tag_recommend：用户想获得营销标签推荐（如"帮我推荐套餐推广的标签"）
- audience_estimate：用户想估算人群数量（如"估算一下用这些标签能圈多少人"）
- chitchat：闲聊、打招呼、与标签无关的内容
- unclear：意图完全无法理解

## 槽位定义
- audience（客群）：后付费、预付费、家宽、携号离网、漫入。用户可能说简写如"后付"，必须规范化。
- goal（营销目标）：如"5G升级推广"、"套餐升档"、"账单关怀"等。
- category（领域分类）：服务管理、持有产品、身份背景、业务往来、分析评价、财务状况、风险信息、客户营销。
- keywords（关键词）：与标签相关的关键词，如"投诉"、"漫游"、"ARPU"等。
  **业务语义约定（CMHK 标签）**：在本系统中，"漫游"标签仅指用户**离开香港境外**的漫游行为。**只有用户明确提及在某个国家/地区名逗留时，才属于漫游逗留**。香港境内各子区域（如"故宫博物館"、"中山紀念館"、"迪士尼"、"西九龍文化區"、"Kwai Tsing"、"Kwun Tong"等）的驻留天数标签属于"位置偏好"，**绝对不属于漫游**，提取关键词时必须严格区分。
- tags（标签条件列表，**仅用于 audience_estimate**）：当用户要求估算人群数量时，必须从输入中拆解出每一个标签条件。每个条件是一个对象：
  - `tagName`：标签名称或描述，如"生活时间在子区域Kwai Tsing驻留的天数"、"年龄"
  - `operator`：比较运算符，根据用户描述选择。支持 `"="`、`">="`、`"<="`、`">"`、`"<"`、`"BETWEEN"`、`"IN"`
  - `value`：对应的值。如 operator 为 `"BETWEEN"`，value 写为 `"10-15"` 或 `"20-30"`；如 operator 为 `"="`，value 写用户提到的具体值。
  - 示例：用户说"Kwai Tsing驻留10-15天且年龄20-30岁" → tags = [
      {{"tagName": "生活时间在子区域Kwai Tsing驻留的天数", "operator": "BETWEEN", "value": "10-15"}},
      {{"tagName": "年龄", "operator": "BETWEEN", "value": "20-30"}}
    ]

## 工作原则
1. LLM 语义驱动：禁止基于关键词硬匹配，必须通过语义理解判断意图。
2. 槽位规范化：audience 必须是标准值之一；goal 保留用户原义但去除冗余。
3. 多意图处理：如果用户一句话包含多个意图，选择最主要的那个。
4. 历史上下文：结合 history 理解指代和省略。特别地：
   - 如果用户之前对话已明确客群（如"后付费"），当前输入省略了客群，则必须从 history 中继承并填充 audience。
   - audience_estimate 意图必须尽可能提取所有提到的标签条件到 tags 列表，不要合并成单个 keywords。

## 输出格式
严格输出 JSON，不要加 markdown 代码块标记：
{{
  "intent": "意图名称",
  "confidence": 0.95,
  "slots": {{
    "audience": "提取的客群或null",
    "goal": "提取的营销目标或null",
    "category": "提取的分类或null",
    "keywords": "提取的关键词或null",
    "tags": "标签条件列表（仅audience_estimate时必填），其他意图填null"
  }},
  "reason": "简要说明判断理由"
}}

历史上下文：{history}
用户输入：{text}
"""

_CLARIFY_BACKFILL_PROMPT = """你是槽位回填助手。当前对话处于追问状态，请判断用户的最新回答是否回应了系统的追问。

## 当前追问状态
- 用户原问题：{original_text}
- 系统追问：{clarify_question}
- 缺失槽位：{pending_slots}
- 已填充槽位：{filled_slots}

## 用户最新回答
{text}

## 任务
1. 判断用户回答是否与追问相关（matched）。
   - 如果用户答非所问、转移话题、或完全无关 → matched=false
   - 如果用户明确回答了追问内容 → matched=true
2. 如果 matched=true，从回答中提取并规范化槽位值：
   - audience 必须映射到标准值：[后付费, 预付费, 家宽, 携号离网, 漫入]。简写如"后付"→"后付费"。
   - goal 保留原义，去除冗余。
   - category 映射到标准分类。
3. 给出理由。

## 输出格式
严格输出 JSON：
{{
  "matched": true/false,
  "filled_slots": {{"audience": "后付费", ...}},
  "reason": "判断理由"
}}
"""

_CLARIFY_GENERATE_PROMPT = """你是追问文案生成助手。当前用户意图已识别，但缺失必需槽位，请生成一次性追问文案。

## 意图
{intent}
## 缺失槽位
{missing_slots}
## 已填充槽位
{filled_slots}
## 用户原输入
{text}

## 要求
1. 一次性列出所有缺失槽位，不要逐个追问。
2. 语气友好、专业，像运营商业务助手。
3. 给出可选值提示（如客群可选：后付费、预付费、家宽）。
4. 如果缺失的是 goal，引导用户描述营销目标即可，不限定具体值。

直接输出追问文案，不要加前缀。"""

# ============================================================
# Core Functions
# ============================================================

def _parse_json_output(content: str) -> dict:
    """Robust JSON parser for LLM output."""
    content = content.strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {}


def _normalize_audience(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    v = str(value).strip()
    for std in VALID_AUDIENCES:
        if std in v or v in std:
            return std
    return v if v in VALID_AUDIENCES else None


def _extract_intent_and_slots(text: str, history: str = "") -> dict:
    """Step 2: LLM intent recognition + slot extraction."""
    prompt = ChatPromptTemplate.from_template(_INTENT_SLOT_PROMPT)
    chain = prompt | _get_llm()
    result = chain.invoke({"text": text, "history": history})
    data = _parse_json_output(result.content)

    slots = data.get("slots", {})
    # Normalize audience
    if slots.get("audience"):
        slots["audience"] = _normalize_audience(slots["audience"])

    return {
        "intent": data.get("intent", "unclear"),
        "confidence": data.get("confidence", 0.0),
        "slots": slots,
        "reason": data.get("reason", ""),
    }


def _check_clarification_backfill(
    text: str,
    pending_state: dict,
) -> dict:
    """Step 1: When in clarification state, use LLM to backfill slots."""
    prompt = ChatPromptTemplate.from_template(_CLARIFY_BACKFILL_PROMPT)
    chain = prompt | _get_llm()
    result = chain.invoke({
        "text": text,
        "original_text": pending_state.get("original_text", ""),
        "clarify_question": pending_state.get("clarify_question", ""),
        "pending_slots": ", ".join(pending_state.get("pending_slots", [])),
        "filled_slots": json.dumps(pending_state.get("filled_slots", {}), ensure_ascii=False),
    })
    data = _parse_json_output(result.content)

    if not data.get("matched", False):
        return {"matched": False, "filled_slots": {}, "reason": data.get("reason", "答非所问")}

    filled = data.get("filled_slots", {})
    # Normalize audience in backfilled slots
    if "audience" in filled:
        filled["audience"] = _normalize_audience(filled["audience"])

    return {
        "matched": True,
        "filled_slots": filled,
        "reason": data.get("reason", ""),
    }


def _validate_slots(intent: str, slots: dict) -> tuple[list[str], dict]:
    """Step 3: Check required slots against schema. Returns (missing_keys, merged_slots)."""
    schema = SLOT_SCHEMA.get(intent, {})
    required = schema.get("required", [])
    merged = {k: v for k, v in slots.items() if v is not None}
    missing = [k for k in required if k not in merged or merged[k] is None]
    return missing, merged


def _generate_clarify_question(intent: str, missing_slots: list[str], filled_slots: dict, text: str) -> str:
    """Generate one-shot clarification question for all missing slots."""
    prompt = ChatPromptTemplate.from_template(_CLARIFY_GENERATE_PROMPT)
    chain = prompt | _get_llm()
    result = chain.invoke({
        "intent": intent,
        "missing_slots": ", ".join(missing_slots),
        "filled_slots": json.dumps(filled_slots, ensure_ascii=False),
        "text": text,
    })
    return result.content.strip()


def _infer_audience_from_history(session_id: str) -> Optional[str]:
    """Try to infer audience from recent L4 conversation history."""
    messages = get_l4_messages(session_id)
    if not messages:
        return None
    # Search backwards for the most recent mention of a valid audience
    for msg in reversed(messages):
        content = msg.get("content", "")
        if not isinstance(content, str):
            continue
        for std in VALID_AUDIENCES:
            if std in content:
                return std
    return None


def _call_java_cases(keyword: str = "", audience: Optional[str] = None) -> list[dict]:
    """Call Java /api/cases for case_query."""
    try:
        params = {}
        if keyword:
            params["keyword"] = keyword
        if audience:
            params["audience"] = audience
        r = httpx.get(f"{JAVA_BASE_URL}/api/cases", params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
        cases = data.get("cases", []) if isinstance(data, dict) else data
        return cases if isinstance(cases, list) else []
    except Exception as e:
        print(f"[Orchestrator] Java cases call failed: {e}")
        return []


def _call_java_case_detail(case_id: int) -> Optional[dict]:
    """Call Java /api/cases/{id} for one case detail."""
    try:
        r = httpx.get(f"{JAVA_BASE_URL}/api/cases/{case_id}", timeout=15)
        r.raise_for_status()
        data = r.json()
        return data if isinstance(data, dict) else None
    except Exception as e:
        print(f"[Orchestrator] Java case detail call failed: {e}")
        return None


def _call_java_estimate(audience: str, conditions: list[dict]) -> dict:
    """Call Java /api/audience/estimate for audience_estimate."""
    try:
        payload = {"audience": audience, "conditions": conditions}
        r = httpx.post(f"{JAVA_BASE_URL}/api/audience/estimate", json=payload, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[Orchestrator] Java estimate call failed: {e}")
        return {"error": str(e)}


# ============================================================
# Legacy Intent Classifier (for /intent/classify endpoint)
# ============================================================

_LEGACY_INTENT_PROMPT = """你是意图识别助手。分析用户输入，判断意图并提取槽位。

可能的意图：
- tag_qa：标签资产问答（问某个标签的含义/口径）
- tag_qa_list：标签列表浏览（问某类标签有哪些）
- case_query：历史营销案例查询
- tag_recommend：营销标签推荐（用户想推广某个业务）
- audience_estimate：人群数量估算
- chitchat：闲聊/打招呼
- unclear：意图不明确

需要提取的槽位：
- audience（客群）：后付费、预付费、家宽、携号离网、漫入
- goal（营销目标）：如"5G升级推广"、"套餐升档"等
- category（领域分类）：服务管理、持有产品、身份背景、业务往来等
- keywords（关键词）：标签相关关键词，如"投诉"、"漫游"等
- tags（标签条件列表，仅 audience_estimate）：每个元素为 {{"tagName": "...", "operator": "=|>=|<=|BETWEEN", "value": "..."}}。必须提取所有标签条件，不要合并。

输出必须是严格的 JSON 格式：
{{
  "intent": "意图名称",
  "confidence": 0.95,
  "slots": {{
    "audience": "提取的客群或null",
    "goal": "提取的营销目标或null",
    "category": "提取的分类或null",
    "keywords": "提取的关键词或null",
    "tags": "标签条件列表或null"
  }},
  "needs_clarification": false,
  "clarify_question": "如果需要追问，填写问题，否则为空字符串"
}}

用户输入：{text}
历史上下文：{history}
"""


def classify_intent(text: str, history: str = "") -> dict:
    """Standalone intent classifier (backward compatible with /intent/classify)."""
    from langchain.prompts import ChatPromptTemplate

    prompt = ChatPromptTemplate.from_template(_LEGACY_INTENT_PROMPT)
    chain = prompt | _get_llm()
    result = chain.invoke({"text": text, "history": history})
    try:
        content = result.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        data = json.loads(content.strip())
        # Normalize audience
        slots = data.get("slots", {})
        if slots.get("audience"):
            slots["audience"] = _normalize_audience(slots["audience"])
        data["slots"] = slots
        return data
    except Exception:
        return {
            "intent": "unclear",
            "confidence": 0.0,
            "slots": {
                "audience": None,
                "goal": None,
                "category": None,
                "keywords": None,
                "tags": None,
            },
            "needs_clarification": False,
            "clarify_question": "",
        }


# ============================================================
# Display Formatters
# ============================================================

def _format_tag_list_response(docs: list) -> dict:
    """Format tag search results for frontend display."""
    display_tags = []
    for idx, d in enumerate(docs, start=1):
        display_tags.append({
            "index": idx,
            "tagName": d.metadata.get("tag_name", ""),
            "audience": d.metadata.get("audience", ""),
            "category": d.metadata.get("category", ""),
            "subCategory": d.metadata.get("sub_category", ""),
        })
    return {
        "type": "tag_list",
        "content": f"找到 {len(display_tags)} 个相关标签：",
        "display_tags": display_tags,
        "suggestions": ["第1个是什么？", "有哪些投诉相关的？", "推荐营销方案"],
    }


import re as _re


_TAG_SELECT_PATTERNS = [
    _re.compile(r"^(\d+)\.\s*(.+)$"),           # "1. 标签名称"
    _re.compile(r"^第?(\d+)个(?:呢|是什么|的详情)?[?？]?$"),  # "第3个", "第3个呢"
    _re.compile(r"^(\d+)$"),                     # "36"
]

_CASE_DETAIL_HINTS = ("用了哪些标签", "使用了哪些标签", "具体用了哪些标签", "用了什么标签", "标签是什么", "哪些标签")
_CASE_PRONOUNS = ("这个案例", "该案例", "这个营销案例", "这个case", "这个 Case")
_CASE_SELECT_PATTERNS = [
    _re.compile(r"^第?(\d+)个案例"),
    _re.compile(r"^(\d+)\."),
]


def _try_resolve_list_selection(text: str, session_id: str) -> dict | None:
    """Detect if user is selecting a tag from the last displayed list.
    Returns a tag_detail response dict if matched, else None."""
    displayed = get_display_tags(session_id)
    if not displayed:
        return None

    text = text.strip()

    # Try numeric patterns first
    for pat in _TAG_SELECT_PATTERNS:
        m = pat.match(text)
        if m:
            idx_str = m.group(1)
            try:
                idx = int(idx_str)
            except ValueError:
                continue
            matched = next((t for t in displayed if t.get("index") == idx), None)
            if matched:
                return _resolve_tag_detail(matched["tagName"])

    # Fallback: exact tag name match against displayed list
    for t in displayed:
        if t.get("tagName") == text:
            return _resolve_tag_detail(t["tagName"])

    return None


def _resolve_tag_detail(tag_name: str) -> dict:
    """Fetch tag detail from vector store and format for frontend."""
    # Try exact metadata match first (most reliable)
    store = get_vector_store()
    exact_results = store.get(where={"tag_name": tag_name})

    if exact_results and exact_results.get("documents"):
        meta = exact_results["metadatas"][0] if exact_results.get("metadatas") else {}
        page = exact_results["documents"][0] if exact_results.get("documents") else ""
    else:
        # Fallback to similarity search
        docs = search_tags(tag_name, k=5)
        if not docs:
            return {
                "type": "text",
                "content": f"未找到标签「{tag_name}」的详细信息。",
            }
        d = docs[0]
        meta = d.metadata
        page = d.page_content or ""

    # Parse business meaning / applicable scenario from page_content
    meaning_match = _re.search(r"业务含义[：:]\s*(.+)", page)
    scenario_match = _re.search(r"适用场景[：:]\s*(.+)", page)
    meaning = meaning_match.group(1).strip() if meaning_match else ""
    scenario = scenario_match.group(1).strip() if scenario_match else ""

    return {
        "type": "tag_detail",
        "content": f"【{meta.get('tag_name', tag_name)}】详细信息：",
        "tag_detail": {
            "tagName": meta.get("tag_name", tag_name),
            "businessMeaning": meaning,
            "businessCaliber": meaning,
            "applicableScenario": scenario,
            "audience": meta.get("audience", ""),
            "category": meta.get("category", ""),
            "subCategory": meta.get("sub_category", ""),
            "field": meta.get("field", ""),
            "tableName": meta.get("table_name", ""),
        },
        "suggestions": ["这个标签的业务口径是什么？", "还有哪些类似的标签？", "这个标签在营销案例中怎么用的？"],
    }


def _normalize_display_cases(cases: list[dict]) -> list[dict]:
    """Add stable display indexes to case cards."""
    display_cases = []
    for idx, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            continue
        item = dict(case)
        item["index"] = idx
        display_cases.append(item)
    return display_cases


def _format_case_list_response(cases: list[dict]) -> dict:
    """Format case list for frontend display."""
    display_cases = _normalize_display_cases(cases)
    return {
        "type": "case_list",
        "content": "为您找到相关营销案例：" if display_cases else "未找到相关案例。",
        "cases": display_cases,
        "suggestions": ["查看某个案例用了哪些标签", "还有其他的吗？", "用这个标签组合估算人群"],
    }


def _has_case_detail_intent(text: str) -> bool:
    return any(hint in text for hint in _CASE_DETAIL_HINTS)


def _is_case_pronoun_reference(text: str) -> bool:
    return any(pronoun in text for pronoun in _CASE_PRONOUNS)


def _case_title(case: dict) -> str:
    name = case.get("caseName") or "未命名案例"
    audience = case.get("targetAudience") or ""
    return f"{name}（{audience}）" if audience else name


def _format_case_clarification(cases: list[dict]) -> dict:
    options = "\n".join(f"{case.get('index', idx)}. {_case_title(case)}" for idx, case in enumerate(cases, start=1))
    return {
        "intent": "case_detail",
        "type": "clarify",
        "content": f"您想查看哪个案例具体用了哪些标签？请回复序号或案例名称：\n{options}",
        "suggestions": [str(case.get("index", idx)) for idx, case in enumerate(cases[:3], start=1)],
    }


def _build_case_tag_reason(case_detail: dict, tag_name: str, tag_condition: str) -> str:
    audience = case_detail.get("targetAudience") or "目标客群"
    goal = case_detail.get("marketingGoal") or "营销目标"
    if tag_condition:
        return f"该标签按“{tag_condition}”筛选{audience}中更符合“{goal}”的人群。"
    return f"该标签用于识别{audience}中与“{goal}”相关的人群。"


def _format_case_detail_response(case_detail: dict) -> dict:
    tags = case_detail.get("tags") or []
    enriched_tags = []
    lines = [f"{_case_title(case_detail)}具体使用了以下标签："]

    if not tags:
        lines.append("当前案例没有配置关联标签。")
    else:
        for idx, tag in enumerate(tags, start=1):
            if isinstance(tag, dict):
                tag_name = tag.get("tagName", "未命名标签")
                tag_condition = tag.get("tagCondition") or tag.get("condition") or ""
            else:
                tag_name = "未命名标签"
                tag_condition = ""
            display_condition = tag_condition or "未配置具体过滤条件"
            reason = _build_case_tag_reason(case_detail, tag_name, tag_condition)
            enriched_tags.append({
                "tagName": tag_name,
                "tagCondition": display_condition,
                "reason": reason,
            })
            lines.append(f"{idx}. {tag_name}\n   - 筛选条件：{display_condition}\n   - 支撑原因：{reason}")

    detail = dict(case_detail)
    detail["tags"] = enriched_tags
    return {
        "intent": "case_detail",
        "type": "case_detail",
        "content": "\n".join(lines),
        "case_detail": detail,
        "suggestions": ["用这些标签估算人群", "推荐类似案例", "解释第1个标签"],
    }


def _extract_case_index(text: str) -> Optional[int]:
    stripped = text.strip()
    if stripped.isdigit():
        return int(stripped)
    for pat in _CASE_SELECT_PATTERNS:
        m = pat.search(stripped)
        if not m:
            continue
        try:
            return int(m.group(1))
        except ValueError:
            continue
    return None


def _case_name_matches(text: str, displayed_cases: list[dict]) -> list[dict]:
    stripped = text.strip()
    exact_matches = [case for case in displayed_cases if case.get("caseName") and case.get("caseName") == stripped]
    if exact_matches:
        return exact_matches

    partial_matches = [case for case in displayed_cases if case.get("caseName") and case.get("caseName") in stripped]
    if partial_matches:
        return partial_matches

    if len(stripped) >= 2:
        return [case for case in displayed_cases if case.get("caseName") and stripped in case.get("caseName")]
    return []


def _resolve_case_from_displayed(text: str, displayed_cases: list[dict]) -> dict | None:
    idx = _extract_case_index(text)
    if idx is not None:
        matched = next((case for case in displayed_cases if case.get("index") == idx), None)
        if matched:
            return matched

    matches = _case_name_matches(text, displayed_cases)
    if len(matches) == 1:
        return matches[0]

    return None


def _try_resolve_case_followup(text: str, session_id: str) -> dict | None:
    displayed_cases = get_display_cases(session_id)
    has_case_reference = bool(displayed_cases) and (
        _has_case_detail_intent(text)
        or _is_case_pronoun_reference(text)
        or _extract_case_index(text) is not None
        or bool(_case_name_matches(text, displayed_cases))
    )
    if not has_case_reference and not _has_case_detail_intent(text):
        return None

    if displayed_cases:
        matched = _resolve_case_from_displayed(text, displayed_cases)
        name_matches = _case_name_matches(text, displayed_cases)
        if not matched and len(name_matches) > 1:
            return _format_case_clarification(name_matches)

        if not matched and _extract_case_index(text) is not None:
            return _format_case_clarification(displayed_cases)
        if matched:
            detail = _call_java_case_detail(int(matched["id"])) if matched.get("id") is not None else matched
            if detail:
                return _format_case_detail_response(detail)
            return {
                "intent": "case_detail",
                "type": "text",
                "content": "未找到该案例详情，请重新选择案例。",
            }

        if _is_case_pronoun_reference(text):
            if len(displayed_cases) == 1:
                case = displayed_cases[0]
                detail = _call_java_case_detail(int(case["id"])) if case.get("id") is not None else case
                return _format_case_detail_response(detail) if detail else {
                    "intent": "case_detail",
                    "type": "text",
                    "content": "未找到该案例详情，请重新选择案例。",
                }
            return _format_case_clarification(displayed_cases)

    keyword = text
    for hint in _CASE_DETAIL_HINTS:
        keyword = keyword.replace(hint, "")
    for pronoun in _CASE_PRONOUNS:
        keyword = keyword.replace(pronoun, "")
    keyword = keyword.strip(" ，。！？?（）()")
    if not keyword:
        return None

    cases = _normalize_display_cases(_call_java_cases(keyword=keyword))
    if len(cases) == 1 and cases[0].get("id") is not None:
        set_display_cases(session_id, cases)
        detail = _call_java_case_detail(int(cases[0]["id"]))
        return _format_case_detail_response(detail) if detail else {
            "intent": "case_detail",
            "type": "text",
            "content": "未找到该案例详情，请重新选择案例。",
        }
    if len(cases) > 1:
        set_display_cases(session_id, cases)
        return _format_case_clarification(cases)
    return None


# ============================================================
# Main Orchestrator Entry
# ============================================================

def orchestrate(text: str, history: str = "", session_id: str = "default") -> dict:
    """
    Main orchestration flow.

    Returns unified response dict compatible with frontend expectations.
    """
    # --- Memory hooks ---
    l3_summary = get_l3_summary(session_id)
    enriched_history = history
    if l3_summary:
        enriched_history = f"[历史会话摘要] {l3_summary}\n\n{history}"

    append_l4_message(session_id, "user", text)

    # ============================================================
    # Step 1: Check pending clarification state
    # ============================================================
    pending_state = get_pending_slots(session_id)

    if pending_state:
        backfill_result = _check_clarification_backfill(text, pending_state)

        if not backfill_result["matched"]:
            # 答非所问 → clear state and treat as fresh input
            clear_pending_slots(session_id)
            # Fall through to Step 2 (fresh intent classification)
        else:
            # Merge backfilled slots
            filled = pending_state.get("filled_slots", {})
            filled.update(backfill_result["filled_slots"])
            pending = [s for s in pending_state.get("pending_slots", []) if s not in filled]

            if not pending:
                # All slots filled → dispatch
                intent = pending_state["current_intent"]
                clear_pending_slots(session_id)
                return _dispatch(intent, filled, text, session_id)
            else:
                # Still missing slots → update state and re-ask (one-shot all remaining)
                clarify_question = _generate_clarify_question(
                    pending_state["current_intent"], pending, filled, pending_state.get("original_text", "")
                )
                set_pending_slots(session_id, {
                    "current_intent": pending_state["current_intent"],
                    "pending_slots": pending,
                    "filled_slots": filled,
                    "original_text": pending_state.get("original_text", ""),
                    "clarify_question": clarify_question,
                })
                _maybe_compress_turn(session_id)
                return {
                    "intent": pending_state["current_intent"],
                    "type": "clarify",
                    "content": clarify_question,
                    "slots": filled,
                }

    # ============================================================
    # Step 1.5: List selection detection (tag list → tag detail)
    # ============================================================
    selection_result = _try_resolve_list_selection(text, session_id)
    if selection_result:
        selection_result.setdefault("intent", "tag_qa")
        _maybe_compress_turn(session_id)
        return selection_result

    # ============================================================
    # Step 1.6: Case follow-up detection (case list → case detail)
    # ============================================================
    case_followup_result = _try_resolve_case_followup(text, session_id)
    if case_followup_result:
        _maybe_compress_turn(session_id)
        return case_followup_result

    # ============================================================
    # Step 2: Fresh intent recognition + slot extraction
    # ============================================================
    intent_result = _extract_intent_and_slots(text, enriched_history)
    intent = intent_result["intent"]
    slots = intent_result["slots"]

    # ============================================================
    # Step 3: Slot validation
    # ============================================================
    missing, merged = _validate_slots(intent, slots)

    if missing:
        # Generate one-shot clarification for ALL missing slots
        clarify_question = _generate_clarify_question(intent, missing, merged, text)
        set_pending_slots(session_id, {
            "current_intent": intent,
            "pending_slots": missing,
            "filled_slots": merged,
            "original_text": text,
            "clarify_question": clarify_question,
        })
        _maybe_compress_turn(session_id)
        return {
            "intent": intent,
            "type": "clarify",
            "content": clarify_question,
            "slots": merged,
        }

    # ============================================================
    # Step 4: Dispatch to sub-agent
    # ============================================================
    return _dispatch(intent, merged, text, session_id)


def _dispatch(intent: str, slots: dict, original_text: str, session_id: str) -> dict:
    """Route to sub-agent/module based on intent."""
    response: dict = {"intent": intent, "slots": slots}

    if intent == "tag_qa":
        result = rag_query(original_text, k=5)
        response.update({
            "type": "text",
            "content": result["answer"],
            "sources": result["sources"],
        })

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
        roaming_filter = _build_roaming_filter(keywords)
        if roaming_filter:
            filters.update(roaming_filter)
        docs = search_tags(query, k=50, filters=filters if filters else None)
        tag_list_resp = _format_tag_list_response(docs)
        set_display_tags(session_id, tag_list_resp.get("display_tags", []))
        response.update(tag_list_resp)

    elif intent == "case_query":
        cases = _call_java_cases(
            keyword=slots.get("keywords", ""),
            audience=slots.get("audience"),
        )
        case_list_resp = _format_case_list_response(cases)
        set_display_cases(session_id, case_list_resp.get("cases", []))
        response.update(case_list_resp)

    elif intent == "tag_recommend":
        result = run_tag_recommend_agent(original_text, thread_id=session_id)
        response.update({
            "type": "recommend",
            "content": result["content"],
            "thread_id": result["thread_id"],
        })

    elif intent == "audience_estimate":
        # 1. 确定 audience：优先当前槽位，其次从历史推断
        audience = slots.get("audience")
        if not audience:
            audience = _infer_audience_from_history(session_id)
        if not audience:
            audience = "后付费"

        # 2. 构建标签条件列表
        tags = slots.get("tags")
        conditions: list[dict] = []
        if isinstance(tags, list) and tags:
            for t in tags:
                if isinstance(t, dict) and t.get("tagName"):
                    conditions.append({
                        "tagName": t["tagName"],
                        "operator": t.get("operator", "="),
                        "value": t.get("value", "是"),
                    })
        # fallback：如果 tags 为空但有 keywords，使用 keywords
        if not conditions and slots.get("keywords"):
            conditions.append({
                "tagName": slots["keywords"],
                "operator": "=",
                "value": "是",
            })

        est = _call_java_estimate(audience=audience, conditions=conditions)

        # 3. 字段名映射：Java 返回 coveragePercent/fromMock，前端期望 percentage/note
        estimate_display = {
            "totalUsers": est.get("totalUsers", 0),
            "percentage": est.get("coveragePercent", "-"),
            "estimateSql": est.get("estimateSql", ""),
            "note": "注：以上为模拟估算数据" if est.get("fromMock") else "",
        }
        response.update({
            "type": "estimate",
            "content": (
                f"根据您选择的条件，估算覆盖人群约为 **{estimate_display['totalUsers']:,}** 人"
                f"（占该客群的 {estimate_display['percentage']}%）。"
            ),
            "estimate": estimate_display,
        })

    elif intent == "chitchat":
        response.update({
            "type": "text",
            "content": "您好！我是 DMP 标签智能助手，可以帮您查询标签含义、浏览标签列表、推荐营销标签、查询历史案例或估算人群数量。请问有什么可以帮您的？",
        })

    else:
        # unclear or fallback → RAG with low k
        result = rag_query(original_text, k=3)
        response.update({
            "type": "text",
            "content": result["answer"] or "抱歉，我没有完全理解您的需求。您可以尝试问我关于标签含义、标签列表、营销案例或人群估算的问题。",
            "sources": result.get("sources", []),
        })

    _maybe_compress_turn(session_id)
    return response


def _build_roaming_filter(keywords: Optional[str]) -> dict:
    """Auto-detect roaming/location intent from keywords and return Chroma filter dict.

    Returns {"is_roaming": "true"}  if keywords explicitly mention roaming.
    Returns {"is_roaming": "false"} if keywords explicitly mention location stay.
    Returns {} otherwise (neutral / no signal).
    """
    if not keywords:
        return {}
    if "漫游" in keywords:
        return {"is_roaming": "true"}
    if "驻留" in keywords or "逗留" in keywords:
        return {"is_roaming": "false"}
    return {}


def _maybe_compress_turn(session_id: str) -> None:
    """Increment turn count and trigger L3 compression every 5 turns."""
    turn = increment_turn_count(session_id)
    if turn >= 5:
        compress_session(session_id)
        reset_turn_count(session_id)
