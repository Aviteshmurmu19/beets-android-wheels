#!/usr/bin/env bash
# Scan tracked files for credential-like patterns.
#
# Usage:
#   bash utils/secret_scan.sh
#
# Prints matched file names only (never the matching line), so secret material
# can never be echoed into logs or reports. Exits 1 on any hit.
set -euo pipefail

UTILS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=utils/env.sh
source "$UTILS_DIR/env.sh"
cd "$REPO_ROOT"

patterns=(
    'gh[pousr]_[A-Za-z0-9]{20,}'
    'github_pat_[A-Za-z0-9_]{20,}'
    '-----BEGIN [A-Z ]*PRIVATE KEY-----'
    'AKIA[0-9A-Z]{16}'
)

hits=0
for pattern in "${patterns[@]}"; do
    if files="$(git grep -l -I -E -e "$pattern" -- . 2>/dev/null)"; then
        printf 'secret-scan: matched tracked file(s):\n%s\n' "$files" >&2
        hits=$((hits + 1))
    fi
done

if (( hits > 0 )); then
    exit 1
fi
printf 'secret-scan: clean (0 matches in tracked files).\n'
