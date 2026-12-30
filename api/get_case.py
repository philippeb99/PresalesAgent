"""GET /v1/cases/{case_id}: where the case stands, the agent's latest message and pending tool approvals."""
import azure.functions as func
from shared import auth, case_table
from shared.anthropic_client import client
from shared.http import error, ok
from shared.session_view import summarise

bp = func.Blueprint()


@bp.route(route="v1/cases/{case_id}", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def get_case(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), req.route_params["case_id"])


def handle(email: str, case_id: str) -> func.HttpResponse:
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed", caller=email or None)
    case = case_table.get_case(case_id)
    if not case:
        return error(404, "Unknown case")
    events = list(client().beta.sessions.events.list(case["session_id"], order="asc", limit=100))
    view = summarise(events)
    return ok({"case_id": case["RowKey"], "company": case.get("company"), "channel": case.get("channel"),
               "requester": case.get("requester"), "session_id": case["session_id"],
               "state": view["state"], "last_webhook": case.get("last_webhook"),
               "agent_message": view["agent_message"], "pending_approvals": view["pending_approvals"],
               "gates": {k[5:].upper(): v for k, v in case.items() if k.startswith("gate_")},
               "updated": case.get("updated")})
