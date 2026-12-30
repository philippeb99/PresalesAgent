"""GET /oauth/authorize: send the user to Microsoft sign-in.

Entra refuses Claude's 'resource' parameter for this host name (AADSTS9010010), so it is left out here.
Only our connector and Claude's own callback address are accepted; PKCE is required.
"""
from urllib.parse import urlencode
import azure.functions as func
from shared import settings
from shared.http import error

bp = func.Blueprint()


@bp.route(route="oauth/authorize", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def oauth_authorize(req: func.HttpRequest) -> func.HttpResponse:
    p = req.params
    if p.get("client_id") != settings.CONNECTOR_CLIENT_ID():
        return error(400, "Unknown client_id")
    if p.get("redirect_uri") != settings.CLAUDE_CALLBACK:
        return error(400, "redirect_uri is not allowed")
    if p.get("response_type") != "code" or not p.get("code_challenge") or p.get("code_challenge_method") != "S256":
        return error(400, "Authorization code flow with S256 PKCE is required")
    query = {k: p[k] for k in ("client_id", "redirect_uri", "response_type", "state", "code_challenge",
                               "code_challenge_method") if p.get(k)}
    query["scope"] = f"{settings.API_SCOPE()} offline_access"
    return func.HttpResponse(status_code=302, headers={"Cache-Control": "no-store", "Location":
        f"https://login.microsoftonline.com/{settings.TENANT_ID()}/oauth2/v2.0/authorize?{urlencode(query)}"})
