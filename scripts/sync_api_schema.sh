#!/usr/bin/env bash
# Copy the Sales Case Brief schema into api/schemas/ before deploying the Function App
# (Azure deploys the api/ folder only). Run from the repo root.
set -euo pipefail
mkdir -p api/schemas
cp schemas/sales_case_brief.schema.json api/schemas/
echo "Copied schemas/sales_case_brief.schema.json to api/schemas/"
