"""A per-case spend cap reaches the session and can only lower the standard cap."""
import json
import pytest
from tests.test_connector import keys, tool  # noqa: F401
from tests.test_endpoints import BRIEF, env  # noqa: F401
from shared import settings


@pytest.mark.parametrize("asked,cents", [(2, 200), ("2", 200), (2.5, 250), (500, 5000), (None, 5000)])
def test_cap(env, monkeypatch, asked, cents):
    monkeypatch.setattr(settings, "SESSION_BUDGET_CENTS", lambda: 5000)
    failed, text = tool("submit_case", brief=json.loads(json.dumps(BRIEF)), max_spend_usd=asked)
    assert not failed, text
    assert json.loads(text)["spend_cap_usd"] == cents / 100
    assert env[1].created_sessions[0]["budget"]["max_list_cost"] == {"amount": str(cents), "currency": "USD"}


@pytest.mark.parametrize("bad", ["two", "", "nan", "inf", 0, -1, True])
def test_bad_cap_starts_nothing(env, bad):
    assert tool("submit_case", brief=json.loads(json.dumps(BRIEF)), max_spend_usd=bad)[0]
    assert not env[1].created_sessions
