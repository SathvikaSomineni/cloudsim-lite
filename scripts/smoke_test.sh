#!/usr/bin/env bash
# Usage: scripts/smoke_test.sh [base_url]
# Submits a job, waits for it to finish and prints the summary.
set -euo pipefail
BASE_URL="${1:-http://localhost:5000}"

echo "Health check..."
curl -fsS "$BASE_URL/health"; echo

echo "Submitting simulation job..."
JOB_ID=$(curl -fsS -X POST "$BASE_URL/api/jobs" \
  -H 'Content-Type: application/json' \
  -d '{"duration_minutes": 30, "peak_load": 500}' \
  | python3 -c 'import sys, json; print(json.load(sys.stdin)["id"])')
echo "Job id: $JOB_ID"

for _ in $(seq 1 20); do
  STATUS=$(curl -fsS "$BASE_URL/api/jobs/$JOB_ID" | python3 -c 'import sys, json; print(json.load(sys.stdin)["status"])')
  echo "Status: $STATUS"
  if [ "$STATUS" = "COMPLETED" ]; then
    curl -fsS "$BASE_URL/api/jobs/$JOB_ID" | python3 -c 'import sys, json; print(json.dumps(json.load(sys.stdin)["result"]["summary"], indent=2))'
    exit 0
  fi
  if [ "$STATUS" = "FAILED" ]; then echo "Job failed" >&2; exit 1; fi
  sleep 1
done
echo "Timed out waiting for job" >&2
exit 1
