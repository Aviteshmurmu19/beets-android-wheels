# AGENTS.md — utils/ (read root AGENTS.md first)

Agent-facing shell helpers shared across sessions and subagents. They are **not**
part of the Python package (`pyproject.toml` packages `scripts` only), are not
imported by workflows, and are never published to any wheel index.

## Contents

| Script | Purpose |
|---|---|
| `env.sh` | Source (`source utils/env.sh`) to export `REPO_ROOT`, `PATH="$HOME/.local/bin:$PATH"`, `UV_CACHE_DIR=/tmp/opencode/uv-cache`, and `UV_PROJECT_ENVIRONMENT=/tmp/opencode/beets-wheels-venv` (existing overrides win). Never execute it as a standalone command. |
| `check.sh` | Run every local headless gate from any cwd: `pytest -q`, `ruff check` (`scripts tests`, plus `shims` when present), `actionlint`, relaxed/140 `yamllint` on `.github/workflows`, `shellcheck` (`colab/bootstrap.sh` + tracked `utils/*.sh`), and `secret_scan.sh`. Prints PASS/FAIL per gate; exits 1 if any fail. Use before every commit and before reporting done. |
| `secret_scan.sh` | Scan tracked files for credential-like patterns (GitHub tokens, private keys, AWS access keys). Prints matched **file names only**, never matching lines; exits 1 on a hit. |

## Rules for scripts here

- Runnable scripts start with `set -euo pipefail`. `env.sh` is the exception:
  it is sourced into the caller's shell and must not enable `set -e` or call
  `exit`.
- Must be `shellcheck` clean before commit and callable from any directory
  (resolve paths relative to `BASH_SOURCE[0]`, then `cd "$REPO_ROOT"`).
- Never print, echo, or log secret values; report presence/matches as boolean
  or file names only (root AGENTS.md hard rule #3).
- Keep paths repo-relative and free of policy duplication: `env.sh` only
  provides defaults — callers may override `UV_CACHE_DIR` /
  `UV_PROJECT_ENVIRONMENT`.
- Extend `check.sh` with a new gate rather than telling agents to paste long
  ad-hoc command chains; if the gate list changes, update this file and root
  `AGENTS.md` in the same commit.
- No Python here — reusable Python logic belongs in `scripts/` with unit tests.
