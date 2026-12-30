"""Verify the Entra ID access token Claude sends to /mcp.

/mcp is outside App Service sign-in (Claude needs its own 401 format), so every check is made here:
signature, issuer (Scope tenant), audience (this API), expiry, calling app (the connector), scope.
"""
import jwt
from . import settings

_jwks = None


class InvalidToken(Exception):
    pass


def signing_key(token: str):
    global _jwks
    if _jwks is None:
        _jwks = jwt.PyJWKClient(f"https://login.microsoftonline.com/{settings.TENANT_ID()}/discovery/v2.0/keys", timeout=8)
    return _jwks.get_signing_key_from_jwt(token).key


def caller_email(authorization: str) -> str:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise InvalidToken("missing bearer token")
    try:
        claims = jwt.decode(token.strip(), signing_key(token.strip()), algorithms=["RS256"],
                            audience=settings.API_CLIENT_ID(),
                            issuer=f"https://login.microsoftonline.com/{settings.TENANT_ID()}/v2.0",
                            options={"require": ["exp", "iss", "aud"]})
    except jwt.PyJWTError as e:
        raise InvalidToken(type(e).__name__) from e
    if claims.get("tid") != settings.TENANT_ID():
        raise InvalidToken("wrong tenant")
    if claims.get("azp") != settings.CONNECTOR_CLIENT_ID():
        raise InvalidToken("wrong client application")
    if "user_impersonation" not in str(claims.get("scp", "")).split():
        raise InvalidToken("missing scope")
    email = claims.get("upn") or claims.get("preferred_username") or ""
    if not email:
        raise InvalidToken("no user in token")
    return email.lower()
