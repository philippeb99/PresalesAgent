"""Wiring only: registers each function's blueprint. The functions live one per file."""
import azure.functions as func

import anthropic_webhook
import create_case
import download_artifact
import get_case
import list_artifacts
import post_answers
import post_approval

app = func.FunctionApp()
for module in (create_case, post_answers, post_approval, get_case, list_artifacts, download_artifact,
               anthropic_webhook):
    app.register_functions(module.bp)
