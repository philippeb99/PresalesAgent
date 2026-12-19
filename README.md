# scope-presales-agent

Skills, agent configuration, schemas and evaluations for the Scope Presales Agent.
Approved design: "Scope Presales Agent: Architecture and Design v0.1" (Claude Doc, 17 Dec 2026).

Status: Phase 0 scaffold (drafts). Nothing here has been deployed.

## Layout

| Path | What it holds |
| --- | --- |
| `.claude/skills/<skill>/SKILL.md` | The ten pipeline skills (stages 0 to 9). Discovered automatically by Managed Agents when this repo is mounted, and usable in Claude as a plugin |
| `agent/agent.md` | Managed Agents agent definition (model, system prompt, MCP servers, tool permissions), applied with `ant apply` |
| `agent/environment.yaml` | Cloud environment (networking allowlist, packages) |
| `schemas/sales_case_brief.schema.json` | JSON Schema for the Sales Case Brief (API input) |
| `schemas/examples/` | Example briefs |
| `schemas/case_state.schema.json` | Case state file the orchestrator keeps in each case folder |
| `learnings/seed/` | Seed files for the `presales-learnings` memory store |
| `memory_stores/presales-learnings.yaml` | Memory store definition, applied with `ant apply` |
| `scripts/load_learnings.sh` | Loads reviewed `learnings/seed/` files into the memory store |
| `scripts/update_learnings.sh` | Pushes later edits of `learnings/seed/` to the store (update by path; creates new files; deletes nothing) |
| `scripts/apply_agent.sh` | Applies `agent/agent.md` with the Playbook2 address (it holds a Zoho key) taken from the git-ignored `agent/.local/playbook2_url` |
| `scripts/hooks/pre-commit` | Blocks commits containing a keyed Zoho MCP address. Enable once per clone: `git config core.hooksPath scripts/hooks` |
| `scripts/run_case.py` | Runs a test case interactively (you answer questions and approve gates in the terminal); downloads outputs to `cases/<case>/runs/` (git-ignored) |
| `scripts/mcp_vault_signin.py` | One-time OAuth sign-in per MCP server; stores the tokens straight in the vault (never printed or saved) |
| `claude-lock.json` | Written by `ant apply` (resource IDs per file). Commit it; never edit by hand |
| `evals/` | Golden cases and the scoring rubric |
| `api/` | Azure Functions (Phase 1; one function per file) |
| `adapters/` | SharePoint flow, Zoho CRM button (Deluge), Claude MCP wrapper (Phase 1 and 2) |

## Pipeline stages

| # | Skill | Gate after |
| --- | --- | --- |
| 0 | presales-orchestrator | G1 Brief |
| 1 | case-context | none |
| 2 | prospect-research | none |
| 3 | requirements-extraction | G2 Requirements |
| 4 | solution-design | G3 Solution design |
| 5 | deck-builder | requester review |
| 6 | proposal-builder | G4 Pricing |
| 7 | video-producer (opt-in only) | G5 Video spend |
| 8 | brand-and-claims-qa | G6a Validation (two-pass cases), G6b Final release |
| 9 | case-close-and-learn | curator review of learnings |

## Case folder (SharePoint "Presales Cases" library, mirrored in the session sandbox)

```
<YYYY>/<Client>_<case_id>/
  brief.json            Sales Case Brief as confirmed at G1
  state.json            stage status, gates, languages, skill versions (schemas/case_state.schema.json)
  01_context/           CRM, meetings, email extracts
  02_research/          research pack, battlecards, scoring
  03_requirements/      requirements matrix (xlsx)
  04_design/            solution design (docx), BOM (json + xlsx)
  05_deck/              decks per language (pptx)
  06_proposal/          narrative proposal (docx), quote reference (json), quote PDF
  07_video/             brief, script, Synthesia link, downloaded mp4 (when requested)
  08_qa/                QA reports per output and pass
  09_close/             case summary, learnings candidates
```

File naming inside a case: `YYYYMMDD_<Client>_<Output>_v<X.Y>_<LANG>.<ext>`.

## Rules that apply to every skill

- Never invent facts, products, prices, customers or figures. Missing or ambiguous input stops the stage with a specific question.
- Claims come from Playbook2: only Supporting Materials with External_Use_Status "Approved" in client-facing outputs; "To verify" and "Internal only" are flagged, never stated as fact.
- Spelling: UK English for all external-facing outputs; US English for internal working files.
- Slogan "Let's go further, together." stays in English in every language. No competitor names in client-facing outputs. No customer names without Consent_Status "Granted". No em dashes. No superlatives.
- Contact in Scope-issued outputs: hello@scopetechnology.com and scopetechnology.com, no personal phone numbers.
- Nothing is sent, published or moved past Draft by the agent.

## Releasing a skill change

1. Branch, edit, run `evals/` against the staging agent.
2. Merge to main; `ant apply` uploads new skill and agent versions.
3. Production pins versions; each case records the versions it used in `state.json`.
