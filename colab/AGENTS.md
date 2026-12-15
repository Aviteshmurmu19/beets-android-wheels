# AGENTS.md — colab/ (read root AGENTS.md first)

Headless-environment rules. Colab (and local headless Linux) is a **stateless
edit + lint + test terminal only** — it is not a build machine.

## Install here (via bootstrap.sh, Task 1)

`uv`, `gh`, `actionlint`, `yamllint`, `shellcheck` (+ `ruff`/`pytest` via `uv sync --extra dev`, `opencode`).
Bootstrap (~20 s/fresh session) must: `set -euo pipefail`, run `uv sync --extra dev`,
and verify `GH_TOKEN` exists **without printing it** (boolean check only).
It pins the actionlint download to a version argument
(`bash download-actionlint.bash 1.7.12 "$actionlint_dir"` — the script's
signature is `[[VERSION] DIR]`; passing only the directory aborts the whole
bootstrap under `set -e` before `uv sync`, observed on a fresh VM 2026-12-15).
A fixed bootstrap must run end-to-end (exit 0, "Bootstrap complete.") with
`actionlint` initially absent.

## Never install/run here

Android NDK/SDK/emulator, Rust toolchain, Docker builds, Gradle/Android builds.
All compilation runs on GitHub Actions runners (see `.github/AGENTS.md`).
If a task seems to need a local build, you are misreading the plan — escalate via report.

## Secrets & state

- Token arrives via environment (Colab Secrets or `.env` **outside** the repo, e.g.
  `/content/.env`). Never copy it into the repo, a script, a log, or a commit.
  Never `echo $GH_TOKEN`. Use repo-scoped fine-grained PAT per root hard rules.
- Sessions are ephemeral: uncommitted work is lost on disconnect. Commit/push your
  task branch early; keep `reports/latest-status.md` committed on the branch (or
  copied to Drive) so the next session/agent resumes from the report, not memory.
- `gh` is the interface to GitHub: branches, PRs, `gh run list`,
  `gh run view <RUN_ID> --log-failed`. Paste verbatim excerpts into the report —
  never paraphrase CI failures (see `reports/AGENTS.md`).
