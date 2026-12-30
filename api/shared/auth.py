"""Caller identity.

Pilot: every endpoint needs a function key, and the Function App runs with Microsoft Entra ID
sign-in (App Service Authentication), which adds the X-MS-CLIENT-PRINCIPAL header.
The caller's email must be in PRESALES_ALLOWED_USERS; approvals also need PRESALES_APPROVERS.
"""
import base64
import json
from . import settings


def caller_email(headers) -> str:
    raw = headers.get("x-ms-client-principal")
    if raw:
        try:
            principal = json.loads(base64.b64decode(raw))
            for claim in principal.get("claims", []):
                if claim.get("typ") in ("preferred_username", "email", "upn",
                                         "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress"):
                    return str(claim.get("val", "")).lower()
        except (ValueError, TypeError):
            return ""
    name = headers.get("x-ms-client-principal-name")
    return name.lower() if name else ""


def is_allowed(email: str) -> bool:
    return bool(email) and email in settings.ALLOWED_USERS()


def is_approver(email: str) -> bool:
    return bool(email) and email in settings.APPROVERS()
