"""POST /v1/cases: validate the brief, create the case memory store, upload files, start the session.

Body: {"brief": {...Sales Case Brief...}, "files": [{"name": "rfp.pdf", "content_base64": "..."}],
       "channel": "claude" | "sharepoint" | "zoho_crm" | "api",
       "max_spend_usd": 2}   optional; can lower the standard cap per case, never raise it
Returns 201 {"case_id", "session_id", "case_store_id", "status"}.
"""
import base64
import azure.functions as func
from shared import auth, brief as brief_schema, case_table, settings
from shared.anthropic_client import client
from shared.http import body_json, error, ok
from shared.opening import opening_message

bp = func.Blueprint()


@bp.route(route="v1/cases", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def create_case(req: func.HttpRequest) -> func.HttpResponse:
    return handle(auth.caller_email(req.headers), body_json(req))


def spend_cap_cents(requested):
    """The lower of the standard cap and the requested one. Raises ValueError on a bad request."""
    standard = settings.SESSION_BUDGET_CENTS()
    if requested is None:
        return standard
    if isinstance(requested, str):  # some Claude sessions send numbers as text
        requested = float(requested.strip())
    if isinstance(requested, bool) or not isinstance(requested, (int, float)) or not 0.01 <= requested <= 1_000_000:
        raise ValueError
    cents = int(round(requested * 100))
    return min(cents, int(standard)) if standard else cents


def handle(email: str, body) -> func.HttpResponse:
    """Used by the HTTP route and by the Claude connector (mcp_server.py)."""
    if not auth.is_allowed(email):
        return error(403, "Caller is not allowed to submit presales cases", caller=email or None)

    if not body or not isinstance(body.get("brief"), dict):
        return error(400, "Body must be JSON with a 'brief' object")
    brief = body["brief"]
    channel = str(body.get("channel") or "api")

    if not brief.get("case_id") or case_table.get_case(brief["case_id"]):
        brief["case_id"] = case_table.next_case_id()
    problems = brief_schema.errors(brief)
    if problems:
        return error(422, "The brief does not match the Sales Case Brief schema", problems=problems)

    try:
        cap = spend_cap_cents(body.get("max_spend_usd"))
    except ValueError:
        return error(400, "max_spend_usd must be a number of US dollars, 0.01 or more")

    c = client()
    case_id = brief["case_id"]
    store = c.beta.memory_stores.create(
        name=f"case-{case_id}",
        description=f"Working memory for presales case {case_id} ({brief['target']['company']}).")

    resources, names = [], []
    for f in body.get("files") or []:
        try:
            data = base64.b64decode(f["content_base64"], validate=True)
        except (KeyError, ValueError):
            return error(400, f"File {f.get('name')!r} needs valid content_base64")
        up = c.files.upload(file=(f["name"], data))
        resources.append({"type": "file", "file_id": up.id, "mount_path": f"/{f['name']}"})
        names.append(f["name"])
    resources.append({"type": "memory_store", "memory_store_id": settings.LEARNINGS_STORE_ID(), "access": "read_only",
                      "instructions": "Curated Scope presales learnings: rules, products, segments, method. Read-only."})
    resources.append({"type": "memory_store", "memory_store_id": store.id, "access": "read_write",
                      "instructions": f"Case memory for {case_id}: case state, decisions and notes for this case only."})

    extra = {}
    if cap:
        extra["budget"] = {"type": "limit", "max_list_cost": {"amount": str(cap), "currency": "USD"}}
    session = c.beta.sessions.create(
        agent=settings.AGENT_ID(), environment_id=settings.ENVIRONMENT_ID(), vault_ids=[settings.VAULT_ID()],
        resources=resources, title=f"{case_id} {brief['target']['company']}",
        metadata={"case_id": case_id, "channel": channel},
        initial_events=[{"type": "user.message",
                         "content": [{"type": "text", "text": opening_message(brief, names, channel)}]}],
        **extra)

    case_table.create_case(case_id, session_id=session.id, store_id=store.id, status="running",
                           requester=email, channel=channel, company=brief["target"]["company"])
    return ok({"case_id": case_id, "session_id": session.id, "case_store_id": store.id, "status": "running",
               "spend_cap_usd": int(cap) / 100 if cap else None}, 201)
