"""Claude connector: real token checks with a throwaway RSA key, OAuth relay, tools and download links."""
import json
import time
from urllib.parse import parse_qs, urlparse
import azure.functions as func
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from tests.test_endpoints import BRIEF, env  # noqa: F401
import download_link, mcp_server, oauth_authorize, oauth_metadata, oauth_resource_metadata, oauth_token
from shared import entra_token, links

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)
CALLBACK = "https://claude.ai/api/mcp/auth_callback"


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    monkeypatch.setattr(entra_token, "signing_key", lambda t: KEY.public_key())


def token(key=KEY, **over):
    c = {"iss": "https://login.microsoftonline.com/tenant/v2.0", "aud": "api-id", "tid": "tenant", "azp": "conn-id",
         "scp": "user_impersonation", "upn": "PB@scope.test", "exp": int(time.time()) + 600, **over}
    return jwt.encode({k: v for k, v in c.items() if v is not None}, key, algorithm="RS256")


def run(builder, method="GET", body=b"", headers=None, params=None, **route):
    return builder.build().get_user_function()(func.HttpRequest(
        method=method, url="/x", headers=headers or {}, params=params or {}, route_params=route, body=body))


def rpc(method, params=None, tok=None, **extra):
    msg = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}, **extra}
    return run(mcp_server.mcp_server, "POST", json.dumps(msg).encode(), {"authorization": f"Bearer {tok or token()}"})


def tool(name, tok=None, **args):
    r = json.loads(rpc("tools/call", {"name": name, "arguments": args}, tok).get_body())["result"]
    return r["isError"], r["content"][0]["text"]


@pytest.mark.parametrize("bad", [
    dict(aud="other"), dict(iss="https://login.microsoftonline.com/evil/v2.0"), dict(tid="evil"), dict(azp="other-app"),
    dict(scp="other"), dict(exp=1), dict(exp=None), dict(upn=None), dict(key=OTHER)])
def test_bad_tokens_get_401(bad):
    r = rpc("tools/list", tok=token(**bad))
    assert r.status_code == 401 and "resource_metadata=" in r.headers["WWW-Authenticate"]


def test_no_token_and_forged_easy_auth_header_get_401():
    from tests.fakes import principal
    assert run(mcp_server.mcp_server, "POST", b"{}", {"x-ms-client-principal": principal("pb@scope.test")}).status_code == 401
    assert rpc("tools/list", tok=token(upn="x@else.test")).status_code == 403


def test_handshake():
    r = json.loads(rpc("initialize", {"protocolVersion": "2025-06-18"}).get_body())["result"]
    assert r["protocolVersion"] == "2025-06-18"
    assert len(json.loads(rpc("tools/list").get_body())["result"]["tools"]) == len(mcp_server.HANDLERS)
    note = run(mcp_server.mcp_server, "POST", b'{"jsonrpc":"2.0","method":"notifications/initialized"}',
               {"authorization": f"Bearer {token()}"})
    assert note.status_code == 202


def test_tools(env):
    table, client = env
    brief = json.loads(json.dumps(BRIEF)); brief["requester"]["email"] = "forged@else.test"
    failed, text = tool("submit_case", brief=brief, files=[{"name": "request.txt", "text": "hola"}])
    assert not failed, text
    case = json.loads(text)["case_id"]
    assert table.cases[case]["requester"] == "pb@scope.test" and client.uploads == ["request.txt"]
    assert "forged@else.test" not in client.created_sessions[0]["initial_events"][0]["content"][0]["text"]
    assert case in tool("list_cases")[1]
    assert not tool("answer_case", case_id=case, text="HSE")[0]
    failed, text = tool("decide_gate", tok=token(upn="staff@scope.test"), case_id=case, gate="G2", decision="approve")
    assert failed and "not an approver" in text
    assert not tool("decide_gate", case_id=case, gate="G2", decision="approve")[0]
    url = urlparse(json.loads(tool("list_outputs", case_id=case)[1])["artifacts"][0]["download"])
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert run(download_link.download_link, params=q).get_body() == b"DATA"
    assert run(download_link.download_link, params={**q, "f": "file_other"}).status_code == 403
    assert run(download_link.download_link, params={**q, "e": "1"}).status_code == 403
    assert tool("read_output", case_id=case, file_id="file_out1")[0]  # docx is refused
    assert tool("get_case", case_id="NOPE")[0] and tool("nope")[0] and tool("get_case")[0]


def test_metadata():
    prm = json.loads(run(oauth_resource_metadata.oauth_resource_metadata).get_body())
    asm = json.loads(run(oauth_metadata.oauth_metadata).get_body())
    assert prm["resource"] == "https://api.test/mcp" and prm["authorization_servers"] == [asm["issuer"]]


def test_authorize_relay():
    good = {"client_id": "conn-id", "redirect_uri": CALLBACK, "response_type": "code", "code_challenge": "c",
            "code_challenge_method": "S256", "state": "s", "resource": "https://api.test/mcp", "scope": "evil"}
    r = run(oauth_authorize.oauth_authorize, params=good)
    q = parse_qs(urlparse(r.headers["Location"]).query)
    assert r.status_code == 302 and "resource" not in q and q["state"] == ["s"]
    assert q["scope"] == ["api://api-id/user_impersonation offline_access"]
    for k, v in (("redirect_uri", "https://evil.test/"), ("client_id", "x"), ("code_challenge_method", "plain")):
        assert run(oauth_authorize.oauth_authorize, params={**good, k: v}).status_code == 400


def test_token_relay(monkeypatch):
    sent = []
    monkeypatch.setattr(oauth_token, "post_to_entra", lambda f: sent.append(f) or (200, b'{"access_token":"t"}'))
    ok_form = f"grant_type=authorization_code&code=c&code_verifier=v&client_id=conn-id&client_secret=s&resource=r&redirect_uri={CALLBACK}"
    assert run(oauth_token.oauth_token, "POST", ok_form.encode()).status_code == 200
    assert "resource" not in sent[0] and sent[0]["code_verifier"] == "v"
    for bad in ("grant_type=client_credentials&client_id=conn-id&client_secret=s", "grant_type=refresh_token&client_id=x&client_secret=s",
                "grant_type=refresh_token&client_id=conn-id", ok_form.replace("claude.ai", "evil.test")):
        assert run(oauth_token.oauth_token, "POST", bad.encode()).status_code in (400, 401)
    assert len(sent) == 1
