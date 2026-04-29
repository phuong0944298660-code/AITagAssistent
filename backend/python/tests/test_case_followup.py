from app import orchestrator


def test_call_java_cases_uses_keyword_param(monkeypatch):
    captured = {}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"cases": []}

    def fake_get(url, params=None, timeout=None):
        captured["url"] = url
        captured["params"] = params
        return Response()

    monkeypatch.setattr(orchestrator.httpx, "get", fake_get)

    assert orchestrator._call_java_cases(keyword="校园", audience="预付费") == []
    assert captured["params"] == {"keyword": "校园", "audience": "预付费"}


def test_case_list_response_adds_indexes():
    response = orchestrator._format_case_list_response([
        {"id": 10, "caseName": "校园套餐", "targetAudience": "预付费"},
        {"id": 11, "caseName": "5G升级", "targetAudience": "后付费"},
    ])

    assert response["type"] == "case_list"
    assert response["cases"][0]["index"] == 1
    assert response["cases"][1]["index"] == 2


def test_case_followup_resolves_second_displayed_case(monkeypatch):
    monkeypatch.setattr(orchestrator, "get_display_cases", lambda session_id: [
        {"index": 1, "id": 10, "caseName": "校园套餐", "targetAudience": "预付费"},
        {"index": 2, "id": 11, "caseName": "5G升级", "targetAudience": "后付费"},
    ])
    monkeypatch.setattr(orchestrator, "_call_java_case_detail", lambda case_id: {
        "id": case_id,
        "caseName": "5G升级",
        "targetAudience": "后付费",
        "marketingGoal": "提升5G渗透率",
        "channel": "App Push",
        "conversionRate": 18.5,
        "tags": [{"tagName": "5G合约到期月份", "tagCondition": "本月"}],
    })

    response = orchestrator._try_resolve_case_followup("第2个案例用了哪些标签", "session")

    assert response["type"] == "case_detail"
    assert response["case_detail"]["id"] == 11
    assert response["case_detail"]["tags"][0]["reason"]


def test_case_followup_pronoun_with_multiple_cases_clarifies(monkeypatch):
    monkeypatch.setattr(orchestrator, "get_display_cases", lambda session_id: [
        {"index": 1, "id": 10, "caseName": "校园套餐", "targetAudience": "预付费"},
        {"index": 2, "id": 11, "caseName": "5G升级", "targetAudience": "后付费"},
    ])

    response = orchestrator._try_resolve_case_followup("这个案例具体用了哪些标签", "session")

    assert response["type"] == "clarify"
    assert "请回复序号或案例名称" in response["content"]


def test_case_followup_pronoun_with_one_case_returns_detail(monkeypatch):
    monkeypatch.setattr(orchestrator, "get_display_cases", lambda session_id: [
        {"index": 1, "id": 10, "caseName": "校园套餐", "targetAudience": "预付费"},
    ])
    monkeypatch.setattr(orchestrator, "_call_java_case_detail", lambda case_id: {
        "id": case_id,
        "caseName": "校园套餐",
        "targetAudience": "预付费",
        "marketingGoal": "校园数据包推广",
        "channel": "短信",
        "conversionRate": 12.3,
        "tags": [{"tagName": "学生客户标识", "tagCondition": "= 是"}],
    })

    response = orchestrator._try_resolve_case_followup("这个案例具体用了哪些标签", "session")

    assert response["type"] == "case_detail"
    assert response["case_detail"]["tags"][0]["tagName"] == "学生客户标识"


def test_case_followup_numeric_reply_after_clarification(monkeypatch):
    monkeypatch.setattr(orchestrator, "get_display_cases", lambda session_id: [
        {"index": 1, "id": 10, "caseName": "校园套餐", "targetAudience": "预付费"},
        {"index": 2, "id": 11, "caseName": "5G升级", "targetAudience": "后付费"},
    ])
    monkeypatch.setattr(orchestrator, "_call_java_case_detail", lambda case_id: {
        "id": case_id,
        "caseName": "5G升级",
        "targetAudience": "后付费",
        "marketingGoal": "提升5G渗透率",
        "channel": "App Push",
        "conversionRate": 18.5,
        "tags": [{"tagName": "5G合约到期月份", "tagCondition": "本月"}],
    })

    response = orchestrator._try_resolve_case_followup("2", "session")

    assert response["type"] == "case_detail"
    assert response["case_detail"]["id"] == 11
