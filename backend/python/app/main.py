import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from app.config import settings
from app.vector_store import init_vector_store, search_tags, get_all_tags_by_audience
from app.rag import rag_query
from app.agent import recommend_tags, run_tag_recommend_agent
from app.orchestrator import orchestrate, classify_intent

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        init_vector_store()
    except Exception as e:
        print(f"[Startup] Vector store init warning: {e}")
    yield
    # Shutdown
    pass

app = FastAPI(
    title="DMP Tag AI Service",
    description="Python AI service for DMP tag Q&A assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class RagQueryRequest(BaseModel):
    question: str
    k: int = 5

class RagQueryResponse(BaseModel):
    answer: str
    sources: List[dict]

class IntentRequest(BaseModel):
    text: str
    history: str = ""

class RecommendRequest(BaseModel):
    audience: str
    goal: str
    category: Optional[str] = None

class RecommendResponse(BaseModel):
    recommendation: str
    tags_used: List[str]

class AgentChatRequest(BaseModel):
    text: str
    thread_id: str = "default"

class AgentChatResponse(BaseModel):
    content: str
    thread_id: str
    l3_summary: Optional[str] = None

class ChatRequest(BaseModel):
    text: str
    history: str = ""
    session_id: str = "default"

class TagSearchRequest(BaseModel):
    query: str
    audience: Optional[str] = None
    category: Optional[str] = None
    k: int = 10

class HealthResponse(BaseModel):
    status: str
    vector_db_docs: int
    redis_connected: bool

# Endpoints
@app.get("/health", response_model=HealthResponse)
def health():
    from app.vector_store import get_vector_store
    from app.memory import get_redis
    vector_count = 0
    redis_ok = False
    try:
        store = get_vector_store()
        vector_count = store._collection.count()
    except Exception:
        pass
    try:
        r = get_redis()
        r.ping()
        redis_ok = True
    except Exception:
        pass
    status = "ok" if (vector_count > 0 and redis_ok) else "degraded"
    return {"status": status, "vector_db_docs": vector_count, "redis_connected": redis_ok}

@app.post("/rag/query", response_model=RagQueryResponse)
def rag_query_endpoint(req: RagQueryRequest):
    result = rag_query(req.question, k=req.k)
    return result

@app.post("/intent/classify")
def intent_classify_endpoint(req: IntentRequest):
    result = classify_intent(req.text, req.history)
    return result

@app.post("/agent/recommend", response_model=RecommendResponse)
def agent_recommend_endpoint(req: RecommendRequest):
    result = recommend_tags(req.audience, req.goal, req.category)
    return result

@app.post("/agent/chat", response_model=AgentChatResponse)
def agent_chat_endpoint(req: AgentChatRequest):
    result = run_tag_recommend_agent(req.text, thread_id=req.thread_id)
    return result

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    """Central orchestrator entry point."""
    result = orchestrate(req.text, history=req.history, session_id=req.session_id)
    return result

@app.post("/tags/search")
def tags_search_endpoint(req: TagSearchRequest):
    filters = {}
    if req.audience:
        filters["audience"] = req.audience
    docs = search_tags(req.query, k=req.k, filters=filters if filters else None)
    results = []
    for d in docs:
        results.append({
            "tag_name": d.metadata.get("tag_name", ""),
            "audience": d.metadata.get("audience", ""),
            "category": d.metadata.get("category", ""),
            "sub_category": d.metadata.get("sub_category", ""),
            "field": d.metadata.get("field", ""),
            "content": d.page_content,
        })
    return {"results": results}

@app.get("/tags/audience/{audience}")
def tags_by_audience(audience: str):
    tags = get_all_tags_by_audience(audience)
    return {"tags": tags}

@app.get("/memory/summary/{thread_id}")
def memory_summary(thread_id: str):
    from app.memory import get_l3_summary, get_l4_messages, get_turn_count
    l3 = get_l3_summary(thread_id)
    l4 = get_l4_messages(thread_id)
    turns = get_turn_count(thread_id)
    return {
        "thread_id": thread_id,
        "l3_summary": l3,
        "l4_messages_count": len(l4),
        "l4_messages": l4,
        "turns_since_compression": turns,
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
