#!/usr/bin/env bash
# Dispatches CI on a branch, waits for the run on the branch's current HEAD, and reports.
#   usage: ci_wait.sh BRANCH LOGFILE
# Writes result=success|failure and run_url=... to $GITHUB_OUTPUT. On failure, LOGFILE gets
# the tail of the failed job logs (for the fix attempt). Requires GH_TOKEN.
set -euo pipefail
BRANCH="$1"; LOG="$2"
out() { echo "$1" >> "${GITHUB_OUTPUT:-/dev/null}"; }
SHA=$(git rev-parse "origin/$BRANCH")
gh workflow run ci.yml --ref "$BRANCH"

RUN_ID=""
for _ in $(seq 1 30); do
  sleep 10
  RUN_ID=$(gh run list --workflow ci.yml --branch "$BRANCH" --event workflow_dispatch \
    --limit 10 --json databaseId,headSha \
    --jq "[.[] | select(.headSha == \"$SHA\")][0].databaseId // empty")
  [ -n "$RUN_ID" ] && break
done
if [ -z "$RUN_ID" ]; then
  echo "CI run for $SHA never appeared" > "$LOG"
  out "result=failure"; out "run_url="; exit 0
fi

URL="${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${RUN_ID}"
out "run_url=$URL"
if gh run watch "$RUN_ID" --interval 30 --exit-status > /dev/null; then
  out "result=success"
else
  { echo "CI run: $URL"; gh run view "$RUN_ID" --log-failed 2>&1 | tail -c 30000; } > "$LOG"
  out "result=failure"
fi
