#!/usr/bin/env bash
# Run every local (headless) verification gate for this repo from any directory.
#
# Usage:
#   bash utils/check.sh
#
# Gates: pytest, ruff, actionlint, yamllint, shellcheck, secret-scan.
# Exits non-zero if any gate fails; prints PASS/FAIL per gate.
set -euo pipefail

UTILS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=utils/env.sh
source "$UTILS_DIR/env.sh"
cd "$REPO_ROOT"

failures=0

run_gate() {
    local name="$1"
    shift
    printf '\n==> %s\n' "$name"
    local status=0
    "$@" || status=$?
    if [[ "$status" -eq 0 ]]; then
        printf '[PASS] %s\n' "$name"
    else
        printf '[FAIL] %s (exit %d)\n' "$name" "$status" >&2
        failures=$((failures + 1))
    fi
}

ruff_paths=(scripts tests)
if [[ -d shims ]]; then
    ruff_paths+=(shims)
fi

shellcheck_paths=(colab/bootstrap.sh)
for path in utils/*.sh; do
    if [[ -e "$path" ]]; then
        shellcheck_paths+=("$path")
    fi
done

run_gate "pytest" uv run pytest -q
run_gate "ruff" uv run ruff check "${ruff_paths[@]}"
run_gate "actionlint" actionlint
run_gate "yamllint" yamllint -d "{extends: relaxed, rules: {line-length: {max: 140}}}" .github/workflows
run_gate "shellcheck" shellcheck -x "${shellcheck_paths[@]}"
run_gate "secret-scan" bash "$UTILS_DIR/secret_scan.sh"

if (( failures > 0 )); then
    printf '\n%d gate(s) failed.\n' "$failures" >&2
    exit 1
fi
printf '\nAll local gates passed.\n'
