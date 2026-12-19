#!/usr/bin/env python3
"""Run one presales test case with the agent, interactively, from WSL.

You act as requester and approver in this terminal:
- When the agent stops (a question or an approval gate), type your answer. Enter on an empty line sends it;
  type /files to download what the agent has written so far (to cases/<case>/runs/<session>/outputs/),
  /done to finish. The agent's /mnt/session/... paths are in its cloud sandbox, not on this machine.
- When the agent wants a tool that asks first (Zoho CRM writes), you are asked y/N. Default is No.

Case folder layout (keep client material out of git: cases/ is ignored):
  cases/<case>/brief.json        Sales Case Brief (schemas/sales_case_brief.schema.json)
  cases/<case>/inputs/*          Original request, emails, RFP, transcripts (uploaded to the session)
Outputs:
  cases/<case>/runs/<session id>/transcript.md and every file the agent wrote to /mnt/session/outputs/

Usage (repo root):
  .venv/bin/python scripts/run_case.py --case cases/slb-ecuador --vault-id vlt_011Ci7LCWdntwkqnfRqVPBVA \
      --stop-after "stage 4 (solution design and BOM)"
  Resume an existing session:  ... --resume sesn_...

The API key is read from ANTHROPIC_API_KEY or asked for (hidden input); it is never printed or saved.
"""
import argparse
import getpass
import json
import os
import pathlib
import sys
import time

BETA = "managed-agents-2026-04-01"


def lock_ids(path="claude-lock.json"):
    res = json.load(open(path))["resources"]
    agent = next((v["id"] for k, v in res.items() if v.get("kind") == "agent"), None)
    env = next((v["id"] for k, v in res.items() if v.get("kind") == "environment"), None)
    store = next((v["id"] for k, v in res.items() if v.get("kind") == "memory_store" and "presales-learnings" in k), None)
    if not agent or not env:
        sys.exit("claude-lock.json has no agent or environment. Run scripts/apply_agent.sh first.")
    return agent, env, store


def text_of(event):
    return "".join(getattr(b, "text", "") or "" for b in (getattr(event, "content", None) or []))


def opening_message(brief, stop_after, input_names):
    files = "\n".join(f"- /mnt/session/uploads/{n}" for n in input_names) or "- (none)"
    return f"""New presales case (Phase 0 test run). Start with the presales-orchestrator skill.

Run scope for this test:
- Run the stages needed up to and including {stop_after}, then stop and summarise. Do not start later stages.
- Do not call any Zoho CRM write tool (create, update, notes) in this run. Read tools are fine.
- Working language: English. Do not produce final-language versions in this run.
- No case memory store is mounted in this test: keep the case state file and all notes under /mnt/session/outputs/case/.
- Write every output file under /mnt/session/outputs/ using the case folder layout in your skills.
- Stop at every approval gate and at every question, and wait for my answer.

Input files:
{files}

Sales Case Brief (JSON):
```json
{json.dumps(brief, indent=2, ensure_ascii=False)}
```"""


def download_outputs(client, session_id, run_dir, wait=0):
    """Copy every file the agent wrote to /mnt/session/outputs/ into run_dir (overwrites older copies)."""
    if wait:
        time.sleep(wait)
    got = 0
    try:
        for f in client.beta.files.list(scope_id=session_id, betas=[BETA]):
            name = (getattr(f, "filename", None) or f.id).lstrip("/")
            target = run_dir / "outputs" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            client.files.download(f.id).write_to_file(str(target))
            got += 1
    except Exception as e:
        print(f"Could not list or download outputs: {e}")
    print(f"\n[{got} file(s) downloaded to {run_dir / 'outputs'}]")
    return got


def ask_reply():
    print("\n--- Your reply (empty line sends; /files downloads the outputs so far; /done finishes) ---")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            return "/done"
        if line.strip() in ("/done", "/files") and not lines:
            return line.strip()
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True, help="case folder, e.g. cases/slb-ecuador")
    ap.add_argument("--vault-id", required=True)
    ap.add_argument("--stop-after", default="stage 4 (solution design and BOM)")
    ap.add_argument("--resume", help="existing session id to continue")
    a = ap.parse_args()

    try:
        import anthropic
    except ImportError:
        sys.exit("Install the SDK first: python3 -m venv .venv && .venv/bin/pip install anthropic")

    case = pathlib.Path(a.case)
    brief_path = case / "brief.json"
    if not a.resume and not brief_path.exists():
        sys.exit(f"Missing {brief_path}")

    key = os.environ.get("ANTHROPIC_API_KEY") or getpass.getpass("Anthropic API key (presales-agent workspace, hidden): ")
    client = anthropic.Anthropic(api_key=key)
    key = None
    agent_id, env_id, store_id = lock_ids()

    if a.resume:
        session_id = a.resume
        first = None
    else:
        brief = json.load(open(brief_path))
        resources = []
        names = []
        for p in sorted((case / "inputs").glob("*")) if (case / "inputs").exists() else []:
            if p.is_file():
                up = client.files.upload(file=p)
                resources.append({"type": "file", "file_id": up.id, "mount_path": f"/{p.name}"})
                names.append(p.name)
                print(f"Uploaded {p.name}")
        if store_id:
            resources.append({"type": "memory_store", "memory_store_id": store_id, "access": "read_only",
                              "instructions": "Curated Scope presales learnings: rules, products, segments, method. Read-only."})
        session = client.beta.sessions.create(agent=agent_id, environment_id=env_id, vault_ids=[a.vault_id],
                                              resources=resources, title=f"Test case: {case.name}")
        session_id = session.id
        first = opening_message(brief, a.stop_after, names)
    print(f"Session: {session_id}")

    run_dir = case / "runs" / session_id
    run_dir.mkdir(parents=True, exist_ok=True)
    log = open(run_dir / "transcript.md", "a")
    log.write(f"# Session {session_id}\nAgent {agent_id}\n\n")

    def say(text):
        client.beta.sessions.events.send(session_id, events=[{"type": "user.message", "content": [{"type": "text", "text": text}]}])
        log.write(f"\n## PB\n{text}\n")
        log.flush()

    seen = set()
    pending_text = first
    finished = False
    if a.resume:
        # A resumed session is usually idle and waiting for you, so no events arrive until you reply.
        print("Resumed. The agent is waiting for your reply (type /files to download its outputs first).")
        reply = ask_reply()
        while reply == "/files":
            download_outputs(client, session_id, run_dir)
            reply = ask_reply()
        if reply == "/done" or not reply:
            finished = True
        else:
            pending_text = reply
    try:
        while not finished:
            with client.beta.sessions.events.stream(session_id) as stream:
                if pending_text:
                    say(pending_text)
                    pending_text = None
                for event in stream:
                    eid = getattr(event, "id", None)
                    if eid and eid in seen:
                        continue
                    if eid:
                        seen.add(eid)
                    etype = getattr(event, "type", "") or ""
                    if etype == "agent.message":
                        t = text_of(event)
                        print(t, end="", flush=True)
                        log.write(t)
                        log.flush()
                    elif etype in ("agent.mcp_tool_use", "agent.tool_use", "agent.custom_tool_use"):
                        name = getattr(event, "name", "") or getattr(event, "tool_name", "")
                        server = getattr(event, "mcp_server_name", "") or ""
                        perm = str(getattr(event, "evaluated_permission", "") or "")
                        if perm == "ask":
                            print(f"\n[approval needed] {server} {name}")
                            print(json.dumps(getattr(event, "input", {}) or {}, indent=2, ensure_ascii=False, default=str)[:2000])
                            ok = input("Allow this call? [y/N] ").strip().lower() == "y"
                            client.beta.sessions.events.send(session_id, events=[
                                {"type": "user.tool_confirmation", "tool_use_id": eid, "result": "allow" if ok else "deny"}])
                            log.write(f"\n[{server} {name}: {'allowed' if ok else 'denied'} by PB]\n")
                        else:
                            log.write(f"\n[tool {server} {name}]\n")
                    elif etype == "session.status_idle":
                        stop = getattr(getattr(event, "stop_reason", None), "type", "")
                        if stop == "requires_action":
                            continue  # answered per call above
                        if stop == "budget_reached":
                            print("\n[session budget reached]")
                            finished = True
                            break
                        reply = ask_reply()
                        while reply == "/files":
                            download_outputs(client, session_id, run_dir)
                            reply = ask_reply()
                        if reply == "/done":
                            finished = True
                            break
                        if reply:
                            pending_text = reply
                            break  # reopen the stream, then send
                    elif etype in ("session.error", "session.status_terminated"):
                        print(f"\n[{etype}] {getattr(event, 'error', '')}")
                        finished = True
                        break
    except KeyboardInterrupt:
        print("\n[stopped with Ctrl+C; resume later with --resume " + session_id + "]")
    finally:
        log.close()

    # Download outputs (they can take a few seconds to appear after idle)
    download_outputs(client, session_id, run_dir, wait=5)
    print(f"Transcript: {run_dir / 'transcript.md'}")


if __name__ == "__main__":
    main()
