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
  `build-termux.yml` → `/termux/simple/`; `build-shims.yml` → `/shims/simple/`
  (pure-Python only, strictly isolated — never mix any of the three).
- Required status-check context is the job name **`Lint and test`** in
  `ci-lint.yml` — keep it verbatim; ruff scope is `scripts shims tests`.
- Reusable workflows called via `workflow_call` (`build-android-app.yml`,
  `build-termux.yml`, `build-shims.yml`) must have **no workflow-level
  `concurrency:` block** — PR #17 collision skipped the publish job; the caller
  `publish-pages.yml` owns concurrency.
- `build-termux.yml` clones pypi-wheel-builder + TUR, runs `setup-environment.sh`
  (which clones current termux-packages), and **must keep removing
  `common-files/building-system-patches/0701-allow-reuse-pr.patch`** after the
  TUR copy: pypi-wheel-builder's 0701 went stale against termux-packages commit
  576a829 (2026-12-15 change to `termux_reuse_pr_build_artifacts.sh`), while
  TUR's refreshed 0007 applies cleanly. Never touch upstream library source;
  the removed patch only rewired TUR CI artifact-reuse URLs for local builds.
- `build-shims.yml` must keep: 5 pure wheels (`numpy 2.99.0`, `lap 0.99.0`,
  `jellyfish 1.99.0`, `PyYAML 6.0.5`, `langdetect 1.0.9`); Chaquopy resolver
  gate 1 `--python-version 3.11.14` (NOT bare 3.11) with platforms
  `android_24_armeabi_v7a` + `android_21_armeabi_v7a`, abi cp311; gate 2
  Python 3.13 / `android_24_arm64_v8a` / cp313; both `--only-binary=:all:`
  with local test index + `https://chaquo.com/pypi-13.1/`; assert the five
  pinned packages resolve `py3-none-any` (gate 1 accepts pure
  `py2.py3-none-any` only for transitive `filetype`); zero-native
  `beets==2.15.0` smoke (zero `.so` scoped to the five packages, not whole venv).
- `publish-pages.yml` shims integration must keep: fail-closed
  `needs: [build, build-termux, build-shims]`; per-target zero-`.whl` guard;
  shims `*-py3-none-any.whl` filename guard; wheels copied beside
  `site/shims/simple/<pkg>/index.html`; landing page link for shims; third
  tagged-release ZIP `shims-wheels-<tag>.zip`; post-deploy live verify
  extended to shims; `PAGES_BASE_URL` uses `github.event.repository.name`
  (PR #22 fix — never `github.repository`). Leave android/termux blocks intact.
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
