"""
Four-layer memory model implementation.

L4 瞬时记忆 (Instantaneous): Redis — last 5 turns raw messages, TTL=24h
L3 短期记忆 (Short-term): Chroma — compressed session summary updated every 5 turns
L2 长期记忆 (Long-term): Chroma — user preference profile (future work)
L1 固定记忆 (Fixed): Chroma/MySQL — tag knowledge base, case library
"""

import json
import pickle
import time
from typing import Any, Optional

import redis
from langchain.schema import Document
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    RunnableConfig,
)

from app.config import settings
from app.vector_store import get_embeddings

# ============================================================
# Redis Client (L4)
# ============================================================

_redis_client: Optional[redis.Redis] = None
_redis_disabled_until = 0.0


class _UnavailableRedis:
    def get(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def setex(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def incr(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def expire(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def delete(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def ping(self, *args, **kwargs):
        raise redis.ConnectionError("Redis is temporarily unavailable")

    def close(self):
        pass


def _reset_redis_client():
    global _redis_client, _redis_disabled_until
    if _redis_client is not None:
        try:
            _redis_client.close()
        except redis.RedisError:
            pass
    _redis_client = None
    _redis_disabled_until = time.time() + 60


def get_redis() -> redis.Redis:
    global _redis_client
    if time.time() < _redis_disabled_until:
        return _UnavailableRedis()
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password or None,
            decode_responses=False,  # we store bytes (pickle)
            socket_connect_timeout=1,
            socket_timeout=1,
            retry_on_timeout=False,
        )
    return _redis_client


# ============================================================
# Redis Checkpointer for LangGraph (L4 Instantaneous Memory)
# ============================================================

class RedisCheckpointSaver(BaseCheckpointSaver):
    """LangGraph checkpointer backed by Redis with 24h TTL."""

    TTL_SECONDS = 24 * 3600  # 24h

    def _key(self, thread_id: str, checkpoint_ns: str, checkpoint_id: str) -> str:
        return f"lg:ckpt:{thread_id}:{checkpoint_ns}:{checkpoint_id}"

    def _latest_key(self, thread_id: str, checkpoint_ns: str) -> str:
        return f"lg:latest:{thread_id}:{checkpoint_ns}"

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        r = get_redis()
        thread_id = config["configurable"].get("thread_id", "default")
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"].get("checkpoint_id")

        try:
            if checkpoint_id is None:
                # Fetch latest
                latest_key = self._latest_key(thread_id, checkpoint_ns)
                ckpt_id = r.get(latest_key)
                if ckpt_id is None:
                    return None
                checkpoint_id = ckpt_id.decode("utf-8") if isinstance(ckpt_id, bytes) else ckpt_id

            key = self._key(thread_id, checkpoint_ns, checkpoint_id)
            data = r.get(key)
            if data is None:
                return None
        except redis.RedisError:
            _reset_redis_client()
            return None

        try:
            payload = pickle.loads(data)
            return CheckpointTuple(
                config=config,
                checkpoint=payload["checkpoint"],
                metadata=payload.get("metadata", {}),
                parent_config=payload.get("parent_config"),
                pending_writes=payload.get("pending_writes", []),
            )
        except Exception:
            return None

    def list(self, config: RunnableConfig, *, filter=None, before=None, limit=None):
        # Simplified: yield latest only for now
        tup = self.get_tuple(config)
        if tup:
            yield tup

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions=None,
    ) -> RunnableConfig:
        r = get_redis()
        thread_id = config["configurable"].get("thread_id", "default")
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = checkpoint["id"]

        key = self._key(thread_id, checkpoint_ns, checkpoint_id)
        payload = {
            "checkpoint": checkpoint,
            "metadata": metadata,
            "parent_config": config.get("configurable", {}).get("checkpoint_id"),
            "pending_writes": [],
        }

        try:
            r.setex(key, self.TTL_SECONDS, pickle.dumps(payload))
            latest_key = self._latest_key(thread_id, checkpoint_ns)
            r.setex(latest_key, self.TTL_SECONDS, checkpoint_id)
        except redis.RedisError:
            _reset_redis_client()

        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }

    def put_writes(self, config: RunnableConfig, writes, task_id):
        # Writes are ephemeral; skip for simplicity or store separately if needed
        pass


# ============================================================
# L4 Raw Message Access
# ============================================================

def get_l4_messages(thread_id: str) -> list[dict]:
    """Retrieve raw conversation messages from L4 Redis (last 5 turns)."""
    r = get_redis()
    key = f"l4:messages:{thread_id}"
    try:
        data = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return []
    if data is None:
        return []
    try:
        msgs = pickle.loads(data)
        return msgs[-10:] if isinstance(msgs, list) else []
    except Exception:
        return []


def append_l4_message(thread_id: str, role: str, content: str):
    """Append a message to L4 and trim to last 10 messages (5 turns)."""
    r = get_redis()
    key = f"l4:messages:{thread_id}"
    try:
        data = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return
    messages = []
    if data:
        try:
            messages = pickle.loads(data)
        except Exception:
            messages = []
    if not isinstance(messages, list):
        messages = []
    messages.append({"role": role, "content": content, "ts": time.time()})
    # Keep last 10
    messages = messages[-10:]
    try:
        r.setex(key, RedisCheckpointSaver.TTL_SECONDS, pickle.dumps(messages))
    except redis.RedisError:
        _reset_redis_client()


# ============================================================
# L3 Short-term Memory Compression (Chroma)
# ============================================================

from langchain.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

_L3_SYSTEM_PROMPT = """你是一个会话摘要助手。请将以下对话内容压缩为一段简洁的摘要。

摘要要求：
1. 保留用户的核心意图、已确认的槽位（如客群、营销目标）、关键决策和最终结果。
2. 删除寒暄、重复确认、过渡语句。
3. 字数控制在 200 字以内。
4. 使用第三人称客观描述。

对话内容：
{conversation}

请直接输出摘要文本，不要加任何前缀。"""

_l3_llm: Optional[ChatOpenAI] = None
_l3_vector_store = None

def _get_l3_llm() -> ChatOpenAI:
    global _l3_llm
    if _l3_llm is None:
        _l3_llm = ChatOpenAI(
            model=settings.llm_model,
            openai_api_base=settings.llm_base_url,
            openai_api_key=settings.llm_api_key,
            temperature=0.2,
            max_tokens=512,
        )
    return _l3_llm


def _get_l3_store():
    global _l3_vector_store
    if _l3_vector_store is None:
        from langchain_community.vectorstores import Chroma
        _l3_vector_store = Chroma(
            persist_directory=settings.vector_db_path,
            embedding_function=get_embeddings(),
            collection_name="session_summaries"
        )
    return _l3_vector_store


def compress_session(thread_id: str) -> Optional[str]:
    """Compress L4 raw messages into L3 short-term memory summary."""
    messages = get_l4_messages(thread_id)
    if len(messages) < 6:
        return None  # Not enough to compress

    # Build conversation text
    lines = []
    for m in messages:
        role = m.get("role", "")
        content = m.get("content", "")
        lines.append(f"{role}: {content}")
    conversation = "\n".join(lines)

    # LLM compression
    prompt = ChatPromptTemplate.from_template(_L3_SYSTEM_PROMPT)
    chain = prompt | _get_l3_llm()
    result = chain.invoke({"conversation": conversation})
    summary = result.content.strip()

    # Store in Chroma (L3)
    store = _get_l3_store()
    doc = Document(
        page_content=summary,
        metadata={"thread_id": thread_id, "ts": time.time(), "type": "session_summary"}
    )
    store.add_documents([doc])
    store.persist()

    # Clear L4 (keep last 2 messages for continuity)
    r = get_redis()
    key = f"l4:messages:{thread_id}"
    trimmed = messages[-2:]
    try:
        r.setex(key, RedisCheckpointSaver.TTL_SECONDS, pickle.dumps(trimmed))
    except redis.RedisError:
        _reset_redis_client()

    return summary


def get_l3_summary(thread_id: str) -> Optional[str]:
    """Retrieve latest L3 summary for a thread."""
    store = _get_l3_store()
    docs = store.similarity_search(
        "session_summary",
        k=1,
        filter={"$and": [{"thread_id": {"$eq": thread_id}}, {"type": {"$eq": "session_summary"}}]}
    )
    if docs:
        return docs[0].page_content
    return None


# ============================================================
# Turn counter helper
# ============================================================

def get_turn_count(thread_id: str) -> int:
    r = get_redis()
    key = f"l4:turns:{thread_id}"
    try:
        val = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return 0
    return int(val) if val else 0


def increment_turn_count(thread_id: str) -> int:
    r = get_redis()
    key = f"l4:turns:{thread_id}"
    try:
        new_val = r.incr(key)
        r.expire(key, RedisCheckpointSaver.TTL_SECONDS)
        return new_val
    except redis.RedisError:
        _reset_redis_client()
        return 0


def reset_turn_count(thread_id: str):
    r = get_redis()
    key = f"l4:turns:{thread_id}"
    try:
        r.delete(key)
    except redis.RedisError:
        _reset_redis_client()


# ============================================================
# Pending Slot State (Clarification State Machine)
# ============================================================

def get_pending_slots(session_id: str) -> Optional[dict]:
    """Retrieve pending clarification state from Redis (L4)."""
    r = get_redis()
    key = f"pending:slots:{session_id}"
    try:
        data = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return None
    if data is None:
        return None
    try:
        return json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
    except Exception:
        return None


def set_pending_slots(session_id: str, state: dict):
    """Store pending clarification state to Redis (L4) with TTL."""
    r = get_redis()
    key = f"pending:slots:{session_id}"
    try:
        r.setex(key, RedisCheckpointSaver.TTL_SECONDS, json.dumps(state, ensure_ascii=False))
    except redis.RedisError:
        _reset_redis_client()


def clear_pending_slots(session_id: str):
    """Clear pending clarification state."""
    r = get_redis()
    key = f"pending:slots:{session_id}"
    try:
        r.delete(key)
    except redis.RedisError:
        _reset_redis_client()


# ============================================================
# Display Tags State (for list selection resolution)
# ============================================================

def set_display_tags(session_id: str, tags: list[dict]):
    """Store the last displayed tag list to Redis (L4) with TTL."""
    r = get_redis()
    key = f"display:tags:{session_id}"
    try:
        r.setex(key, RedisCheckpointSaver.TTL_SECONDS, json.dumps(tags, ensure_ascii=False))
    except redis.RedisError:
        _reset_redis_client()


def get_display_tags(session_id: str) -> list[dict]:
    """Retrieve the last displayed tag list from Redis (L4)."""
    r = get_redis()
    key = f"display:tags:{session_id}"
    try:
        data = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return []
    if data is None:
        return []
    try:
        return json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
    except Exception:
        return []


# ============================================================
# Display Cases State (for case follow-up resolution)
# ============================================================

def set_display_cases(session_id: str, cases: list[dict]):
    """Store the last displayed case list to Redis (L4) with TTL."""
    r = get_redis()
    key = f"display:cases:{session_id}"
    try:
        r.setex(key, RedisCheckpointSaver.TTL_SECONDS, json.dumps(cases, ensure_ascii=False))
    except redis.RedisError:
        _reset_redis_client()


def get_display_cases(session_id: str) -> list[dict]:
    """Retrieve the last displayed case list from Redis (L4)."""
    r = get_redis()
    key = f"display:cases:{session_id}"
    try:
        data = r.get(key)
    except redis.RedisError:
        _reset_redis_client()
        return []
    if data is None:
        return []
    try:
        cases = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
        return cases if isinstance(cases, list) else []
    except Exception:
        return []
