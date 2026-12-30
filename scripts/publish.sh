#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -B scripts/repository_target.py --private
./scripts/validate.sh
./scripts/security-scan.sh --all-history
BRANCH=$(git symbolic-ref --short HEAD)
python3 -B scripts/repository_target.py --private
git -c push.followTags=false push -u origin "HEAD:refs/heads/$BRANCH"
echo "✔ Private branch published. Publish each reviewed tag separately."
