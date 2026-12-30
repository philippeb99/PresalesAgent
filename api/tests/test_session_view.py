from shared.session_view import summarise


def ev(t, **k):
    return {"type": t, **k}


def test_waiting_reply_returns_text_since_last_user_message():
    events = [ev("user.message"), ev("agent.message", content=[{"type": "text", "text": "old"}]),
              ev("user.message"), ev("agent.message", content=[{"type": "text", "text": "Gate G1: "}]),
              ev("agent.message", content=[{"type": "text", "text": "questions"}]),
              ev("session.status_idle", stop_reason={"type": "end_turn"})]
    v = summarise(events)
    assert v["state"] == "waiting_reply"
    assert v["agent_message"] == "Gate G1: questions"


def test_pending_tool_approval_until_confirmed():
    events = [ev("user.message"),
              ev("agent.mcp_tool_use", id="evt_1", name="createRecords", mcp_server_name="zoho-crm",
                 evaluated_permission="ask", input={"module": "Deals"}),
              ev("session.status_idle", stop_reason={"type": "requires_action", "event_ids": ["evt_1"]})]
    v = summarise(events)
    assert v["state"] == "waiting_approval"
    assert v["pending_approvals"][0]["tool"] == "createRecords"
    events += [ev("user.tool_confirmation", tool_use_id="evt_1", result="deny")]
    v = summarise(events)
    assert v["pending_approvals"] == [] and v["state"] == "running"


def test_budget_and_end_states():
    assert summarise([ev("session.status_idle", stop_reason={"type": "budget_reached"})])["state"] == "budget_reached"
    assert summarise([ev("session.status_terminated")])["state"] == "ended"
