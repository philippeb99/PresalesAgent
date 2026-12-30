"""Webhook refusals with the real SDK verification (no fakes)."""
import azure.functions as func
import anthropic_webhook


def post(headers=None):
    req = func.HttpRequest(method="POST", url="/internal/anthropic-webhook", headers=headers or {}, body=b"{}")
    return anthropic_webhook.anthropic_webhook.build().get_user_function()(req)


def test_unsigned_and_forged_calls_are_refused():
    assert post().status_code == 400
    assert post({"webhook-id": "x", "webhook-timestamp": "1", "webhook-signature": "v1,AAAA"}).status_code == 400


def test_missing_signing_key_returns_503(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_WEBHOOK_SIGNING_KEY")
    assert post().status_code == 503
