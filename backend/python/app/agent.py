from typing import List, Optional
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from app.config import settings
from app.vector_store import search_tags, get_all_tags_by_audience
from app.memory import (
    RedisCheckpointSaver,
    append_l4_message,
    get_turn_count,
    increment_turn_count,
    compress_session,
    get_l3_summary,
)

# ============================================================
# Tools
# ============================================================

@tool
def search_tags_by_audience(audience: str) -> str:
    """Search tags by target audience (客群).

    Use this when you need to list all tags for a specific audience.

    Args:
        audience: Target audience. One of: 后付费, 预付费, 家宽, 携号离网, 漫入.

    注意：香港境内各区域的驻留/逗留标签属于"位置偏好"，不属于漫游。
    漫游标签名称中明确包含"漫游"字样（如"漫游亚洲漫出次数"）。请根据用户问题准确区分。
    """
    tags = get_all_tags_by_audience(audience)
    if not tags:
        return f"未找到客群「{audience}」的标签。"
    lines = [f"找到 {len(tags)} 个标签："]
    for t in tags[:30]:
        lines.append(
            f"- {t['tag_name']} [{t['category']}/{t['sub_category']}]"
        )
    return "\n".join(lines)


@tool
def search_tags_by_category(audience: str, category: str) -> str:
    """Search tags by audience and customer domain category (客户领域分类).

    Use this when you want to filter tags by a specific category within an audience.

    Args:
        audience: Target audience.
        category: Domain category. Examples: 服务管理, 持有产品, 身份背景, 业务往来, 分析评价, 财务状况, 风险信息, 客户营销.

    注意：香港境内各区域的驻留/逗留标签属于"位置偏好"，不属于漫游。
    漫游标签名称中明确包含"漫游"字样（如"漫游亚洲漫出次数"）。请根据用户问题准确区分。
    """
    docs = search_tags(category, k=50, filters={"audience": audience, "category": category})
    if not docs:
        return f"未找到客群「{audience}」分类「{category}」的标签。"
    lines = [f"找到 {len(docs)} 个标签："]
    for d in docs:
        lines.append(
            f"- {d.metadata.get('tag_name', '')} [{d.metadata.get('sub_category', '')}]"
        )
    return "\n".join(lines)


@tool
def get_tag_detail(tag_name: str) -> str:
    """Get detailed information about a specific tag.

    Use this when the user asks about the meaning, definition, or usage of a tag.

    Args:
        tag_name: The Chinese name of the tag.
    """
    docs = search_tags(tag_name, k=3)
    if not docs:
        return f"未找到标签「{tag_name}」的详细信息。"
    d = docs[0]
    return (
        f"标签：{d.metadata.get('tag_name', '')}\n"
        f"客群：{d.metadata.get('audience', '')}\n"
        f"分类：{d.metadata.get('category', '')} / {d.metadata.get('sub_category', '')}\n"
        f"字段：{d.metadata.get('field', '')}\n"
        f"表名：{d.metadata.get('table_name', '')}\n"
        f"信息：{d.page_content}"
    )


@tool
def recommend_tags_for_goal(audience: str, goal: str) -> str:
    """Recommend tags based on marketing goal and audience.

    Use this to get a ranked list of tags relevant to a marketing campaign.

    Args:
        audience: Target audience.
        goal: Marketing goal description (e.g., '5G upgrade promotion', 'package upsell').
    """
    docs = search_tags(goal, k=30)
    filtered = [d for d in docs if audience in d.metadata.get("audience", "")]
    if not filtered:
        filtered = docs[:15]

    lines = [f"根据营销目标「{goal}」，为客群「{audience}」筛选出 {len(filtered)} 个相关标签："]
    for d in filtered[:15]:
        meta = d.metadata
        lines.append(
            f"- {meta.get('tag_name', '')} [{meta.get('category', '')}/{meta.get('sub_category', '')}]"
        )
    return "\n".join(lines)


# ============================================================
# LLM
# ============================================================

_model = ChatOpenAI(
    model=settings.llm_model,
    openai_api_base=settings.llm_base_url,
    openai_api_key=settings.llm_api_key,
    temperature=0.3,
    max_tokens=4096,
)

_SYSTEM_PROMPT = (
    "你是移动运营商 DMP 标签智能推荐助手。你的任务是根据用户的营销目标推荐合适的标签。\n\n"
    "工作原则：\n"
    "1. 如果用户没有明确客群（后付费/预付费/家宽），必须追问确认，不可直接推荐。\n"
    "2. 确认客群后，使用工具搜索和推荐标签，确保推荐理由与营销目标相关。\n"
    "3. 每次推荐 5-10 个标签，按「客户领域分类」分组展示，并说明推荐理由。\n"
    "4. 支持用户追问，如调整分类、查看详情、进一步筛选等。\n"
    "5. 所有推荐必须来源于工具返回的真实标签，禁止编造。\n\n"
    "重要业务语义约定：在本系统中，\"漫游\"仅指用户离开香港境外的漫游行为。"
    "香港境内各子区域（如商场、医院、景点等）的驻留天数标签属于\"位置偏好\"，不属于漫游。"
    "漫游标签名称中明确包含\"漫游\"字样（如\"漫游亚洲漫出次数\"）。请严格区分。\n\n"
    "可用客群：后付费、预付费、家宽、携号离网、漫入。\n"
)

_TOOLS = [
    search_tags_by_audience,
    search_tags_by_category,
    get_tag_detail,
    recommend_tags_for_goal,
]

# L4 Instantaneous Memory: Redis-backed checkpointer
_redis_checkpointer = RedisCheckpointSaver()

tag_recommend_agent = create_react_agent(
    model=_model,
    tools=_TOOLS,
    state_modifier=_SYSTEM_PROMPT,
    checkpointer=_redis_checkpointer,
)


# ============================================================
# Agent runner with L3/L4 memory hooks
# ============================================================

def _maybe_compress(thread_id: str) -> Optional[str]:
    """Trigger L3 compression every 5 turns."""
    count = get_turn_count(thread_id)
    if count >= 5:
        summary = compress_session(thread_id)
        return summary
    return None


def run_tag_recommend_agent(text: str, thread_id: str = "default") -> dict:
    """Run the tag recommendation agent with full memory lifecycle."""
    # Prepend L3 summary if available
    l3_summary = get_l3_summary(thread_id)
    if l3_summary:
        # Inject summary as a system context hint
        text = f"[历史会话摘要] {l3_summary}\n\n[当前问题] {text}"

    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 15,
    }
    result = tag_recommend_agent.invoke(
        {"messages": [{"role": "user", "content": text}]},
        config=config,
    )
    last_msg = result["messages"][-1]
    assistant_content = last_msg.content

    # Write to L4 instantaneous memory
    append_l4_message(thread_id, "user", text)
    append_l4_message(thread_id, "assistant", assistant_content)

    # Increment turn counter & check L3 compression
    turn = increment_turn_count(thread_id)
    compressed_summary = None
    if turn >= 5:
        compressed_summary = _maybe_compress(thread_id)
        # Reset counter after compression (compression resets L4 too)
        from app.memory import reset_turn_count
        reset_turn_count(thread_id)

    return {
        "content": assistant_content,
        "thread_id": thread_id,
        "l3_summary": compressed_summary,
    }


# ============================================================
# Legacy wrapper (for backward compatibility with /agent/recommend)
# ============================================================

def recommend_tags(audience: str, goal: str, category: Optional[str] = None) -> dict:
    """Legacy wrapper: invokes the agent for a single-turn recommendation."""
    prompt = f"请为客群「{audience}」推荐适合「{goal}」营销目标的标签。"
    if category:
        prompt += f"优先关注「{category}」领域的标签。"
    result = run_tag_recommend_agent(prompt, thread_id=f"legacy_{audience}_{goal}")
    return {
        "recommendation": result["content"],
        "tags_used": [],
    }
