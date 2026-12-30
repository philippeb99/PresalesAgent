"""GET /.well-known/oauth-protected-resource[/mcp]: tells Claude where to sign in (RFC 9728)."""
import azure.functions as func
from shared import settings
from shared.http import ok

bp = func.Blueprint()


@bp.route(route=".well-known/oauth-protected-resource/{*path}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def oauth_resource_metadata(req: func.HttpRequest) -> func.HttpResponse:
    return ok({"resource": f"{settings.BASE_URL()}/mcp", "authorization_servers": [settings.BASE_URL()],
               "scopes_supported": [settings.API_SCOPE()], "bearer_methods_supported": ["header"]})
