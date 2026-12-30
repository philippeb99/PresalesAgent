"""Small JSON response helpers."""
import json
import azure.functions as func


def ok(body, status=200) -> func.HttpResponse:
    return func.HttpResponse(json.dumps(body, ensure_ascii=False, default=str), status_code=status,
                             mimetype="application/json")


def error(status: int, message: str, **extra) -> func.HttpResponse:
    return ok({"error": message, **extra}, status)


def body_json(req: func.HttpRequest):
    try:
        return req.get_json()
    except ValueError:
        return None
