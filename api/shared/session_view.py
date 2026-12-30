"""Read a session's event history and summarise where the case stands.

Pure function over event objects, so it can be tested without the API.
"""


def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _text(event) -> str:
    out = []
    for block in _get(event, "content", None) or []:
        if _get(block, "type") == "text":
            out.append(_get(block, "text", "") or "")
    return "".join(out)


def summarise(events: list) -> dict:
    """Return last agent message since the last user message, pending tool approvals and state."""
    last_user = -1
    for i, e in enumerate(events):
        if _get(e, "type") == "user.message":
            last_user = i
    tail = events[last_user + 1:]
    agent_text = "".join(_text(e) for e in tail if _get(e, "type") == "agent.message")

    confirmed = {_get(e, "tool_use_id") for e in events if _get(e, "type") == "user.tool_confirmation"}
    pending = []
    for e in events:
        if _get(e, "type") in ("agent.mcp_tool_use", "agent.tool_use", "agent.custom_tool_use") \
                and str(_get(e, "evaluated_permission", "")) == "ask" and _get(e, "id") not in confirmed:
            pending.append({"tool_use_id": _get(e, "id"),
                            "server": _get(e, "mcp_server_name", "") or "",
                            "tool": _get(e, "name", "") or "",
                            "input": _get(e, "input", {}) or {}})

    state = "running"
    for e in reversed(events):
        t = _get(e, "type", "")
        if t == "session.status_idle":
            stop = _get(_get(e, "stop_reason", None), "type", "") or ""
            state = {"requires_action": "waiting_approval", "budget_reached": "budget_reached"}.get(stop, "waiting_reply")
            break
        if t in ("session.status_terminated", "session.error"):
            state = "ended"
            break
        if t in ("user.message", "user.tool_confirmation"):
            state = "running"
            break
    return {"state": state, "agent_message": agent_text, "pending_approvals": pending}
