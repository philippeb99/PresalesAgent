#!/usr/bin/env python3
"""One-time OAuth sign-in for an MCP server, stored straight into a Managed Agents vault.

Run in WSL from the repo root. You sign in in the browser; the tokens go from this
process to `ant beta:vaults:credentials create` on stdin. They are never printed,
logged or written to disk.

Usage:
  python3 scripts/mcp_vault_signin.py \
      --server-url https://claude-zohocrm.zohomcp.eu/mcp/message \
      --vault-id vlt_011Ci7LCWdntwkqnfRqVPBVA \
      --name "Zoho CRM"
Options:
  --scope "a b c"   Scopes to request (default: those the server advertises)
  --port 33418      Local callback port (http://localhost:<port>/callback)
  --client-id ID    Use a pre-registered OAuth client instead of dynamic registration
                    (you are prompted for its secret, if it has one)
  --dry-run         Sign in, then show the credential with secrets masked; store nothing

Standard library only (Python 3.9+). Requires the `ant` CLI signed in to the presales-agent workspace.
"""
import argparse
import base64
import getpass
import hashlib
import http.server
import os
import json
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone

UA = {"User-Agent": "scope-presales-agent-vault-signin/1.0", "Accept": "application/json"}


def http_json(url, data=None, headers=None, form=False):
    h = dict(UA)
    h.update(headers or {})
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            h["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}"), dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {"raw": raw[:300]}
        return e.code, parsed, dict(e.headers)


def first_ok(urls):
    for u in urls:
        try:
            status, data, _ = http_json(u)
        except (urllib.error.URLError, ValueError):
            continue
        if status == 200 and isinstance(data, dict) and data:
            return u, data
    return None, None


def protected_resource_metadata(server_url):
    p = urllib.parse.urlparse(server_url)
    origin = f"{p.scheme}://{p.netloc}"
    candidates = []
    # 1. The server's own 401 challenge (RFC 9728 resource_metadata)
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "vault-signin", "version": "1.0"}}}
    try:
        status, _, hdrs = http_json(server_url, init, {"Accept": "application/json, text/event-stream"})
        www = next((v for k, v in hdrs.items() if k.lower() == "www-authenticate"), "")
        if "resource_metadata=" in www:
            candidates.append(www.split("resource_metadata=")[1].split(",")[0].strip().strip('"'))
    except (urllib.error.URLError, ValueError):
        pass
    # 2. Well-known locations
    candidates += [f"{origin}/.well-known/oauth-protected-resource{p.path}",
                   f"{origin}/.well-known/oauth-protected-resource"]
    return first_ok(candidates)


def authorization_server_metadata(issuer):
    p = urllib.parse.urlparse(issuer)
    origin = f"{p.scheme}://{p.netloc}"
    path = p.path.rstrip("/")
    candidates = []
    if path:
        candidates += [f"{origin}/.well-known/oauth-authorization-server{path}",
                       f"{origin}/.well-known/openid-configuration{path}",
                       f"{issuer.rstrip('/')}/.well-known/oauth-authorization-server",
                       f"{issuer.rstrip('/')}/.well-known/openid-configuration"]
    candidates += [f"{origin}/.well-known/oauth-authorization-server",
                   f"{origin}/.well-known/openid-configuration"]
    return first_ok(candidates)


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    result = {}

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "code" in q or "error" in q:
            CallbackHandler.result = {k: v[0] for k, v in q.items()}
            msg = "Sign-in received. You can close this tab and return to the terminal."
        else:
            msg = "Waiting for the sign-in redirect."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(msg.encode())

    def log_message(self, *args):
        pass


def mask(cred):
    c = json.loads(json.dumps(cred))
    a = c["auth"]
    for k in ("access_token",):
        if a.get(k):
            a[k] = "***"
    r = a.get("refresh", {})
    if r.get("refresh_token"):
        r["refresh_token"] = "***"
    if r.get("token_endpoint_auth", {}).get("client_secret"):
        r["token_endpoint_auth"]["client_secret"] = "***"
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server-url", required=True)
    ap.add_argument("--vault-id", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--scope")
    ap.add_argument("--port", type=int, default=33418)
    ap.add_argument("--client-id")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    # Discovery
    prm_url, prm = protected_resource_metadata(a.server_url)
    if not prm or not prm.get("authorization_servers"):
        sys.exit("Could not find the server's OAuth metadata. It may use an API key instead (static_bearer).")
    issuer = prm["authorization_servers"][0]
    as_url, asm = authorization_server_metadata(issuer)
    if not asm:
        sys.exit(f"Could not read the authorization server metadata for {issuer}.")
    print(f"Resource metadata: {prm_url}")
    print(f"Authorization server: {as_url}")
    scope = a.scope if a.scope is not None else " ".join(prm.get("scopes_supported") or asm.get("scopes_supported") or [])
    resource = prm.get("resource")
    redirect_uri = f"http://localhost:{a.port}/callback"

    # Client: dynamic registration or pre-registered
    client_secret = None
    auth_method = "none"
    if a.client_id:
        client_id = a.client_id
        client_secret = getpass.getpass("Client secret (Enter if none): ") or None
        auth_method = "client_secret_post" if client_secret else "none"
    else:
        reg = asm.get("registration_endpoint")
        if not reg:
            sys.exit("The server has no dynamic client registration. Rerun with --client-id from a registered OAuth app.")
        status, client, _ = http_json(reg, {
            "client_name": "Scope Presales Agent (vault sign-in)",
            "redirect_uris": [redirect_uri],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
            **({"scope": scope} if scope else {}),
        })
        if status not in (200, 201) or "client_id" not in client:
            sys.exit(f"Client registration failed (HTTP {status}): {client.get('error_description') or client.get('error') or client}")
        client_id = client["client_id"]
        client_secret = client.get("client_secret")
        auth_method = client.get("token_endpoint_auth_method") or ("client_secret_post" if client_secret else "none")
        if auth_method not in ("none", "client_secret_post", "client_secret_basic"):
            auth_method = "client_secret_post" if client_secret else "none"
    print(f"OAuth client: {client_id} ({auth_method})")

    # Authorization code with PKCE
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    params = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
              "code_challenge": challenge, "code_challenge_method": "S256", "state": state}
    if scope:
        params["scope"] = scope
    if resource:
        params["resource"] = resource
    sep = "&" if "?" in asm["authorization_endpoint"] else "?"
    auth_url = asm["authorization_endpoint"] + sep + urllib.parse.urlencode(params)

    server = http.server.HTTPServer(("127.0.0.1", a.port), CallbackHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("\nOpen this address in your browser and sign in in your Windows browser:\n")
    print(auth_url + "\n")
    # In WSL or as root, a Linux browser either fails or can block this terminal: open it yourself.
    in_wsl = "microsoft" in open("/proc/version").read().lower() if os.path.exists("/proc/version") else False
    if not in_wsl and os.geteuid() != 0:
        try:
            threading.Thread(target=webbrowser.open, args=(auth_url,), daemon=True).start()
        except Exception:
            pass
    print("Waiting for the browser sign-in (up to 10 minutes)...", flush=True)
    deadline = time.time() + 600
    while not CallbackHandler.result and time.time() < deadline:
        time.sleep(0.5)
    server.shutdown()
    res = CallbackHandler.result
    if not res:
        sys.exit("No sign-in received within 10 minutes.")
    if "error" in res:
        sys.exit(f"Sign-in refused: {res.get('error')} {res.get('error_description', '')}")
    if res.get("state") != state:
        sys.exit("State mismatch: sign-in response rejected.")
    print("Sign-in received. Exchanging the code for tokens...", flush=True)

    # Token exchange
    form = {"grant_type": "authorization_code", "code": res["code"], "redirect_uri": redirect_uri,
            "client_id": client_id, "code_verifier": verifier}
    if resource:
        form["resource"] = resource
    headers = {}
    if client_secret and auth_method == "client_secret_basic":
        basic = base64.b64encode(f"{urllib.parse.quote(client_id)}:{urllib.parse.quote(client_secret)}".encode()).decode()
        headers["Authorization"] = f"Basic {basic}"
    elif client_secret:
        form["client_secret"] = client_secret
    try:
        status, tok, _ = http_json(asm["token_endpoint"], form, headers, form=True)
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"Token exchange did not answer: {e}")
    if status != 200 or "access_token" not in tok:
        sys.exit(f"Token exchange failed (HTTP {status}): {tok.get('error_description') or tok.get('error')}")

    expires_in = int(tok.get("expires_in") or 3600)
    auth = {"type": "mcp_oauth", "mcp_server_url": a.server_url, "access_token": tok["access_token"],
            "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=expires_in)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if tok.get("refresh_token"):
        tea = {"type": auth_method}
        if auth_method != "none":
            tea["client_secret"] = client_secret
        refresh = {"token_endpoint": asm["token_endpoint"], "client_id": client_id,
                   "refresh_token": tok["refresh_token"], "token_endpoint_auth": tea}
        if tok.get("scope") or scope:
            refresh["scope"] = tok.get("scope") or scope
        auth["refresh"] = refresh
    else:
        print("WARNING: no refresh token was issued. The credential stops working when the access token expires "
              f"(in about {expires_in // 60} minutes).")
    cred = {"display_name": a.name, "auth": auth}

    if a.dry_run:
        print("\nDry run, nothing stored. Credential (secrets masked):")
        print(json.dumps(mask(cred), indent=2))
        return

    # Store: secrets go to ant on stdin only
    print("Tokens received. Storing the credential in the vault...", flush=True)
    try:
        p = subprocess.run(["ant", "beta:vaults:credentials", "create", "--vault-id", a.vault_id],
                           input=json.dumps(cred), text=True, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        sys.exit("ant did not finish within 2 minutes. Check the vault with: ant beta:vaults:credentials list")
    cred = None
    if p.returncode != 0:
        err = p.stderr.strip() or p.stdout.strip()
        if "409" in err:
            err += "\nA credential for this server address already exists in the vault: archive it first."
        sys.exit(f"Storing the credential failed:\n{err}")
    print("\nStored in the vault. ant output:")
    print(p.stdout.strip())


if __name__ == "__main__":
    main()
