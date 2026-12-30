"""POST /mcp: the Claude connector. MCP over Streamable HTTP, stateless, JSON responses.

Every tool goes through the same handlers as the HTTP API, so the same user and approver lists apply.
"""
import base64
import json
import logging
import azure.functions as func
import create_case
import download_artifact
import get_case
import list_artifacts
import list_cases
import post_answers
import post_approval
from shared import auth, brief as brief_schema, entra_token, links, settings
from shared.http import ok
from shared.mcp_tools import TOOLS

bp = func.Blueprint()
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
TEXT_TYPES = (".md", ".txt", ".json", ".csv")
MAX_TEXT = 120_000


class ToolError(Exception):
    pass


def data(response: func.HttpResponse) -> dict:
    body = json.loads(response.get_body())
    if response.status_code >= 400:
        raise ToolError(json.dumps(body, ensure_ascii=False))
    return body


def submit(email, a):
    brief = a["brief"]
    if not isinstance(brief, dict):
        raise ToolError("brief must be an object")
    if isinstance(brief.get("requester"), dict):
        brief["requester"]["email"] = email  # the signed-in user, not what the chat says
    brief["case_id"] = None
    files = []
    for f in a.get("files") or []:
        if "/" in f["name"] or "\\" in f["name"]:
            raise ToolError("File names must not contain a path")
        content = f.get("content_base64") or base64.b64encode(f.get("text", "").encode()).decode()
        if not content:
            raise ToolError(f"File {f['name']} is empty")
        files.append({"name": f["name"], "content_base64": content})
    return data(create_case.handle(email, {"brief": brief, "files": files, "channel": "claude",
                                            "max_spend_usd": a.get("max_spend_usd")}))


def outputs(email, a):
    result = data(list_artifacts.handle(email, a["case_id"]))
    for f in result["artifacts"]:
        f["download"] = links.make(a["case_id"], f["file_id"])
    return result


def read_output(email, a):
    r = download_artifact.handle(email, a["case_id"], a["file_id"])
    if r.status_code >= 400:
        data(r)
    name = r.headers["Content-Disposition"].split('filename="')[1].rstrip('"')
    if not name.lower().endswith(TEXT_TYPES):
        raise ToolError(f"{name} is not a text file. Use its download link from list_outputs.")
    text = r.get_body().decode("utf-8", "replace")
    return {"filename": name, "truncated": len(text) > MAX_TEXT, "text": text[:MAX_TEXT]}


HANDLERS = {
    "get_brief_format": lambda e, a: brief_schema.validator().schema,
    "submit_case": submit,
    "list_cases": lambda e, a: data(list_cases.handle(e)),
    "get_case": lambda e, a: data(get_case.handle(e, a["case_id"])),
    "answer_case": lambda e, a: data(post_answers.handle(e, a["case_id"], {"text": a["text"]})),
    "decide_gate": lambda e, a: data(post_approval.handle(e, a["case_id"], a["gate"],
                                                          {"decision": a["decision"], "comment": a.get("comment")})),
    "decide_tool_use": lambda e, a: data(post_approval.handle(e, a["case_id"], "tool",
                                                              {"tool_use_id": a["tool_use_id"], "result": a["result"]})),
    "list_outputs": outputs,
    "read_output": read_output,
}


def call_tool(email: str, params: dict) -> dict:
    name, args = params.get("name"), params.get("arguments") or {}
    spec = next((t for t in TOOLS if t["name"] == name), None)
    try:
        if not spec:
            raise ToolError(f"Unknown tool {name}")
        missing = [k for k in spec["inputSchema"]["required"] if k not in args]
        if missing:
            raise ToolError(f"Missing: {', '.join(missing)}")
        text, failed = json.dumps(HANDLERS[name](email, args), ensure_ascii=False, default=str), False
    except ToolError as e:
        text, failed = str(e), True
    except Exception:
        logging.exception("MCP tool %s failed", name)
        text, failed = "The Presales API could not complete this. Check the case before trying again.", True
    return {"content": [{"type": "text", "text": text}], "isError": failed}


@bp.route(route="mcp", methods=["POST", "GET", "DELETE"], auth_level=func.AuthLevel.ANONYMOUS)
def mcp_server(req: func.HttpRequest) -> func.HttpResponse:
    try:
        email = entra_token.caller_email(req.headers.get("authorization"))
    except entra_token.InvalidToken as e:
        logging.info("MCP call refused: %s", e)
        return func.HttpResponse("Sign-in required", status_code=401, headers={"WWW-Authenticate":
            f'Bearer resource_metadata="{settings.BASE_URL()}/.well-known/oauth-protected-resource/mcp"'})
    if not auth.is_allowed(email):
        return ok({"error": "This account is not on the presales pilot list", "caller": email}, 403)
    if req.method != "POST":
        return func.HttpResponse(status_code=405, headers={"Allow": "POST"})
    try:
        msg = req.get_json()
    except ValueError:
        msg = None
    if not isinstance(msg, dict):
        return ok({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "One JSON-RPC message expected"}}, 400)
    if "id" not in msg:
        return func.HttpResponse(status_code=202)

    method, params = msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
                  "serverInfo": {"name": "scope-presales", "title": "Scope Presales", "version": "0.2.3"},
                  "instructions": "Submit and follow Scope presales cases. The user decides every gate and tool approval."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = call_tool(email, params)
    else:
        return ok({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"Unknown method {method}"}})
    return ok({"jsonrpc": "2.0", "id": msg["id"], "result": result})
