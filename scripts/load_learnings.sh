#!/usr/bin/env bash
# Load the reviewed learnings files into the presales-learnings memory store.
# Run from the repo root, after: ant apply memory_stores/presales-learnings.yaml
# Usage: scripts/load_learnings.sh [seed_dir]      (default: learnings/seed)
# Memory path = file path below the seed folder, e.g. /rules/claims.md
set -euo pipefail
SEED="${1:-learnings/seed}"
LOCK="claude-lock.json"

command -v jq >/dev/null || { echo "jq is required: sudo apt install -y jq"; exit 1; }
[ -f "$LOCK" ] || { echo "No $LOCK in this folder. Run from the repo root after ant apply."; exit 1; }
[ -d "$SEED" ] || { echo "Seed folder not found: $SEED"; exit 1; }

STORE_ID=$(jq -r '.resources | to_entries[] | select(.key | test("presales-learnings")) | .value.id' "$LOCK" | head -1)
if [ -z "$STORE_ID" ] || [ "$STORE_ID" = "null" ]; then
  echo "presales-learnings is not in $LOCK. Apply memory_stores/presales-learnings.yaml first."; exit 1
fi
echo "Memory store: $STORE_ID"

ok=0; fail=0
# The file list is read on descriptor 3 and ant gets /dev/null as input:
# ant treats piped input as a request body, which would swallow the list.
while IFS= read -r -d '' f <&3; do
  rel="/${f#"$SEED"/}"
  if [ "$(wc -c < "$f")" -gt 100000 ]; then
    echo "SKIP  $rel (over 100 kB, split the file)"; fail=$((fail+1)); continue
  fi
  if ant beta:memory-stores:memories create \
       --memory-store-id "$STORE_ID" \
       --path "$rel" \
       --content "$(cat "$f")" </dev/null >/dev/null; then
    echo "OK    $rel"; ok=$((ok+1))
  else
    echo "FAIL  $rel (create does not overwrite: if it already exists, use memories update)"; fail=$((fail+1))
  fi
done 3< <(find "$SEED" -type f -name '*.md' ! -name 'README.md' -print0 | sort -z)

echo "Loaded: $ok   Failed or skipped: $fail"
ant beta:memory-stores:memories list --memory-store-id "$STORE_ID" --path-prefix "/" --format yaml </dev/null
