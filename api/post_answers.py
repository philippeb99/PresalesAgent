"""POST /v1/cases/{case_id}/answers: send the requester's answers or instructions to the agent.

Body: {"text": "..."}. The message is prefixed with who sent it.
"""
import azure.functions as func
from shared import auth, case_table
from shared.anthropic_client import client
from shared.http import body_json, error, ok

bp = func.Blueprint()


@bp.route(route="v1/cases/{case_id}/answers", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def post_answers(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), req.route_params["case_id"], body_json(req) or {})


def handle(email: str, case_id: str, body: dict) -> func.HttpResponse:
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed", caller=email or None)
    case = case_table.get_case(case_id)
    if not case:
        return error(404, "Unknown case")
    text = str(body.get("text") or "").strip()
    if not text:
        return error(400, "Body must be JSON with a non-empty 'text'")
    client().beta.sessions.events.send(case["session_id"], events=[
        {"type": "user.message", "content": [{"type": "text", "text": f"Answer from {email}:\n{text}"}]}])
    case_table.update_case(case["RowKey"], status="running", last_actor=email)
    return ok({"case_id": case["RowKey"], "status": "running"}, 202)
