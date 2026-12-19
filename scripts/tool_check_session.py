#!/usr/bin/env python3
"""Phase 0 check: start one session of the Presales Agent and ask it to list its tools, skills and memory.

Purpose: get the exact MCP tool names from Zoho CRM, Playbook2 (Zoho Creator) and Synthesia,
so the per-tool permission rules in agent/agent.md can be written against real names.
The agent is told not to call any tool; every MCP tool is set to always_ask, so nothing runs unapproved.

Run in WSL from the repo root, after `ant apply agent/agent.md`:
  python3 -m venv .venv && .venv/bin/pip install anthropic
  .venv/bin/python scripts/tool_check_session.py --vault-id vlt_011Ci7LCWdntwkqnfRqVPBVA

The API key is read from ANTHROPIC_API_KEY or asked for (hidden input); it is never printed or saved.
Output: the agent's answer on screen and in tool_check_output_<session id>.txt (no secrets in it).
"""
import argparse
import getpass
import json
import os
import sys
import time

PROMPT = (
    "Phase 0 tool check. Do not call any tool. "
    "List every tool available to you, grouped by MCP server name "
    "and then the built-in tools. Give each tool's exact name, one per line, with a one-line purpose. "
    "Then list the skills available to you by name, and any memory stores mounted in this session "
    "with their access mode. Read the learnings store's file list only (no other tool). "
    "End with the total count per server."
)


def lock_ids(path="claude-lock.json"):
    with open(path) as f:
        res = json.load(f)["resources"]
    agent = next((v["id"] for k, v in res.items() if v.get("kind") == "agent"), None)
    env = next((v["id"] for k, v in res.items() if v.get("kind") == "environment"), None)
    store = next((v["id"] for k, v in res.items() if v.get("kind") == "memory_store" and "presales-learnings" in k), None)
    if not agent or not env:
        sys.exit("claude-lock.json has no agent or environment. Run: ant apply agent/agent.md")
    return agent, env, store


def text_of(event):
    out = []
    for block in getattr(event, "content", None) or []:
        t = getattr(block, "text", None)
        if t:
            out.append(t)
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault-id", required=True)
    ap.add_argument("--timeout", type=int, default=300, help="seconds to wait for the answer")
    a = ap.parse_args()

    try:
        import anthropic
    except ImportError:
        sys.exit("Install the SDK first: python3 -m venv .venv && .venv/bin/pip install anthropic")

    key = os.environ.get("ANTHROPIC_API_KEY") or getpass.getpass("Anthropic API key (presales-agent workspace, hidden): ")
    client = anthropic.Anthropic(api_key=key)
    key = None

    agent_id, env_id, store_id = lock_ids()
    resources = []
    if store_id:
        resources.append({
            "type": "memory_store",
            "memory_store_id": store_id,
            "access": "read_only",
            "instructions": "Curated Scope presales learnings: rules, products, segments, method. Read-only.",
        })
    session = client.beta.sessions.create(
        agent=agent_id,
        environment_id=env_id,
        vault_ids=[a.vault_id],
        resources=resources,
        title="Phase 0 tool check",
    )
    print(f"Session: {session.id}")

    out = os.path.abspath(f"tool_check_output_{session.id}.txt")
    f = open(out, "w")
    f.write(f"Session: {session.id}\nAgent: {agent_id}\n\n")
    f.flush()
    deadline = time.time() + a.timeout
    try:
        with client.beta.sessions.events.stream(session.id) as stream:
            client.beta.sessions.events.send(
                session.id,
                events=[{"type": "user.message", "content": [{"type": "text", "text": PROMPT}]}],
            )
            for event in stream:
                etype = getattr(event, "type", "") or ""
                if etype == "agent.message":
                    t = text_of(event)
                    print(t, end="", flush=True)
                    f.write(t)
                    f.flush()
                elif "confirmation" in etype:
                    print(f"\n[event {etype}: a tool needs approval; this script approves nothing]")
                elif "tool_use" in etype:
                    print(f"\n[event {etype}: the agent called a tool]")
                elif "requires_action" in etype:
                    print(f"\n[event {etype}: the session is waiting for an approval; stopping]")
                    break
                elif "idle" in etype or "terminated" in etype or "end_turn" in str(getattr(event, "stop_reason", "")):
                    break
                if time.time() > deadline:
                    print("\n[timed out]")
                    break
    except KeyboardInterrupt:
        print("\n[stopped with Ctrl+C; the answer so far is saved]")
    finally:
        f.close()
    print(f"\n\nSaved: {out}")


if __name__ == "__main__":
    main()
