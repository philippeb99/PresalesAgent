"""The tools Claude sees. Descriptions tell Claude when to use each and what needs the user's own words."""

def _tool(name, title, description, props=None, required=(), read_only=False, destructive=False):
    return {"name": name, "title": title, "description": description,
            "inputSchema": {"type": "object", "properties": props or {}, "required": list(required), "additionalProperties": False},
            "annotations": {"title": title, "readOnlyHint": read_only, "destructiveHint": destructive, "openWorldHint": False}}


GATES = ("G1 Brief: the confirmed brief and plan. G2 Requirements: only when an answer is Partial, Roadmap or No. "
         "G3 Solution design: the drafted design. G4 Pricing: the draft quote computed in Zoho. "
         "G5 Video spend: the script, before rendering (only when video was requested). "
         "G6a Validation: the working-language pack, when a second language follows. "
         "G6b Final release: the final-language outputs after quality checks.")

CASE = {"case_id": {"type": "string", "description": "Case ID, for example PSA-20261230-001"}}

TOOLS = [
    _tool("get_brief_format", "Get the brief format",
          "The JSON Schema of the Sales Case Brief. Call this before submit_case and fill the brief only from what the "
          "user said or attached. Ask the user about missing required facts; never invent them.", read_only=True),
    _tool("submit_case", "Submit a presales case",
          "Start the Scope presales agent on a new case. This starts paid work: show the user a short summary of the brief "
          "and submit only after they confirm. Include video in the outputs only if the user asked for it. "
          "The agent works for minutes to hours; use get_case to follow it.",
          {"brief": {"type": "object", "description": "Sales Case Brief matching get_brief_format. Leave case_id null."},
           "max_spend_usd": {"type": "number", "description": "Spend cap for this case in US dollars, when the user "
                             "gives one. It can only lower the standard cap. Check spend_cap_usd in the result."},
           "files": {"type": "array", "description": "Source material, such as the customer's request.",
                     "items": {"type": "object", "properties": {
                         "name": {"type": "string", "description": "File name with extension"},
                         "text": {"type": "string", "description": "Content of a text file"},
                         "content_base64": {"type": "string", "description": "Content of any other small file"}},
                         "required": ["name"], "additionalProperties": False}}}, ("brief",)),
    _tool("list_cases", "List recent cases", "The 20 most recent presales cases with their status.", read_only=True),
    _tool("get_case", "Check a case",
          "Where a case stands, the agent's latest message, its open questions, gate decisions and pending tool approvals. "
          "Show the user the agent's questions; do not answer them yourself.", CASE, ("case_id",), read_only=True),
    _tool("answer_case", "Answer the agent",
          "Send the user's own answer or instruction to the presales agent. Do not add facts the user did not give, and do "
          "not use this to approve a gate.",
          {**CASE, "text": {"type": "string"}}, ("case_id", "text")),
    _tool("decide_gate", "Approve or reject a gate",
          "Record the user's decision on an approval gate. Call only after the user has seen what is being approved and has "
          "explicitly given the decision in this chat. Never decide for them. Gates: " + GATES,
          {**CASE, "gate": {"type": "string", "enum": ["G1", "G2", "G3", "G4", "G5", "G6a", "G6b"]},
           "decision": {"type": "string", "enum": ["approve", "approve_with_changes", "reject"]},
           "comment": {"type": "string", "description": "The user's changes or reason"}},
          ("case_id", "gate", "decision"), destructive=True),
    _tool("decide_tool_use", "Allow or deny an agent action",
          "Answer one pending tool approval from get_case, such as creating a Zoho CRM record. Show the user the exact action "
          "and its input first, and call only on their explicit decision.",
          {**CASE, "tool_use_id": {"type": "string"}, "result": {"type": "string", "enum": ["allow", "deny"]}},
          ("case_id", "tool_use_id", "result"), destructive=True),
    _tool("list_outputs", "List the output files",
          "The files the agent has produced for a case, each with a download link that works for 15 minutes. Anyone with a "
          "link can use it until then, so give it only to the user.", CASE, ("case_id",), read_only=True),
    _tool("read_output", "Read a text output",
          "The content of one text output (md, txt, json, csv). For Office or PDF files use the link from list_outputs.",
          {**CASE, "file_id": {"type": "string"}}, ("case_id", "file_id"), read_only=True),
]
