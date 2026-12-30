#!/usr/bin/env bash
# Push reviewed changes in learnings/seed/ to the presales-learnings memory store.
# Each file is created at its path; if the path already exists (409 conflict), the existing
# memory is updated with the file's content. Nothing is deleted.
# Run from the repo root:  scripts/update_learnings.sh [seed_dir]
set -uo pipefail
SEED="${1:-learnings/seed}"
LOCK="claude-lock.json"
command -v jq >/dev/null || { echo "jq is required: apt install -y jq"; exit 1; }
STORE_ID=$(jq -r '.resources | to_entries[] | select(.key | test("presales-learnings")) | .value.id' "$LOCK" | head -1)
[ -n "$STORE_ID" ] && [ "$STORE_ID" != "null" ] || { echo "presales-learnings not found in $LOCK"; exit 1; }
echo "Memory store: $STORE_ID"

updated=0; created=0; failed=0
while IFS= read -r -d '' f <&3; do
  rel="/${f#"$SEED"/}"
  out=$(ant beta:memory-stores:memories create --memory-store-id "$STORE_ID" --path "$rel" \
          --content "$(cat "$f")" </dev/null 2>&1)
  if [ $? -eq 0 ]; then
    echo "CREATED $rel"; created=$((created+1)); continue
  fi
  mid=$(printf '%s' "$out" | grep -o '"conflicting_memory_id": *"[^"]*"' | head -1 | sed 's/.*"\(mem_[^"]*\)"/\1/')
  if [ -z "$mid" ]; then
    echo "FAIL    $rel"; printf '%s\n' "$out" | tail -3; failed=$((failed+1)); continue
  fi
  if ant beta:memory-stores:memories update --memory-store-id "$STORE_ID" --memory-id "$mid" \
       --content "$(cat "$f")" </dev/null >/dev/null 2>&1; then
    echo "UPDATED $rel"; updated=$((updated+1))
  else
    echo "FAIL    $rel (update of $mid)"; failed=$((failed+1))
  fi
done 3< <(find "$SEED" -type f -name '*.md' ! -name 'README.md' -print0 | sort -z)
echo "Updated: $updated  Created: $created  Failed: $failed"
