from typing import List
from langchain.schema import Document
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from app.config import settings
from app.vector_store import search_tags

_SYSTEM_PROMPT = """你是移动运营商 DMP 标签资产助手。请根据以下检索到的标签信息，回答用户问题。
如果检索信息不足以回答，请明确告知。

重要业务语义约定：在本系统中，"漫游"仅指用户离开香港境外的漫游行为。
香港境内各子区域（如商场、医院、景点等）的驻留天数标签属于"位置偏好"，不属于漫游。
回答用户问题时，请严格区分漫游与驻留标签。

检索到的标签信息：
{context}

用户问题：{question}

请用中文回答，并引用标签名称。回答要求：
1. 先给出直接答案
2. 如涉及具体标签，列出标签名称、业务含义和适用场景
3. 如果信息不足，明确说明"根据现有标签知识库，无法找到足够信息回答该问题"
"""

_llm: ChatOpenAI | None = None

def get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=settings.llm_model,
            openai_api_base=settings.llm_base_url,
            openai_api_key=settings.llm_api_key,
            temperature=0.3,
            max_tokens=2048,
        )
    return _llm

def build_context(docs: List[Document]) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        parts.append(
            f"[{i}] 标签：{meta.get('tag_name', '')}\n"
            f"客群：{meta.get('audience', '')}\n"
            f"分类：{meta.get('category', '')} / {meta.get('sub_category', '')}\n"
            f"内容：{doc.page_content}\n"
        )
    return "\n---\n".join(parts)

def rag_query(question: str, k: int = 5) -> dict:
    docs = search_tags(question, k=k)
    context = build_context(docs)

    prompt = ChatPromptTemplate.from_template(_SYSTEM_PROMPT)
    chain = prompt | get_llm()
    answer = chain.invoke({"context": context, "question": question})

    sources = []
    for doc in docs:
        sources.append({
            "tag_name": doc.metadata.get("tag_name", ""),
            "audience": doc.metadata.get("audience", ""),
            "category": doc.metadata.get("category", ""),
            "sub_category": doc.metadata.get("sub_category", ""),
        })

    return {
        "answer": answer.content,
        "sources": sources,
    }
