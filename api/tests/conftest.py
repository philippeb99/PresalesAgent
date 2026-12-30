"""Test setup: run from api/ so 'shared' and the function modules import as in Azure."""
import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("PRESALES_AGENT_ID", "agent_test")
os.environ.setdefault("PRESALES_ENVIRONMENT_ID", "env_test")
os.environ.setdefault("PRESALES_VAULT_ID", "vlt_test")
os.environ.setdefault("PRESALES_LEARNINGS_STORE_ID", "memstore_learn")
os.environ.setdefault("PRESALES_ALLOWED_USERS", "pb@scope.test,staff@scope.test")
os.environ.setdefault("PRESALES_APPROVERS", "pb@scope.test")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("ANTHROPIC_WEBHOOK_SIGNING_KEY", "whsec_dGVzdC1zaWduaW5nLWtleS0xMjM0NTY3ODkw")
for k, v in {"BASE_URL": "https://api.test", "TENANT_ID": "tenant", "API_CLIENT_ID": "api-id",
             "CONNECTOR_CLIENT_ID": "conn-id", "LINK_KEY": "k" * 40}.items():
    os.environ.setdefault("PRESALES_" + k, v)
