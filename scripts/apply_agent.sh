#!/usr/bin/env bash
# Apply agent/agent.md with the Playbook2 MCP address put in for the apply only.
# The address (it contains a Zoho key) lives in agent/.local/playbook2_url, which git ignores.
# Usage (repo root): scripts/apply_agent.sh [extra ant apply flags]
set -euo pipefail
AGENT="agent/agent.md"
URL_FILE="agent/.local/playbook2_url"
PLACEHOLDER="__PLAYBOOK2_MCP_URL__"

[ -f "$URL_FILE" ] || { echo "Missing $URL_FILE. Create it with: mkdir -p agent/.local && read -rs U && printf '%s' \"\$U\" > $URL_FILE && unset U"; exit 1; }
URL=$(tr -d '[:space:]' < "$URL_FILE")
case "$URL" in
  https://*.zohomcp.eu/mcp/*/message|https://*.zohomcp.com/mcp/*/message) ;;
  *) echo "$URL_FILE does not look like a Zoho MCP address (https://<server>.zohomcp.eu/mcp/<key>/message)."; exit 1 ;;
esac
grep -q "$PLACEHOLDER" "$AGENT" || { echo "$AGENT has no $PLACEHOLDER placeholder; nothing to do safely."; exit 1; }

BACKUP=$(mktemp)
cp -p "$AGENT" "$BACKUP"
restore() { cp -p "$BACKUP" "$AGENT"; rm -f "$BACKUP"; }
trap restore EXIT INT TERM

python3 - "$AGENT" "$PLACEHOLDER" "$URL" <<'PY'
import sys
p, ph, url = sys.argv[1:4]
t = open(p).read()
open(p, "w").write(t.replace(ph, url))
PY

ant apply "$AGENT" "$@"
echo "Applied. $AGENT restored to its placeholder."
