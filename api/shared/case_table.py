"""Case records in Azure Table Storage.

Partition "case": RowKey = case_id, holds session_id, store_id, status and requester.
Partition "session": RowKey = session_id, points back to the case (for webhooks).
Partition "webhook": RowKey = webhook event id, for de-duplication.
"""
import os
from datetime import datetime, timezone
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.data.tables import TableServiceClient, UpdateMode
from . import settings

_table = None


def table():
    global _table
    if _table is None:
        service = TableServiceClient.from_connection_string(os.environ["AzureWebJobsStorage"])
        _table = service.create_table_if_not_exists(settings.CASE_TABLE())
    return _table


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def next_case_id(day: str = None) -> str:
    day = day or datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"PSA-{day}-"
    rows = table().query_entities(
        "PartitionKey eq 'case' and RowKey ge @lo and RowKey lt @hi",
        parameters={"lo": prefix, "hi": f"PSA-{day}."}, select=["RowKey"])
    used = [int(r["RowKey"][-3:]) for r in rows if r["RowKey"][-3:].isdigit()]
    return f"{prefix}{(max(used) + 1) if used else 1:03d}"


def create_case(case_id: str, **fields) -> dict:
    entity = {"PartitionKey": "case", "RowKey": case_id, "created": now(), "updated": now(), **fields}
    table().create_entity(entity)
    if fields.get("session_id"):
        table().upsert_entity({"PartitionKey": "session", "RowKey": fields["session_id"], "case_id": case_id})
    return entity


def get_case(case_id: str):
    try:
        return table().get_entity("case", case_id)
    except ResourceNotFoundError:
        return None


def recent_cases(limit: int = 20) -> list:
    rows = sorted(table().query_entities("PartitionKey eq 'case'"), key=lambda r: r.get("created", ""), reverse=True)
    return rows[:limit]


def update_case(case_id: str, **fields):
    table().update_entity({"PartitionKey": "case", "RowKey": case_id, "updated": now(), **fields},
                          mode=UpdateMode.MERGE)


def case_for_session(session_id: str):
    try:
        return table().get_entity("session", session_id)["case_id"]
    except ResourceNotFoundError:
        return None


def first_time_webhook(event_id: str) -> bool:
    try:
        table().create_entity({"PartitionKey": "webhook", "RowKey": event_id, "seen": now()})
        return True
    except ResourceExistsError:
        return False
