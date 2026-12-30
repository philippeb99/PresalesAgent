"""GET /v1/cases/{case_id}/artifacts: the files the agent has written to /mnt/session/outputs/."""
import azure.functions as func
from shared import auth, case_table, settings
from shared.anthropic_client import client
from shared.http import error, ok

bp = func.Blueprint()


@bp.route(route="v1/cases/{case_id}/artifacts", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def list_artifacts(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), req.route_params["case_id"])


def handle(email: str, case_id: str) -> func.HttpResponse:
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed", caller=email or None)
    case = case_table.get_case(case_id)
    if not case:
        return error(404, "Unknown case")
    files = []
    for f in client().beta.files.list(scope_id=case["session_id"], betas=[settings.BETA]):
        files.append({"file_id": f.id, "filename": getattr(f, "filename", None),
                      "size_bytes": getattr(f, "size_bytes", None), "created_at": getattr(f, "created_at", None),
                      "download": f"/v1/cases/{case['RowKey']}/artifacts/{f.id}"})
    return ok({"case_id": case["RowKey"], "artifacts": files})
