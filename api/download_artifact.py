"""GET /v1/cases/{case_id}/artifacts/{file_id}: download one output file of the case."""
import mimetypes
import azure.functions as func
from shared import auth, case_table, settings
from shared.anthropic_client import client
from shared.http import error

bp = func.Blueprint()


@bp.route(route="v1/cases/{case_id}/artifacts/{file_id}", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def download_artifact(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), req.route_params["case_id"], req.route_params["file_id"])


def handle(email: str, case_id: str, file_id: str) -> func.HttpResponse:
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed", caller=email or None)
    return send_file(case_id, file_id)


def send_file(case_id: str, file_id: str) -> func.HttpResponse:
    """The file itself; callers have already been authorized."""
    case = case_table.get_case(case_id)
    if not case:
        return error(404, "Unknown case")
    c = client()
    owned = {f.id: f for f in c.beta.files.list(scope_id=case["session_id"], betas=[settings.BETA])}
    if file_id not in owned:
        return error(404, "That file does not belong to this case")
    name = getattr(owned[file_id], "filename", None) or file_id
    data = c.files.download(file_id).read()
    return func.HttpResponse(data, status_code=200,
                             mimetype=mimetypes.guess_type(name)[0] or "application/octet-stream",
                             headers={"Content-Disposition": f'attachment; filename="{name.split("/")[-1]}"'})
