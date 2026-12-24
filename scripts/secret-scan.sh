#!/usr/bin/env bash
# Secret scan for `make check` (SEC-12, SECURITY.md T10). Runs the same pinned gitleaks image as
# CI, twice:
#   1. every commit in the history, as CI does;
#   2. the working tree as git sees it — tracked and untracked files, minus everything
#      .gitignore excludes — so a secret is caught before it is committed. Git-ignored files
#      such as .env are local by design and never scanned.
# With --staged (the lefthook pre-commit hook), it scans only the changes staged for commit.
# --redact keeps any finding's value out of the output.
set -euo pipefail

IMAGE="zricethezav/gitleaks@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f" # v8.30.1, as ci.yml
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

gitleaks() {
  docker run --rm --user "$(id -u):$(id -g)" -v "$ROOT:/repo:ro" -v "$1:/scan:ro" -w /repo \
    "$IMAGE" "${@:2}" --config /repo/.gitleaks.toml --redact --no-banner --exit-code 1
}

if [[ "${1:-}" == "--staged" ]]; then
  echo "gitleaks: staged changes"
  gitleaks "$ROOT" git --pre-commit --staged /repo
  exit 0
fi

echo "gitleaks: commit history"
gitleaks "$ROOT" git /repo

TREE="$(mktemp -d)"
trap 'rm -rf "$TREE"' EXIT
git ls-files -z --cached --others --exclude-standard |
  tar --null --files-from=- --ignore-failed-read -cf - 2>/dev/null | tar -xf - -C "$TREE"

echo "gitleaks: working tree (git-ignored files excluded)"
gitleaks "$TREE" dir /scan
