#!/usr/bin/env python3
"""
E2E System Integration Test for DMP Tag Q&A Assistant.
Tests Python AI Service, Java Backend, MySQL data, and Frontend proxy.
Run: python e2e_system_test.py
"""

import json
import sys
import traceback
from datetime import datetime

import httpx
import pymysql

# ============================================================
# Configuration
# ============================================================
PYTHON_URL = "http://localhost:8000"
JAVA_URL = "http://localhost:8080"
FRONTEND_URL = "http://localhost:5173"

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USERNAME", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "aitag_demo"),
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

# ANSI colors
PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
WARN = "\033[93mWARN\033[0m"
INFO = "\033[94mINFO\033[0m"

results = {"pass": 0, "fail": 0, "warn": 0}


def log(status, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {status} {msg}")
    if status == PASS:
        results["pass"] += 1
    elif status == FAIL:
        results["fail"] += 1
    elif status == WARN:
        results["warn"] += 1


def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ============================================================
# 1. Python AI Service Tests
# ============================================================
def test_python_health():
    try:
        r = httpx.get(f"{PYTHON_URL}/health", timeout=10)
        r.raise_for_status()
        data = r.json()
        assert data["status"] == "ok", f"status={data['status']}"
        assert data["vector_db_docs"] == 2166, f"docs={data['vector_db_docs']}"
        assert data["redis_connected"] is True
        log(PASS, f"Python /health — ok (docs={data['vector_db_docs']}, redis={data['redis_connected']})")
    except Exception as e:
        log(FAIL, f"Python /health — {e}")


def test_python_rag_query():
    try:
        payload = {"question": "什么是账户服务误差投诉标签？", "k": 3}
        r = httpx.post(f"{PYTHON_URL}/rag/query", json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
        assert "answer" in data and data["answer"]
        assert "sources" in data and len(data["sources"]) > 0
        log(PASS, f"Python /rag/query — returned {len(data['sources'])} sources")
    except Exception as e:
        log(FAIL, f"Python /rag/query — {e}")


def test_python_intent_classify():
    try:
        tests = [
            ("我想查一下5G套餐相关的标签", "tag_qa"),
            ("推荐一些营销标签", "tag_recommend"),
            ("查询之前5G推广的案例", "case_query"),
            ("帮我估算一下人群数量", "audience_estimate"),
        ]
        for text, expected in tests:
            payload = {"text": text, "history": ""}
            r = httpx.post(f"{PYTHON_URL}/intent/classify", json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            intent = data.get("intent", "")
            if expected in intent or intent == expected:
                log(PASS, f"Python /intent/classify — '{text[:20]}...' → {intent}")
            else:
                log(WARN, f"Python /intent/classify — '{text[:20]}...' expected ~{expected}, got {intent}")
    except Exception as e:
        log(FAIL, f"Python /intent/classify — {e}")


def test_python_agent_recommend():
    try:
        payload = {"audience": "后付费", "goal": "5G升级推广"}
        r = httpx.post(f"{PYTHON_URL}/agent/recommend", json=payload, timeout=45)
        r.raise_for_status()
        data = r.json()
        assert "recommendation" in data and data["recommendation"]
        log(PASS, f"Python /agent/recommend — returned recommendation")
    except Exception as e:
        log(FAIL, f"Python /agent/recommend — {e}")


def test_python_tags_search():
    try:
        payload = {"query": "投诉", "audience": "后付费", "k": 5}
        r = httpx.post(f"{PYTHON_URL}/tags/search", json=payload, timeout=15)
        r.raise_for_status()
        data = r.json()
        assert "results" in data and len(data["results"]) > 0
        log(PASS, f"Python /tags/search — returned {len(data['results'])} results")
    except Exception as e:
        log(FAIL, f"Python /tags/search — {e}")


def test_python_tags_by_audience():
    try:
        for aud in ["后付费", "预付费", "家宽"]:
            r = httpx.get(f"{PYTHON_URL}/tags/audience/{aud}", timeout=15)
            r.raise_for_status()
            data = r.json()
            assert "tags" in data and len(data["tags"]) > 0
            log(PASS, f"Python /tags/audience/{aud} — {len(data['tags'])} tags")
    except Exception as e:
        log(FAIL, f"Python /tags/audience — {e}")


# ============================================================
# 2. Java Backend Tests
# ============================================================
def test_java_tag_search():
    try:
        r = httpx.get(f"{JAVA_URL}/api/tags?q=5G", timeout=10)
        r.raise_for_status()
        data = r.json()
        assert "tags" in data and len(data["tags"]) > 0
        log(PASS, f"Java GET /api/tags?q=5G — {len(data['tags'])} results")
    except Exception as e:
        log(FAIL, f"Java GET /api/tags — {e}")


def test_java_case_list():
    try:
        r = httpx.get(f"{JAVA_URL}/api/cases", timeout=10)
        r.raise_for_status()
        data = r.json()
        cases = data.get("cases", []) if isinstance(data, dict) else data
        assert isinstance(cases, list) and len(cases) >= 20
        log(PASS, f"Java GET /api/cases — {len(cases)} cases returned")
    except Exception as e:
        log(FAIL, f"Java GET /api/cases — {e}")


def test_java_case_detail():
    try:
        r = httpx.get(f"{JAVA_URL}/api/cases/1", timeout=10)
        r.raise_for_status()
        data = r.json()
        assert "id" in data and "caseName" in data
        log(PASS, f"Java GET /api/cases/1 — caseName={data.get('caseName','')[:20]}")
    except Exception as e:
        log(FAIL, f"Java GET /api/cases/1 — {e}")


def test_java_chat_intents():
    try:
        intents = [
            ("什么是投诉标签？", "tag_qa"),
            ("查询一下5G升级的案例", "case_list"),
            ("帮我推荐一些营销标签", "recommendation"),
        ]
        for text, expected_type in intents:
            payload = {
                "text": text,
                "history": ""
            }
            r = httpx.post(f"{JAVA_URL}/api/chat", json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            msg_type = data.get("type", "")
            if expected_type in msg_type or msg_type == expected_type:
                log(PASS, f"Java POST /api/chat — '{text[:20]}...' → type={msg_type}")
            else:
                log(WARN, f"Java POST /api/chat — '{text[:20]}...' expected ~{expected_type}, got {msg_type}")
    except Exception as e:
        log(FAIL, f"Java POST /api/chat — {e}")


def test_java_recommend():
    try:
        payload = {"audience": "后付费", "goal": "5G推广"}
        r = httpx.post(f"{JAVA_URL}/api/recommend", json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
        assert "recommendation" in data and data["recommendation"]
        log(PASS, f"Java POST /api/recommend — returned recommendation")
    except Exception as e:
        log(FAIL, f"Java POST /api/recommend — {e}")


def test_java_estimate():
    try:
        payload = {
            "audience": "后付费",
            "conditions": [{"tagName": "近3个月月均ARPU", "operator": ">=", "value": "150"}]
        }
        r = httpx.post(f"{JAVA_URL}/api/audience/estimate", json=payload, timeout=15)
        r.raise_for_status()
        data = r.json()
        assert "totalUsers" in data or "estimate" in data
        log(PASS, f"Java POST /api/audience/estimate — returned estimate")
    except Exception as e:
        log(FAIL, f"Java POST /api/audience/estimate — {e}")


# ============================================================
# 3. MySQL Data Tests
# ============================================================
def test_mysql_cases():
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as cnt FROM marketing_case")
            case_cnt = cur.fetchone()["cnt"]
            assert case_cnt >= 20, f"case_cnt={case_cnt}"

            cur.execute("SELECT COUNT(*) as cnt FROM case_tag_relation")
            tag_cnt = cur.fetchone()["cnt"]
            assert tag_cnt >= 50, f"tag_cnt={tag_cnt}"

            cur.execute("SELECT COUNT(*) as cnt FROM audience_estimate_mock")
            est_cnt = cur.fetchone()["cnt"]
            assert est_cnt >= 3, f"est_cnt={est_cnt}"

            cur.execute("SELECT target_audience, COUNT(*) as cnt FROM marketing_case GROUP BY target_audience")
            audiences = {row["target_audience"]: row["cnt"] for row in cur.fetchall()}
            assert "后付费" in audiences
            assert "预付费" in audiences
            assert "家宽" in audiences

            log(PASS, f"MySQL — cases={case_cnt}, tags={tag_cnt}, mocks={est_cnt}, audiences={list(audiences.keys())}")
        conn.close()
    except Exception as e:
        log(FAIL, f"MySQL data validation — {e}")


def test_mysql_case_tags_are_real():
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT tr.tag_name
                FROM case_tag_relation tr
                JOIN marketing_case mc ON tr.case_id = mc.id
                LIMIT 10
            """)
            tags = [row["tag_name"] for row in cur.fetchall()]
            assert len(tags) > 0
            log(PASS, f"MySQL — sample real tags in cases: {tags[0][:30]}...")
        conn.close()
    except Exception as e:
        log(FAIL, f"MySQL case-tag relation — {e}")


# ============================================================
# 4. Frontend Tests
# ============================================================
def test_frontend_load():
    try:
        r = httpx.get(FRONTEND_URL, timeout=10)
        r.raise_for_status()
        assert "<!DOCTYPE html>" in r.text or "<html" in r.text.lower()
        log(PASS, f"Frontend {FRONTEND_URL} — HTML loaded ({len(r.text)} bytes)")
    except Exception as e:
        log(FAIL, f"Frontend load — {e}")


def test_frontend_api_proxy():
    try:
        # Vite proxy should forward /api/* to Java backend
        r = httpx.get(f"{FRONTEND_URL}/api/cases", timeout=10)
        r.raise_for_status()
        data = r.json()
        cases = data.get("cases", []) if isinstance(data, dict) else data
        assert isinstance(cases, list)
        log(PASS, f"Frontend proxy /api/cases — forwarded to Java, {len(cases)} cases")
    except Exception as e:
        log(FAIL, f"Frontend proxy — {e}")


# ============================================================
# 5. Cross-service Integration Tests
# ============================================================
def test_end_to_end_chat_tag_qa():
    try:
        # Frontend -> Java -> Python (RAG)
        payload = {
            "text": "什么是账户服务误差投诉标签？",
            "history": ""
        }
        r = httpx.post(f"{JAVA_URL}/api/chat", json=payload, timeout=45)
        r.raise_for_status()
        data = r.json()
        assert "content" in data or "answer" in data or "type" in data
        content = str(data.get("content", data.get("answer", "")))
        assert len(content) > 10
        log(PASS, f"E2E Chat TagQA — Java->Python RAG responded ({len(content)} chars)")
    except Exception as e:
        log(FAIL, f"E2E Chat TagQA — {e}")


def test_end_to_end_chat_recommend():
    try:
        payload = {
            "text": "我想做一个5G升级推广，目标客群是后付费",
            "history": ""
        }
        r = httpx.post(f"{JAVA_URL}/api/chat", json=payload, timeout=45)
        r.raise_for_status()
        data = r.json()
        content = str(data.get("content", data.get("answer", data.get("recommendation", ""))))
        assert len(content) > 10
        log(PASS, f"E2E Chat Recommend — Java->Python Agent responded ({len(content)} chars)")
    except Exception as e:
        log(FAIL, f"E2E Chat Recommend — {e}")


# ============================================================
# Main Runner
# ============================================================
def run_all_tests():
    print("\n" + "="*60)
    print("  DMP Tag Assistant — System Integration Test Suite")
    print("="*60)

    section("Python AI Service (FastAPI)")
    test_python_health()
    test_python_rag_query()
    test_python_intent_classify()
    test_python_agent_recommend()
    test_python_tags_search()
    test_python_tags_by_audience()

    section("Java Backend (Spring Boot)")
    test_java_tag_search()
    test_java_case_list()
    test_java_case_detail()
    test_java_chat_intents()
    test_java_recommend()
    test_java_estimate()

    section("MySQL Data Layer")
    test_mysql_cases()
    test_mysql_case_tags_are_real()

    section("Vue3 Frontend")
    test_frontend_load()
    test_frontend_api_proxy()

    section("Cross-service E2E")
    test_end_to_end_chat_tag_qa()
    test_end_to_end_chat_recommend()

    # Summary
    print("\n" + "="*60)
    print(f"  Results: {results['pass']} PASS | {results['fail']} FAIL | {results['warn']} WARN")
    print("="*60)

    if results["fail"] > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    run_all_tests()
