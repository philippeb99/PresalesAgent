"""GET /.well-known/oauth-authorization-server: the sign-in relay's endpoints (RFC 8414)."""
import azure.functions as func
from shared import settings
from shared.http import ok

bp = func.Blueprint()


@bp.route(route=".well-known/oauth-authorization-server", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def oauth_metadata(req: func.HttpRequest) -> func.HttpResponse:
    base = settings.BASE_URL()
    return ok({"issuer": base, "authorization_endpoint": f"{base}/oauth/authorize", "token_endpoint": f"{base}/oauth/token",
               "response_types_supported": ["code"], "grant_types_supported": ["authorization_code", "refresh_token"],
               "code_challenge_methods_supported": ["S256"],
               "token_endpoint_auth_methods_supported": ["client_secret_post", "client_secret_basic"],
               "scopes_supported": [settings.API_SCOPE(), "offline_access"]})
