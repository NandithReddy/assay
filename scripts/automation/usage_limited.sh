#!/usr/bin/env bash
# Prints "true" if a Claude session ended because of a subscription usage limit.
#   usage: usage_limited.sh EXECUTION_FILE
# Only the final result message is inspected, so code that merely mentions rate limits
# (for example slice S16) does not trip it.
set -uo pipefail
f="${1:-}"
if [ -z "$f" ] || [ ! -s "$f" ]; then echo false; exit 0; fi
final=$(jq -r '[.[] | select(.type == "result")] | last | "\(.subtype // "") \(.result // "")"' "$f" 2>/dev/null || true)
if grep -qiE "usage limit|limit reached|limit will reset|resets at|out of (extra )?usage" <<<"$final"; then
  echo true
else
  echo false
fi
