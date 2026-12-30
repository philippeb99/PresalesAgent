"""End-to-end calls through each function with fakes in place of Azure Tables and Anthropic."""
import base64
import json
import pathlib
import azure.functions as func
import pytest
from tests.fakes import FakeClient, FakeTable, principal

import anthropic_webhook, create_case, download_artifact, get_case, list_artifacts, list_cases, post_answers, post_approval

MODULES = (create_case, post_answers, post_approval, get_case, list_artifacts, download_artifact, anthropic_webhook,
           list_cases)
BRIEF = json.loads((pathlib.Path(__file__).resolve().parents[2] / "schemas" / "examples" /
                    "brief_partner_issued_es.json").read_text())


@pytest.fixture
def env(monkeypatch):
    table, client = FakeTable(), FakeClient()
    for m in MODULES:
        if hasattr(m, "case_table"):
            monkeypatch.setattr(m, "case_table", table)
        if hasattr(m, "client"):
            monkeypatch.setattr(m, "client", lambda: client)
    return table, client


def call(fn, method, url, who=None, body=None, **route):
    headers = {"x-ms-client-principal": principal(who)} if who else {}
    req = func.HttpRequest(method=method, url=url, headers=headers, route_params=route,
                           body=json.dumps(body).encode() if body is not None else b"")
    return fn.build().get_user_function()(req)


def test_create_case_starts_session_with_stores_and_files(env):
    table, client = env
    brief = dict(BRIEF, case_id=None)
    files = [{"name": "rfp.txt", "content_base64": base64.b64encode(b"hello").decode()}]
    r = call(create_case.create_case, "POST", "/v1/cases", "pb@scope.test", {"brief": brief, "files": files, "channel": "claude"})
    assert r.status_code == 201, r.get_body()
    out = json.loads(r.get_body())
    s = client.created_sessions[0]
    kinds = [(x["type"], x.get("access")) for x in s["resources"]]
    assert ("memory_store", "read_only") in kinds and ("memory_store", "read_write") in kinds and ("file", None) in kinds
    assert s["initial_events"][0]["type"] == "user.message" and "PSA-20261230-001" in s["initial_events"][0]["content"][0]["text"]
    assert table.cases[out["case_id"]]["session_id"] == "sesn_1"


def test_create_case_rejects_unknown_caller_and_bad_brief(env):
    assert call(create_case.create_case, "POST", "/v1/cases", "x@else.test", {"brief": BRIEF}).status_code == 403
    r = call(create_case.create_case, "POST", "/v1/cases", "pb@scope.test", {"brief": {"target": {}}})
    assert r.status_code == 422


def test_answers_status_approvals_artifacts_and_webhook(env):
    table, client = env
    table.create_case("PSA-20261230-009", session_id="sesn_9", status="running")
    r = call(post_answers.post_answers, "POST", "/x", "staff@scope.test", {"text": "Stakeholder is HSE"}, case_id="PSA-20261230-009")
    assert r.status_code == 202 and "Answer from staff@scope.test" in client.sent[-1][1][0]["content"][0]["text"]

    assert call(post_approval.post_approval, "POST", "/x", "staff@scope.test", {"decision": "approve"},
                case_id="PSA-20261230-009", gate="G2").status_code == 403
    r = call(post_approval.post_approval, "POST", "/x", "pb@scope.test", {"decision": "approve", "comment": "ok"},
             case_id="PSA-20261230-009", gate="g2")
    assert r.status_code == 202 and table.cases["PSA-20261230-009"]["gate_g2"] == "approve"
    r = call(post_approval.post_approval, "POST", "/x", "pb@scope.test", {"tool_use_id": "evt_1", "result": "deny"},
             case_id="PSA-20261230-009", gate="tool")
    assert r.status_code == 202 and client.sent[-1][1][0]["type"] == "user.tool_confirmation"

    client.events = [{"type": "user.message"}, {"type": "agent.message", "content": [{"type": "text", "text": "Q?"}]},
                     {"type": "session.status_idle", "stop_reason": {"type": "end_turn"}}]
    v = json.loads(call(get_case.get_case, "GET", "/x", "staff@scope.test", case_id="PSA-20261230-009").get_body())
    assert v["state"] == "waiting_reply" and v["agent_message"] == "Q?" and v["gates"] == {"G2": "approve"}

    a = json.loads(call(list_artifacts.list_artifacts, "GET", "/x", "pb@scope.test", case_id="PSA-20261230-009").get_body())
    assert a["artifacts"][0]["filename"] == "case/04_solution/design.docx"
    d = call(download_artifact.download_artifact, "GET", "/x", "pb@scope.test", case_id="PSA-20261230-009", file_id="file_out1")
    assert d.get_body() == b"DATA" and "design.docx" in d.headers["Content-Disposition"]
    assert call(download_artifact.download_artifact, "GET", "/x", "pb@scope.test",
                case_id="PSA-20261230-009", file_id="file_other").status_code == 404

    hook = {"id": "whe_1", "created_at": "2026-12-30T06:00:00Z", "data": {"type": "session.status_idled", "id": "sesn_9"}}
    assert call(anthropic_webhook.anthropic_webhook, "POST", "/x", None, hook).status_code == 200
    assert table.cases["PSA-20261230-009"]["status"] == "idle"
    assert call(anthropic_webhook.anthropic_webhook, "POST", "/x", None, hook).status_code == 200  # duplicate ignored
