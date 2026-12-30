import json
import pathlib
from shared import brief

EXAMPLE = pathlib.Path(__file__).resolve().parents[2] / "schemas" / "examples" / "brief_partner_issued_es.json"


def test_example_brief_is_valid():
    assert brief.errors(json.loads(EXAMPLE.read_text())) == []


def test_missing_fields_are_reported():
    problems = brief.errors({"target": {"company": "X"}})
    assert any("requester" in p for p in problems) and any("country" in p for p in problems)
