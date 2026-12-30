"""Sales Case Brief validation against the JSON Schema shipped with the API."""
import json
import pathlib
import jsonschema

_HERE = pathlib.Path(__file__).resolve().parent
_CANDIDATES = [_HERE.parent / "schemas" / "sales_case_brief.schema.json",          # api/schemas (deployed copy)
               _HERE.parent.parent / "schemas" / "sales_case_brief.schema.json"]   # repo root (local runs)
_validator = None


def validator():
    global _validator
    if _validator is None:
        path = next((p for p in _CANDIDATES if p.exists()), None)
        if not path:
            raise RuntimeError("sales_case_brief.schema.json not found; run scripts/sync_api_schema.sh")
        _validator = jsonschema.Draft202012Validator(json.loads(path.read_text()))
    return _validator


def errors(brief: dict) -> list:
    return [f"{'/'.join(str(p) for p in e.path) or '(root)'}: {e.message}"
            for e in sorted(validator().iter_errors(brief), key=lambda e: list(e.path))]
