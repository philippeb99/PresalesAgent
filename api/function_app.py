"""Wiring only: registers each function's blueprint. The functions live one per file."""
import azure.functions as func

import anthropic_webhook
import create_case
import download_artifact
import download_link
import get_case
import list_artifacts
import list_cases
import mcp_server
import oauth_authorize
import oauth_metadata
import oauth_resource_metadata
import oauth_token
import post_answers
import post_approval

app = func.FunctionApp()
for module in (create_case, post_answers, post_approval, get_case, list_artifacts, download_artifact,
               anthropic_webhook, list_cases, mcp_server, oauth_resource_metadata, oauth_metadata,
               oauth_authorize, oauth_token, download_link):
    app.register_functions(module.bp)
