"""POST /internal/anthropic-webhook: verified Managed Agents events update the case record.

Anonymous at the Functions level; every call must carry a valid Standard Webhooks signature
(ANTHROPIC_WEBHOOK_SIGNING_KEY). Events are de-duplicated on their id. Always answer 2xx once verified.
"""
import logging
import os
import azure.functions as func
import standardwebhooks
from shared import case_table
from shared.anthropic_client import client

bp = func.Blueprint()
STATUS = {"session.status_idled": "idle", "session.status_run_started": "running",
          "session.budget_reached": "budget_reached", "session.status_terminated": "ended"}


@bp.route(route="internal/anthropic-webhook", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def anthropic_webhook(req: func.HttpRequest) -> func.HttpResponse:
    if not os.environ.get("ANTHROPIC_WEBHOOK_SIGNING_KEY"):
        return func.HttpResponse("webhook signing key not configured", status_code=503)
    try:
        event = client().beta.webhooks.unwrap(req.get_body().decode("utf-8"), headers=dict(req.headers))
    except standardwebhooks.WebhookVerificationError:
        return func.HttpResponse("invalid signature", status_code=400)

    if not case_table.first_time_webhook(event.id):
        return func.HttpResponse(status_code=200)

    etype = event.data.type
    if etype == "vault_credential.refresh_failed":
        logging.error("Vault credential refresh failed: %s", event.data.id)
        return func.HttpResponse(status_code=200)

    case_id = case_table.case_for_session(event.data.id)
    if case_id and etype in STATUS:
        case_table.update_case(case_id, status=STATUS[etype], last_webhook=f"{etype} {event.created_at}")
    return func.HttpResponse(status_code=200)
