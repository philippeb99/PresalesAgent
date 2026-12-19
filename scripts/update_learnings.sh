#!/usr/bin/env bash
# Push reviewed changes in learnings/seed/ to the presales-learnings memory store.
# Existing memories (matched by path) are updated; new files are created. Nothing is deleted.
# Run from the repo root:  scripts/update_learnings.sh [seed_dir]
set -euo pipefail
SEED="${1:-learnings/seed}"
LOCK="claude-lock.json"
command -v jq >/dev/null || { echo "jq is required: apt install -y jq"; exit 1; }
STORE_ID=$(jq -r '.resources | to_entries[] | select(.key | test("presales-learnings")) | .value.id' "$LOCK" | head -1)
[ -n "$STORE_ID" ] && [ "$STORE_ID" != "null" ] || { echo "presales-learnings not found in $LOCK"; exit 1; }
echo "Memory store: $STORE_ID"

LIST=$(ant beta:memory-stores:memories list --memory-store-id "$STORE_ID" --path-prefix "/" --format json </dev/null)
updated=0; created=0; failed=0
while IFS= read -r -d '' f <&3; do
  rel="/${f#"$SEED"/}"
  mid=$(printf '%s' "$LIST" | jq -r --arg p "$rel" '(if type=="array" then . else (.data // []) end)[] | select(.path==$p) | .id' | head -1)
  if [ -n "$mid" ]; then
    if ant beta:memory-stores:memories update --memory-store-id "$STORE_ID" --memory-id "$mid" \
         --content "$(cat "$f")" </dev/null >/dev/null; then
      echo "UPDATED $rel"; updated=$((updated+1))
    else echo "FAIL    $rel (update)"; failed=$((failed+1)); fi
  else
    if ant beta:memory-stores:memories create --memory-store-id "$STORE_ID" --path "$rel" \
         --content "$(cat "$f")" </dev/null >/dev/null; then
      echo "CREATED $rel"; created=$((created+1))
    else echo "FAIL    $rel (create)"; failed=$((failed+1)); fi
  fi
done 3< <(find "$SEED" -type f -name '*.md' ! -name 'README.md' -print0 | sort -z)
echo "Updated: $updated  Created: $created  Failed: $failed"
