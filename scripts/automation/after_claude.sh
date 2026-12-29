#!/usr/bin/env bash
# Runs after every Claude session in the daily pipeline.
#   usage: after_claude.sh SLICE_ID SLICE_TITLE
# 1. reverts anything Claude changed under protected paths
# 2. commits leftover uncommitted work
# 3. writes has_changes=true|false to $GITHUB_OUTPUT
# 4. if there are changes: ensures a daily-log entry and ticks the roadmap box
set -euo pipefail
ID="$1"; TITLE="$2"
PROTECTED=(.github scripts/automation AGENT.md CLAUDE.md ROADMAP.md)
out() { echo "$1" >> "${GITHUB_OUTPUT:-/dev/null}"; }

git fetch -q origin main

# Commit anything left uncommitted first, so the revert below sees one consistent tree.
git add -A
git diff --cached --quiet || git commit -q -m "chore(${ID,,}): include uncommitted work from session"

reverted=()
while IFS= read -r f; do
  [ -z "$f" ] && continue
  if git cat-file -e "origin/main:$f" 2>/dev/null; then
    git checkout -q origin/main -- "$f"
  else
    git rm -q -r --cached --ignore-unmatch -- "$f"; rm -rf -- "$f"
  fi
  reverted+=("$f")
done < <(git diff --name-only origin/main HEAD -- "${PROTECTED[@]}")

if [ ${#reverted[@]} -gt 0 ]; then
  git add -A
  git commit -q -m "chore(${ID,,}): revert changes to protected paths" -m "$(printf '%s\n' "${reverted[@]}")"
  echo "::warning::Reverted protected paths: ${reverted[*]}"
fi

if git diff --quiet origin/main HEAD; then
  out "has_changes=false"
  echo "No changes relative to main."
  exit 0
fi
out "has_changes=true"

if ! python3 scripts/automation/roadmap.py has-log "$ID"; then
  git log --format=%s origin/main..HEAD | grep -v '^chore(' | head -5 \
    | python3 scripts/automation/roadmap.py log "$ID" "$TITLE"
fi
python3 scripts/automation/roadmap.py set "$ID" "done"
git add -A
git diff --cached --quiet || git commit -q -m "chore(roadmap): mark $ID done"
