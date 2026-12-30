"""GET /v1/cases: the 20 most recent cases."""
import azure.functions as func
from shared import auth, case_table
from shared.http import error, ok

bp = func.Blueprint()


@bp.route(route="v1/cases", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def list_cases(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers))


def handle(email: str) -> func.HttpResponse:
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed", caller=email or None)
    keys = ("company", "status", "requester", "channel", "created", "updated")
    return ok({"cases": [{"case_id": c["RowKey"], **{k: c.get(k) for k in keys}} for c in case_table.recent_cases()]})
