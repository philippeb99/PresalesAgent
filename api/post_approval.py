"""POST /v1/cases/{case_id}/approvals/{gate}: record a gate decision, or answer a tool approval.

Gate decision (gate = G1, G2, G3, G4, G5, G6a, G6b):
  Body: {"decision": "approve" | "approve_with_changes" | "reject", "comment": "..."}
Tool approval (gate = tool):
  Body: {"tool_use_id": "...", "result": "allow" | "deny"}
Only callers in PRESALES_APPROVERS may approve.
"""
import azure.functions as func
from shared import auth, case_table
from shared.anthropic_client import client
from shared.http import body_json, error, ok

bp = func.Blueprint()
GATES = {"G1", "G2", "G3", "G4", "G5", "G6A", "G6B"}
DECISIONS = {"approve", "approve_with_changes", "reject"}


@bp.route(route="v1/cases/{case_id}/approvals/{gate}", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def post_approval(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), req.route_params["case_id"], req.route_params["gate"], body_json(req) or {})


def handle(email: str, case_id: str, gate: str, body: dict) -> func.HttpResponse:
    if not auth.is_approver(email):
        return error(403, "Caller is not an approver", caller=email or None)
    case = case_table.get_case(case_id)
    if not case:
        return error(404, "Unknown case")
    c = client()

    if gate.lower() == "tool":
        result = str(body.get("result") or "").lower()
        if not body.get("tool_use_id") or result not in ("allow", "deny"):
            return error(400, "Tool approval needs 'tool_use_id' and 'result' allow or deny")
        c.beta.sessions.events.send(case["session_id"], events=[
            {"type": "user.tool_confirmation", "tool_use_id": body["tool_use_id"], "result": result}])
        case_table.update_case(case["RowKey"], status="running", last_actor=email)
        return ok({"case_id": case["RowKey"], "tool_use_id": body["tool_use_id"], "result": result}, 202)

    if gate.upper() not in GATES:
        return error(400, f"Unknown gate {gate}")
    decision = str(body.get("decision") or "").lower()
    if decision not in DECISIONS:
        return error(400, "Decision must be approve, approve_with_changes or reject")
    comment = str(body.get("comment") or "").strip()
    text = f"Gate {gate.upper()} decision by {email}: {decision.replace('_', ' ')}." + (f"\n{comment}" if comment else "")
    c.beta.sessions.events.send(case["session_id"], events=[
        {"type": "user.message", "content": [{"type": "text", "text": text}]}])
    case_table.update_case(case["RowKey"], status="running", last_actor=email,
                           **{f"gate_{gate.lower()}": decision})
    return ok({"case_id": case["RowKey"], "gate": gate.upper(), "decision": decision}, 202)
