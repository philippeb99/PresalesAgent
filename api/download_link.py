"""GET /dl?c=..&f=..&e=..&s=..: one output file through a signed 15-minute link."""
import azure.functions as func
import download_artifact
from shared import links
from shared.http import error

bp = func.Blueprint()


@bp.route(route="dl", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def download_link(req: func.HttpRequest) -> func.HttpResponse:
    case_id, file_id = req.params.get("c", ""), req.params.get("f", "")
    if not links.is_valid(case_id, file_id, req.params.get("e"), req.params.get("s")):
        return error(403, "This link has expired or is not valid. Ask Claude for a new one.")
    return download_artifact.send_file(case_id, file_id)
