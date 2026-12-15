# AGENTS.md — .github/ (read root AGENTS.md first)

Load skills `authoring-github-workflows`, `github-actions-hardening`, and
`github-actions-efficiency` (root AGENTS.md → Required skills) before editing any
workflow. Workflows are **thin orchestrators** (~30–60 lines each) that call tested scripts in
`scripts/`. If logic doesn't fit in a few obvious steps, it belongs in `scripts/`,
not in a YAML `run:` block. Plans: Tasks 8 (Stage 1) and 9 (Stage 2).

## Rules for every workflow here

- Top-level `permissions: { contents: read }`. Elevate **only** on the job that
  needs it (e.g. publish job: `contents: write`, `pages: write`, `id-token: write`).
- Package matrices: built dynamically from `packages.toml` via
  `scripts/manifest.py` CLI — never hard-code package lists in YAML.
  Always `strategy.fail-fast: false` so one broken upstream package never blocks others.
- Stage indexes stay separate: `build-android-app.yml` → `/android/simple/`;
  `build-termux.yml` → `/termux/simple/`. Never publish one target's wheels to the other.
- 16 KB Rust flags live in workflow `env:` (`CARGO_TARGET_*_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"`),
  never in patched upstream source (root hard rule #1).
- Group noisy output (`::group::`/`::endgroup::`), emit `::error` annotations on
  verification failure, and upload artifacts + reports with `if: always()` so failed
  runs are debuggable via `gh run view <RUN_ID> --log-failed`.
- `auto-update-pypi.yml` opens PRs (weekly cron); it must never push to `main` directly.
- Before **every** commit touching this folder, run and record in the report:
  `actionlint`, `yamllint` on `.github/workflows`, `zizmor` (if available), `shellcheck`
  on any shell script you touched. Zero errors required.
- Pin/manage action versions via `dependabot.yml` (weekly `github-actions` + `pip`).
  Action-version bumps come from Dependabot PRs, not hand edits in unrelated PRs.
- No secrets in logs, summaries, or artifacts. `$GITHUB_STEP_SUMMARY` content comes
  from `scripts/write_summary.py`, never from raw env dumps.
