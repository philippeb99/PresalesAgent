"""The first message of every case session."""
import json


def opening_message(brief: dict, file_names: list, channel: str) -> str:
    files = "\n".join(f"- /mnt/session/uploads/{n}" for n in file_names) or "- (none)"
    return f"""New presales case {brief.get('case_id')}, submitted through {channel}. Start with the presales-orchestrator skill.

- Produce only the outputs the brief requests; video only if it is listed.
- Stop at every approval gate and every question, and wait for the answer. Answers and approvals arrive as messages that name the approver.
- The case memory store is mounted read-write for this case; the presales-learnings store is read-only.
- Write every output under /mnt/session/outputs/ using the case folder layout in your skills.

Input files:
{files}

Sales Case Brief (JSON):
```json
{json.dumps(brief, indent=2, ensure_ascii=False)}
```"""
