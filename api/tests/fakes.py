"""In-memory stand-ins for Table Storage and the Anthropic client."""
import base64
import json
from types import SimpleNamespace as NS


class FakeTable:
    def __init__(self):
        self.cases, self.sessions, self.hooks, self.seq = {}, {}, set(), 0

    def next_case_id(self, day=None):
        self.seq += 1
        return f"PSA-20261230-{self.seq:03d}"

    def create_case(self, case_id, **f):
        self.cases[case_id] = {"PartitionKey": "case", "RowKey": case_id, **f}
        if f.get("session_id"):
            self.sessions[f["session_id"]] = case_id

    def get_case(self, case_id):
        return self.cases.get(case_id)

    def recent_cases(self, limit=20):
        return list(self.cases.values())[:limit]

    def update_case(self, case_id, **f):
        self.cases[case_id].update(f)

    def case_for_session(self, sid):
        return self.sessions.get(sid)

    def first_time_webhook(self, eid):
        if eid in self.hooks:
            return False
        self.hooks.add(eid)
        return True


class FakeClient:
    def __init__(self):
        self.sent, self.created_sessions, self.uploads = [], [], []
        outer = self
        self.files = NS(upload=lambda file: (outer.uploads.append(file[0]) or NS(id=f"file_{len(outer.uploads)}")),
                        download=lambda fid: NS(read=lambda: b"DATA"))
        self.beta = NS(
            memory_stores=NS(create=lambda **k: NS(id="memstore_case")),
            sessions=NS(create=lambda **k: (outer.created_sessions.append(k) or NS(id="sesn_1")),
                        events=NS(send=lambda sid, events: outer.sent.append((sid, events)),
                                  list=lambda sid, **k: iter(outer.events))),
            files=NS(list=lambda **k: iter([NS(id="file_out1", filename="case/04_solution/design.docx",
                                               size_bytes=10, created_at="t")])),
            webhooks=NS(unwrap=lambda body, headers: outer.unwrap(body)))
        self.events = []

    def unwrap(self, body):
        d = json.loads(body)
        return NS(id=d["id"], created_at=d["created_at"], data=NS(type=d["data"]["type"], id=d["data"]["id"]))


def principal(email):
    return base64.b64encode(json.dumps({"claims": [{"typ": "preferred_username", "val": email}]}).encode()).decode()
