# Latest Status — beets-android-wheels (Repo 1) — Stages 1 & 2 COMPLETE

## 1. Stage & Current Goal
Plan complete: Tasks 1–9 (wheel factory: PEP 738 Android-app wheels + Termux wheels,
CI/CD, Pages indexes) implemented, reviewed, and live-CI proven. Next project is
Stage 3 (separate future Repo 2 `beets-android`: Kotlin/Compose/Chaquopy app) —
not started. Final whole-branch review: READY-WITH-DEBTS, exit gates MET
(`.superpowers/sdd/2026-12-15-beets-android-wheels-stage1-stage2/final-review.md`).

## 2. State
- Repo: https://github.com/Aviteshmurmu19/beets-android-wheels (public);
  `protect-main` ruleset (PR required). main @ 6a8cab3 (PR #17) + this wrap-up PR pending.
- LIVE indexes (verified HTTP 200, publish run 49601771295 all-success):
  - Android: https://aviteshmurmu19.github.io/beets-android-wheels/android/simple/
  - Termux: https://aviteshmurmu19.github.io/beets-android-wheels/termux/simple/
  Both serve jellyfish 1.3.0 + lap 0.5.14 wheels with #sha256= links (Termux incl. armeabi_v7a).
- Execution model used: subagent-driven (fresh implementer + reviewer + tester per
  task), parallel batches only where file-disjoint, linear single-branch after
  owner ruling (worktrees dropped). Local clones under /tmp/opencode/reference-repos/
  (never committed) for upstream reading.

## 3. Checks Run
- Per-task gates: reviewer Approved + tester PASS on every task (see SDD reports);
  full suite 25 passed (Tasks 1–7 + F1 fix tests).
- Live CI: PR #9 jellyfish/lap Android builds ✅; PR #15 all 6 Termux legs ✅;
  publish dispatch 49601771295: 10/10 builds + publish ✅ (after reusable-concurrency fix PR #17).
- Dependabot F2 processed: PRs #10–14 merged (setup-uv v7, rust-toolchain v2,
  download-artifact v8, upload-pages v5, deploy-pages v5); node20 warnings remain
  only where latest majors still target node20 (checkout v4 etc.) — non-breaking.
- Wrap-up gates: actionlint/yamllint/ruff/pytest re-run on this branch before PR.

## 4. Verbatim Failure Excerpt
None outstanding. Key resolved failures, for the record: setup-uv cache glob
(uv.lock committed); cibuildwheel Android test-command rule (import_test now full
`python -c "..."`); lap numpy xbuild (CIBW_XBUILD_FILES_ANDROID=""); jellyfish
16KB (generic RUSTFLAGS via CIBW_ENVIRONMENT_ANDROID); Termux python 3.13->3.14
upstream move + recipe chain; reusable-workflow concurrency collision in publish.

## 5. Next Single Step / Blocker
Owner: run docs/testing-on-phones.md on the 5 physical phones (binary-only pip
install from the live Termux index; Android-app smoke needs Stage 3 Chaquopy app).
Debts (non-blocking, tracked): DT_NEEDED verification unimplemented in
verify_wheel.py (doc corrected 2026-12-15; becomes Important if ever claimed —
Android mitigated by cibuildwheel import test, Termux has none); 23 tag-pinned
actions (SHA-pin follow-up, Dependabot-maintained majors acceptable meanwhile);
Termux verify accepts any platform tag (arch control = matrix leg + TUR
normalization); release assets exclude Termux wheels; companion spec file
(docs/superpowers/specs/...) never created — design record lives in plan + reports.
Blocker: none.
