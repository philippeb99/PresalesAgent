"""POST /oauth/token: relay Claude's token request to Microsoft without the 'resource' parameter.

Nothing is stored or logged. Microsoft still checks the client secret, the code and PKCE.
"""
import base64
import binascii
import urllib.error
import urllib.request
from urllib.parse import parse_qsl, unquote_plus, urlencode
import azure.functions as func
from shared import settings
from shared.http import ok

bp = func.Blueprint()
FIELDS = {"authorization_code": ("code", "redirect_uri", "code_verifier"), "refresh_token": ("refresh_token",)}


def refuse(code: str, message: str, status: int = 400) -> func.HttpResponse:
    return ok({"error": code, "error_description": message}, status)


def post_to_entra(form: dict):
    url = f"https://login.microsoftonline.com/{settings.TENANT_ID()}/oauth2/v2.0/token"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=urlencode(form).encode()), timeout=9) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@bp.route(route="oauth/token", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def oauth_token(req: func.HttpRequest) -> func.HttpResponse:
    form = dict(parse_qsl(req.get_body().decode("utf-8", "replace")))
    client_id, secret = form.get("client_id"), form.get("client_secret")
    header = req.headers.get("authorization", "")
    if header.lower().startswith("basic "):
        try:
            user, _, pw = base64.b64decode(header[6:]).decode().partition(":")
            client_id, secret = unquote_plus(user), unquote_plus(pw)
        except (binascii.Error, UnicodeDecodeError):
            return refuse("invalid_client", "Bad Authorization header", 401)
    if client_id != settings.CONNECTOR_CLIENT_ID() or not secret:
        return refuse("invalid_client", "Unknown client or missing secret", 401)
    grant = form.get("grant_type")
    if grant not in FIELDS:
        return refuse("unsupported_grant_type", "Use authorization_code or refresh_token")
    if grant == "authorization_code" and form.get("redirect_uri") != settings.CLAUDE_CALLBACK:
        return refuse("invalid_grant", "redirect_uri is not allowed")
    out = {"client_id": client_id, "client_secret": secret, "grant_type": grant,
           "scope": f"{settings.API_SCOPE()} offline_access", **{k: form[k] for k in FIELDS[grant] if form.get(k)}}
    try:
        status, body = post_to_entra(out)
    except OSError:
        return refuse("temporarily_unavailable", "Microsoft sign-in did not answer", 503)
    return func.HttpResponse(body, status_code=status, mimetype="application/json", headers={"Cache-Control": "no-store"})
