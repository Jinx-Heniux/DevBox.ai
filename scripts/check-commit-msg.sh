#!/usr/bin/env bash
# lefthook commit-msg: the subject cites the prompt-log entry it comes from, as
# "#NNN — <what changed>" (docs/PROMPT_LOG.md; AGENTS.md "Log before you commit").
# Merge, revert, fixup!, squash! and amend! subjects that git writes itself are let through.
set -euo pipefail

# Git's own comment lines start with "# " or are a bare "#"; the subject's "#NNN" has no space.
subject="$(grep -Ev '^#( |$)' "$1" | sed -n '/[^[:space:]]/{p;q}' || true)"

if [[ "$subject" =~ ^(Merge|Revert|fixup!|squash!|amend!)[[:space:]] ]]; then
  exit 0
fi
if [[ "$subject" =~ ^#[0-9]{3,}\ —\ [^[:space:]] ]]; then
  exit 0
fi

echo "commit-msg: the subject must start with the prompt-log entry, e.g. '#041 — Add lefthook hooks'" >&2
echo "            (got: '$subject')" >&2
exit 1
