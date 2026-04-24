import os
import pandas as pd
from typing import List, Optional
from langchain.schema import Document
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from app.config import settings

_embeddings: Optional[OpenAIEmbeddings] = None
_vector_store: Optional[Chroma] = None

def get_embeddings() -> OpenAIEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            openai_api_base=settings.llm_base_url,
            openai_api_key=settings.llm_api_key,
            chunk_size=100,
        )
    return _embeddings

def get_vector_store() -> Chroma:
    global _vector_store
    if _vector_store is None:
        _vector_store = Chroma(
            persist_directory=settings.vector_db_path,
            embedding_function=get_embeddings(),
            collection_name="tag_knowledge"
        )
    return _vector_store

def load_excel_tags(excel_path: str) -> pd.DataFrame:
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Excel not found: {excel_path}")
    df = pd.read_excel(excel_path)
    # Keep only rows with tag name
    df = df[df["标签名称"].notna()].copy()
    return df

def _is_roaming_tag(tag_name: str) -> str:
    """Determine if a tag is a roaming tag based on its name.

    Returns:
        "true" if tag_name contains "漫游" (actual roaming)
        "false" if tag_name contains "驻留" or "逗留" (location preference, NOT roaming)
        "" if neither (irrelevant to roaming)
    """
    if "漫游" in tag_name:
        return "true"
    if "驻留" in tag_name or "逗留" in tag_name:
        return "false"
    return ""

def build_documents(df: pd.DataFrame) -> List[Document]:
    docs: List[Document] = []
    for _, row in df.iterrows():
        tag_name = str(row.get("标签名称", "")).strip()
        meaning = str(row.get("业务含义", "")).strip()
        scenario = str(row.get("适用场景", "")).strip()
        audience = str(row.get("标签中类", "")).strip()
        category = str(row.get("客户领域分类", "")).strip()
        sub_category = str(row.get("客户领域二级分类", "")).strip()
        field = str(row.get("字段", "")).strip()
        table_name = str(row.get("英文表名", "")).strip()

        if not tag_name:
            continue

        page_content = f"标签名称：{tag_name}\n业务含义：{meaning}\n适用场景：{scenario}"
        metadata = {
            "tag_name": tag_name,
            "audience": audience,
            "category": category,
            "sub_category": sub_category,
            "field": field,
            "table_name": table_name,
        }
        is_roaming = _is_roaming_tag(tag_name)
        if is_roaming:
            metadata["is_roaming"] = is_roaming
        docs.append(Document(page_content=page_content, metadata=metadata))
    return docs

def init_vector_store(force: bool = False) -> Chroma:
    store = get_vector_store()
    count = store._collection.count()
    if count > 0 and not force:
        print(f"[VectorStore] Existing collection with {count} docs, skip init.")
        return store

    print(f"[VectorStore] Initializing from {settings.excel_path} ...")
    df = load_excel_tags(settings.excel_path)
    docs = build_documents(df)
    if not docs:
        raise ValueError("No valid tags found in Excel")

    # Recreate collection
    store.delete_collection()
    new_store = Chroma.from_documents(
        documents=docs,
        embedding=get_embeddings(),
        persist_directory=settings.vector_db_path,
        collection_name="tag_knowledge"
    )
    new_store.persist()
    global _vector_store
    _vector_store = new_store
    print(f"[VectorStore] Initialized {len(docs)} documents.")
    return new_store

def _build_chroma_filter(filters: dict) -> dict:
    """Convert plain dict filter to Chroma $and/$eq format."""
    if not filters:
        return {}
    conditions = []
    for key, value in filters.items():
        conditions.append({key: {"$eq": value}})
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def search_tags(query: str, k: int = 5, filters: Optional[dict] = None) -> List[Document]:
    store = get_vector_store()
    # Empty query: fall back to metadata-only filtering to avoid empty embedding error
    if not query or not query.strip():
        chroma_filter = _build_chroma_filter(filters) if filters else None
        results = store.get(where=chroma_filter, limit=k)
        docs: List[Document] = []
        for i, doc_text in enumerate(results.get("documents", [])):
            meta = results["metadatas"][i] if i < len(results.get("metadatas", [])) else {}
            docs.append(Document(page_content=doc_text, metadata=meta))
        return docs
    kwargs = {"k": k}
    if filters:
        kwargs["filter"] = _build_chroma_filter(filters)
    return store.similarity_search(query, **kwargs)

def get_all_tags_by_audience(audience: str) -> List[dict]:
    store = get_vector_store()
    results = store.get(where={"audience": audience})
    tags = []
    for i, doc in enumerate(results.get("documents", [])):
        meta = results["metadatas"][i] if i < len(results["metadatas"]) else {}
        tags.append({
            "tag_name": meta.get("tag_name", ""),
            "audience": meta.get("audience", ""),
            "category": meta.get("category", ""),
            "sub_category": meta.get("sub_category", ""),
            "field": meta.get("field", ""),
            "table_name": meta.get("table_name", ""),
            "content": doc,
        })
    return tags
