#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .githooks/secret-patterns.sh

MODE="${1:---working-tree}"
export GIT_NO_REPLACE_OBJECTS=1
# Keep both history entry points on the same full scan.
if [ "$MODE" = --history ]; then MODE=--all-history; fi
FUND=0
TMP_DATEI=""

cleanup() {
  [ -z "$TMP_DATEI" ] || [ ! -f "$TMP_DATEI" ] || rm -f -- "$TMP_DATEI"
  return 0
}
trap cleanup EXIT

# Check exact index bytes, tracked/unignored sources or all reachable Git
# objects. No match value or path is printed on disclosure failures.
case "$MODE" in
  --working-tree|--staged|--all-history)
    python3 -B scripts/check_disclosure.py "$MODE" ;;
  --all)
    python3 -B scripts/check_disclosure.py --working-tree
    python3 -B scripts/check_disclosure.py --all-history ;;
esac

scan_working_tree() {
  echo "Security-Scan: working tree"
  if git rev-parse --git-dir >/dev/null 2>&1; then
    while IFS= read -r -d '' datei; do
      [ -f "$datei" ] || continue
      if ! scanne_datei "$datei" "$datei"; then FUND=1; fi
    done < <(git ls-files -co --exclude-standard -z)
  else
    while IFS= read -r -d '' datei; do
      if ! scanne_datei "$datei" "$datei"; then FUND=1; fi
    done < <(find . -type f -not -path './.git/*' -not -path '*/__pycache__/*' \
      -not -path './dist/*' -not -path './.venv/*' -not -name '*.pyc' -print0)
  fi
}

scan_staged() {
  git rev-parse --git-dir >/dev/null 2>&1 \
    || { echo "ERROR: --staged requires a Git repository."; exit 2; }
  echo "Security-Scan: staged content"
  while IFS= read -r -d '' datei; do
    TMP_DATEI=$(mktemp)
    git show ":$datei" > "$TMP_DATEI"
    if ! scanne_datei "$datei (staged)" "$TMP_DATEI"; then FUND=1; fi
    rm -f -- "$TMP_DATEI"
    TMP_DATEI=""
  done < <(git diff --cached --name-only --diff-filter=ACMR -z)
}

scan_history() {
  echo "Security-Scan: complete reachable history"
  if git log --numstat --format= --all -- \
      | grep -E '^-[[:space:]]+-[[:space:]]+' >/dev/null; then
    echo "  Binary file found in scanned history; clean or approve manually."
    FUND=1
  fi
  if ! git log -p --all -- | scanne_strom "Git history"; then
    FUND=1
  fi
}

case "$MODE" in
  --working-tree) scan_working_tree ;;
  --staged) scan_staged ;;
  --all-history) scan_history ;;
  --all)
    scan_working_tree
    scan_history
    ;;
  *)
    echo "Usage: $0 [--working-tree|--staged|--history|--all-history|--all]"
    exit 2
    ;;
esac

if [ "$FUND" -ne 0 ]; then
  echo "ERROR: possible secret or binary finding; do not print or bypass values."
  echo "Rotate a committed credential first, then clean history."
  exit 1
fi
echo "Security scan clean."
