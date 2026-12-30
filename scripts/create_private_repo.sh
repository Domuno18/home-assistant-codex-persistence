#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

PUSH=0
REPO_NAME=""
for arg in "$@"; do
  case "$arg" in
    --push) PUSH=1 ;;
    -*) echo "Usage: $0 [repo-name] [--push]"; exit 2 ;;
    *) [ -z "$REPO_NAME" ] || { echo "Only one repository name is allowed."; exit 2; }
       REPO_NAME="$arg" ;;
  esac
done

command -v gh >/dev/null 2>&1 \
  || { echo "ERROR: GitHub CLI (gh) is missing."; exit 1; }
git rev-parse --git-dir >/dev/null 2>&1 \
  || { echo "ERROR: initialize the local Git repository first."; exit 1; }
git rev-parse -q --verify HEAD >/dev/null 2>&1 \
  || { echo "ERROR: create a validated initial commit first."; exit 1; }

DECLARED=$(python3 -B scripts/repository_target.py --create-name "$REPO_NAME")
git config core.hooksPath .githooks
./scripts/validate.sh
./scripts/security-scan.sh --all-history
if ! git remote get-url origin >/dev/null 2>&1; then
  echo "Creating the declared private GitHub repository."
  GH_HOST=github.com gh repo create "$DECLARED" --private --source=. --remote=origin >/dev/null
fi
python3 -B scripts/repository_target.py --private

if [ "$PUSH" -eq 1 ]; then
  exec ./scripts/publish.sh
fi

echo "Nothing pushed yet. After review: ./scripts/publish.sh"
