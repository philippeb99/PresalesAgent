"""Settings from the Function App configuration (secrets are Key Vault references there)."""
import os

BETA = "managed-agents-2026-04-01"


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing app setting {name}")
    return value


def csv_set(name: str) -> set:
    return {v.strip().lower() for v in os.environ.get(name, "").split(",") if v.strip()}


AGENT_ID = lambda: required("PRESALES_AGENT_ID")
ENVIRONMENT_ID = lambda: required("PRESALES_ENVIRONMENT_ID")
VAULT_ID = lambda: required("PRESALES_VAULT_ID")
LEARNINGS_STORE_ID = lambda: required("PRESALES_LEARNINGS_STORE_ID")
CASE_TABLE = lambda: os.environ.get("PRESALES_CASE_TABLE", "presalescases")
ALLOWED_USERS = lambda: csv_set("PRESALES_ALLOWED_USERS")
APPROVERS = lambda: csv_set("PRESALES_APPROVERS")
# Claude connector
BASE_URL = lambda: required("PRESALES_BASE_URL").rstrip("/")
TENANT_ID = lambda: required("PRESALES_TENANT_ID")
API_CLIENT_ID = lambda: required("PRESALES_API_CLIENT_ID")
CONNECTOR_CLIENT_ID = lambda: required("PRESALES_CONNECTOR_CLIENT_ID")
LINK_KEY = lambda: required("PRESALES_LINK_KEY")
API_SCOPE = lambda: f"api://{API_CLIENT_ID()}/user_impersonation"
CLAUDE_CALLBACK = "https://claude.ai/api/mcp/auth_callback"
SESSION_BUDGET_CENTS = lambda: os.environ.get("PRESALES_SESSION_BUDGET_USD_CENTS", "").strip()  # e.g. "5000" = USD 50.00
