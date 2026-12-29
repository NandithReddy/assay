#!/usr/bin/env bash
# One-time setup: create the public GitHub repo, push the scaffold, and configure the
# settings the unattended pipeline relies on. Safe to re-run (each step is idempotent).
#   usage: scripts/bootstrap-github.sh [owner/name]
set -euo pipefail
REPO="${1:-NandithReddy/assay}"
OWNER_LOGIN=$(gh api user --jq .login)
OWNER_ID=$(gh api user --jq .id)
OWNER_NAME=$(gh api user --jq '.name // .login')

step() { printf '\n==> %s\n' "$*"; }

step "Create $REPO (public) and push main"
if ! gh repo view "$REPO" > /dev/null 2>&1; then
  gh repo create "$REPO" --public --source . --remote origin \
    --description "Multi-tenant LLM evaluation and observability platform (built with AI assistance)"
fi
git remote get-url origin > /dev/null 2>&1 || git remote add origin "https://github.com/$REPO.git"
git push -u origin main

step "Repository settings: squash-only merges, delete merged branches"
gh api -X PATCH "repos/$REPO" --silent \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -F delete_branch_on_merge=true -F allow_auto_merge=true \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY \
  -F has_wiki=false -F has_projects=false

step "Actions: read-only default token; allow workflows to create PRs"
gh api -X PUT "repos/$REPO/actions/permissions/workflow" --silent \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true

step "Labels"
gh label create slice --repo "$REPO" --color 1d76db --description "Daily roadmap slice" --force
gh label create automation --repo "$REPO" --color 5319e7 --description "Pipeline bookkeeping" --force

step "Repository variables used for commit authorship"
gh variable set OWNER_LOGIN --repo "$REPO" --body "$OWNER_LOGIN"
gh variable set OWNER_ID --repo "$REPO" --body "$OWNER_ID"
gh variable set OWNER_NAME --repo "$REPO" --body "$OWNER_NAME"

step "Ruleset on main: PR required, CI 'gate' must pass, 0 approvals, squash only, no force-push"
existing=$(gh api "repos/$REPO/rulesets" --jq '.[] | select(.name == "main") | .id' || true)
ruleset=$(cat <<'JSON'
{
  "name": "main",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 0,
      "dismiss_stale_reviews_on_push": false,
      "require_code_owner_review": false,
      "require_last_push_approval": false,
      "required_review_thread_resolution": false,
      "allowed_merge_methods": ["squash"]}},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": false,
      "required_status_checks": [{"context": "gate", "integration_id": 15368}]}}
  ]
}
JSON
)
if [ -n "$existing" ]; then
  gh api -X PUT "repos/$REPO/rulesets/$existing" --input - --silent <<<"$ruleset"
else
  gh api -X POST "repos/$REPO/rulesets" --input - --silent <<<"$ruleset"
fi

step "Security: Dependabot alerts and security updates, secret scanning, code scanning"
gh api -X PUT "repos/$REPO/vulnerability-alerts" --silent || true
gh api -X PUT "repos/$REPO/automated-security-fixes" --silent || true
gh api -X PATCH "repos/$REPO" --silent --input - <<'JSON' || true
{"security_and_analysis": {"secret_scanning": {"status": "enabled"},
                           "secret_scanning_push_protection": {"status": "enabled"}}}
JSON
gh api -X PATCH "repos/$REPO/code-scanning/default-setup" --silent -f state=configured || \
  echo "   (code scanning default setup not enabled; you can turn it on under Settings > Code security)"

cat <<EOF

Done. One thing only you can do (it opens a browser to sign in to Claude):

  claude setup-token
  gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo $REPO    # paste the token when prompted

Then start the first run (or wait for 00:30 UTC):

  gh workflow run daily-slice.yml --repo $REPO
EOF
