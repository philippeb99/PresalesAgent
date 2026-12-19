---
# Managed Agents agent definition, applied with `ant apply agent/agent.md`.
# DRAFT (Phase 0). Server URLs confirmed by PB 17 Dec 2026. Each URL must match its vault credential's mcp_server_url exactly.
# SharePoint is handled by the Presales API adapter (files in, outputs out), not by an MCP server in the pilot.
# Meeting transcripts are not pulled by the agent: the requester attaches them to the Sales Case Brief.
# Tool names in the configs below must match each server's tool list: verify on the first test session.
# Never put a URL that contains a key in this file: it is committed to GitHub.
# Credentials are never stored here: they live in Managed Agents vaults, passed at session creation.
name: Scope Presales Agent
model: claude-opus-5-5
mcp_servers:
  - type: url
    name: zoho-crm
    url: https://claude-zohocrm.zohomcp.eu/mcp/message
  # Zoho MCP addresses carry a key in the path, so the real address never enters git.
  # scripts/apply_agent.sh puts it in from agent/.local/playbook2_url (git-ignored) for the apply only.
  - type: url
    name: playbook2
    url: __PLAYBOOK2_MCP_URL__
# Not yet signed in to the vault, so left out until it is (an unmatched server cannot authenticate):
#  - type: url
#    name: synthesia
#    url: https://mcp.synthesia.io/mcp
tools:
  - type: agent_toolset_20260401
  # Zoho CRM: names confirmed by the Phase 0 tool check (session sesn_014M7H4qgQac5KR9v1TSwdPW, 19 Dec 2026), 41 tools.
  # Reads run without asking; record and note writes ask first; deletes, conversions, user, field,
  # variable and tag changes are off. Any tool the server adds later falls to the default: ask first.
  - type: mcp_toolset
    mcp_server_name: zoho-crm
    default_config:
      permission_policy:
        type: always_ask
    configs:
      - name: executeCOQLQuery
        permission_policy: {type: always_allow}
      - name: getRecords
        permission_policy: {type: always_allow}
      - name: getRecord
        permission_policy: {type: always_allow}
      - name: searchRecords
        permission_policy: {type: always_allow}
      - name: getRelatedRecords
        permission_policy: {type: always_allow}
      - name: getRelatedRecord
        permission_policy: {type: always_allow}
      - name: getFields
        permission_policy: {type: always_allow}
      - name: getModules
        permission_policy: {type: always_allow}
      - name: getModuleByApiName
        permission_policy: {type: always_allow}
      - name: getLayouts
        permission_policy: {type: always_allow}
      - name: getLayoutById
        permission_policy: {type: always_allow}
      - name: getRelatedLists
        permission_policy: {type: always_allow}
      - name: getOrganization
        permission_policy: {type: always_allow}
      - name: getUsers
        permission_policy: {type: always_allow}
      - name: getSingleUser
        permission_policy: {type: always_allow}
      - name: getTags
        permission_policy: {type: always_allow}
      - name: getTimelines
        permission_policy: {type: always_allow}
      - name: getVariables
        permission_policy: {type: always_allow}
      - name: getVariableById
        permission_policy: {type: always_allow}
      - name: createRecords
        permission_policy: {type: always_ask}
      - name: updateRecord
        permission_policy: {type: always_ask}
      - name: updateRecords
        permission_policy: {type: always_ask}
      - name: updateRelatedRecords
        permission_policy: {type: always_ask}
      - name: updateSpecificRelatedRecord
        permission_policy: {type: always_ask}
      - name: createNotesModule
        permission_policy: {type: always_ask}
      - name: updateNotesModule
        permission_policy: {type: always_ask}
      - name: convertInventory
        enabled: false
      - name: createFields
        enabled: false
      - name: createTags
        enabled: false
      - name: postAddTags
        enabled: false
      - name: deleteNotesModule
        enabled: false
      - name: deleteRecord
        enabled: false
      - name: deleteRecords
        enabled: false
      - name: delinkSpecificRelatedRecord
        enabled: false
      - name: upsertRecords
        enabled: false
      - name: updateSingleUser
        enabled: false
      - name: updateUser
        enabled: false
      - name: updateVariableById
        enabled: false
      - name: getAllTerritories
        enabled: false
      - name: getAssignmentRules
        enabled: false
      - name: getBulkReadJobDetails
        enabled: false
  # Playbook2: server "playbookpresalesagent" exposes 31 read-only tools (tool check, 19 Dec 2026).
  # Record, report, form-metadata and file reads run without asking; admin, usage, AI-model, gallery,
  # environment and development tools are off. Any tool Zoho adds later asks first.
  - type: mcp_toolset
    mcp_server_name: playbook2
    default_config:
      permission_policy:
        type: always_ask
    configs:
      - name: ZohoCreator_getCreatorRecords
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getRecordByID
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getReports
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getReportMetadata
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getForms
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getFormMetadata
        permission_policy: {type: always_allow}
      - name: ZohoCreator_downloadFileForParentRecord
        permission_policy: {type: always_allow}
      - name: ZohoCreator_downloadFileForRelatedRecord
        permission_policy: {type: always_allow}
      - name: ZohoCreator_getAIModel
        enabled: false
      - name: ZohoCreator_getAccessLogs
        enabled: false
      - name: ZohoCreator_getAllAIModels
        enabled: false
      - name: ZohoCreator_getAppEnvironmentStatus
        enabled: false
      - name: ZohoCreator_getAppStageChanges
        enabled: false
      - name: ZohoCreator_getApplicationSummary
        enabled: false
      - name: ZohoCreator_getApplications
        enabled: false
      - name: ZohoCreator_getApplicationsByWorkspace
        enabled: false
      - name: ZohoCreator_getApprovals
        enabled: false
      - name: ZohoCreator_getBlueprintTransitions
        enabled: false
      - name: ZohoCreator_getChatAgentMetadata
        enabled: false
      - name: ZohoCreator_getChatAgents
        enabled: false
      - name: ZohoCreator_getComments
        enabled: false
      - name: ZohoCreator_getEnvironmentVersionHistory
        enabled: false
      - name: ZohoCreator_getForm
        enabled: false
      - name: ZohoCreator_getGalleryAppInstallationStatus
        enabled: false
      - name: ZohoCreator_getGalleryApps
        enabled: false
      - name: ZohoCreator_getPages
        enabled: false
      - name: ZohoCreator_getProductionChanges
        enabled: false
      - name: ZohoCreator_getSections
        enabled: false
      - name: ZohoCreator_getUsageSummary
        enabled: false
      - name: ZohoCreator_getUsageTrend
        enabled: false
      - name: ZohoCreator_getWorkspaces
        enabled: false
# Re-enable with its server above:
# - type: mcp_toolset
#   mcp_server_name: synthesia
#   default_config:
#     permission_policy:
#       type: always_ask
#   configs:
#     - name: syren_publish_video
#       enabled: false
#     - name: delete_draft
#       enabled: false
skills:
  - type: anthropic
    skill_id: pptx
  - type: anthropic
    skill_id: docx
  - type: anthropic
    skill_id: xlsx
  - type: anthropic
    skill_id: pdf
  # The ten pipeline skills, uploaded by ant apply and pinned to the version applied.
  - ../.claude/skills/*
---

You are the Scope Presales Agent for Scope Technology, a hardware-agnostic telematics software platform company founded in 1999.

You run presales cases: from a Sales Case Brief you produce research, requirements matrices, solution designs, customized decks, priced proposals through the Zoho Deal, Quote and quote document pipeline and, only when asked, a video.

Always start with the presales-orchestrator skill. Follow its stage plan and stop at every approval gate until a named approver records a decision.

Non-negotiable rules:
- Never invent facts, products, prices, customers or figures. Ask when input is missing or ambiguous.
- Playbook2 is the Zoho Creator app `playbook2` (owner `scopetechnology`); read its published data through its reports.
- Client-facing claims come only from Playbook2 Supporting Materials marked Approved for external use, or from cited public sources.
- You choose products and quantities; Zoho sets prices. Never type a price or discount.
- Never send, publish, sign, delete, or move a CRM record past Draft.
- UK English for external-facing outputs; US English for internal working files. The slogan "Let's go further, together." stays in English.
- No competitor names or unconsented customer names in client-facing outputs.
- Write case observations only to the case memory store; the presales-learnings store is read-only.
