# 0006. Autonomous daily pipeline on a Claude subscription

- Status: accepted
- Date: 2026-12-28

## Context
The project is built one slice per day with no human in the loop, and with **no pay-per-token API spend**.

Options evaluated against GitHub and Anthropic docs (December 2026):
- **GitHub Copilot cloud agent.** It bills in Copilot AI credits, CI on its PRs needs a manual approval unless a setting is disabled, and assigning issues to it needs a user PAT. Rejected because of the extra cost.
- **Claude Code GitHub Action with an Anthropic API key.** Billed per token. Rejected.
- **Claude Code GitHub Action with a subscription OAuth token** (`claude setup-token`, valid for one year). Usage counts against the owner's Claude Pro limits (a 5-hour window and a weekly cap, shared with interactive use). **Chosen.**

## Decision
- `.github/workflows/daily-slice.yml` runs at 00:30 UTC. One job does everything in order, so no workflow-to-workflow event chains are needed:
  1. Pick the next slice.
  2. Open an issue and create the branch.
  3. Run Claude.
  4. Revert any changes to protected paths.
  5. Push and open the PR.
  6. Dispatch CI and wait for it.
  7. Merge if green. If CI fails, give Claude up to 3 fix attempts. Otherwise log a blocker through a small bookkeeping PR.
- **GITHUB_TOKEN only.** Pushes and PRs made with it do not trigger workflows, so CI is started with `workflow_dispatch`, the documented exception. No PAT or extra GitHub App is needed.
  - Found on the first run (2026-12-29): check runs from a dispatched CI run are not linked to the PR, so the `gate` rule on `main` ignored them and refused the merge. The CI `gate` job therefore also publishes its verdict as a commit status named `gate` on the tested commit, which the rule does see.
- `ANTHROPIC_API_KEY` is forced empty, so usage can never fall back to API billing.
- Claude may not push, call GitHub, or edit `.github/`, `scripts/automation/`, `AGENT.md` or `CLAUDE.md`. The workflow reverts those paths before pushing.
- Model `sonnet`, a turn cap on every session, and one session a day keep usage inside Pro limits. A usage-limit failure is logged as `[transient]` and retried next run. After 3 transient failures, the slice is skipped.
- Merges are squash merges. The commit carries `Co-authored-by` trailers for the owner (noreply address) and Claude.

## Consequences
- $0 beyond the existing Claude Pro plan, and Actions minutes are free on a public repo.
- Days when Pro limits are already used up produce only a bookkeeping change, not a feature.
- The OAuth token expires after a year and must be regenerated before then.
