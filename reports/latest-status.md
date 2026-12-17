# Latest Status — beets-android-wheels (Repo 1) — integration of PRs #28–#31 + Plan 02 shims

## 1. Stage & Current Goal
Integrating the four open PRs (#28 handoff-2026-12-15, #29 utils,
#30 Plan 02 pure-Python `/shims/simple/` index, #31 handoff-2026-12-16) on an
integration branch before merge to `main`. After merge: dispatch
`publish-pages.yml` on `main` and verify all 3 live indexes. Phones 2–5 are
unavailable; Phone 1 (Moto G4 Plus, Android 7 v7a) is the active test device
(SSH over Tailscale, fresh Termux verified 2026-12-17).

## 2. State
- Repo: https://github.com/Aviteshmurmu19/beets-android-wheels (public);
  `protect-main` requires PR + `Lint and test` status check.
- `main` @ `8848712` (PR #27). Open PRs: #28 `7930f90`, #29 `48b6908`,
  #30 `e1fcab1` (`feat/shims-index`, Plan 02 Tasks 1–7), #31 `ecc62f4`.
- `feat/shims-index` adds `/shims/simple/` pure-Python index
  (`numpy 2.99.0`, `lap 0.99.0`, `jellyfish 1.99.0`, `PyYAML 6.0.5`,
  `langdetect 1.0.9`), `build_shims.py`, `build-shims.yml` (Chaquopy
  resolver gates + zero-native `beets==2.15.0` smoke), `publish-pages.yml`
  shims integration, docs, and 29 new tests (59 total).
- PR #32 https://github.com/Aviteshmurmu19/beets-android-wheels/pull/32
  (`integration/merge-open-prs`, worktree `/content/work/JustBeetIt-integration`)
  merges #28, #29, #30, #31; #30 conflicts resolved in AGENTS.md,
  docs/testing-on-phones.md, reports/latest-status.md (all context combined).
  CI at initial head `66bf50f`: `Lint and test` PASS, `Build pure-Python shim
  wheels` PASS; `Build Android App Wheels` in progress (PASS on #30);
  `Build Termux Wheels` FAILURE = same external upstream drift.
- PR #30 CI (head `e1fcab1`): `Lint and test` PASS; `Build pure-Python shim
  wheels` PASS (5 wheels + both Chaquopy gates + zero-native smoke); `Build
  Android App Wheels` PASS; `Build Termux Wheels` FAILURE is external
  upstream TUR/`termux-packages` patch drift (no-fork rule: do not patch).
- Live indexes: Android + Termux live (publish run 49648489528 verified).
  `/shims/simple/` PENDING merge + `publish-pages.yml` dispatch on `main`.

## 3. Checks Run
- PR #30 head `e1fcab1` (Task 7): `pytest -q` 59 passed; `ruff check scripts
  shims tests` PASS; actionlint PASS; yamllint relaxed/140 PASS; shellcheck
  PASS; secret scan clean.
- Local pre-integration baseline on `main`: `pytest tests -q` 30 passed.
- Local build simulation on `feat/shims-index`: 5 wheels built py3-none-any
  with zero native members; resolver gates + zero-native smoke passed;
  publish assemble/live-verify simulation passed incl. fail-closed guards.
- On-device Phone 1 (2026-12-15): Termux binary-only install PASS,
  jellyfish PASS, lap PASS after libc++ 27c→30.
- Fresh Termux SSH-over-Tailscale verified 2026-12-17 (see private handover).
  On-device fresh Termux (2026-12-17): pkg install python 3.14.10 +
  python-numpy 2.5.5 + libc++ 30; live Termux index binary-only install
  jellyfish 1.3.0 + lap 0.5.14 PASS, both import tests PASS.
- Shims wheels built locally (5/5 verified py3-none-any, zero native) and
  tested on Phone 1 in an isolated Termux venv: numpy 2.99.0 + lap 0.99.0 +
  jellyfish 1.99.0 install/import/jaro/lapjv PASS (2026-12-17). Live
  `/shims/simple/` returns 404 until merge + publish dispatch. Found/fixed
  docs pitfall: unversioned system-env pip install reports already-satisfied
  and real jellyfish 1.3.0 lacks `__version__`; docs now use isolated venv.
- Integration branch gates (`bash utils/check.sh`): pytest 59 passed, ruff,
  actionlint, yamllint, shellcheck, secret-scan all PASS.

## 4. Verbatim Failure Excerpt
Build Termux Wheels run 49914091943 (all 6 legs, same external cause):
```
Applying patch: ./common-files/building-system-patches/0700-auto-update.patch
Applying patch: ./common-files/building-system-patches/0701-allow-reuse-pr.patch
1 out of 8 hunks FAILED -- saving rejects to file scripts/utils/termux_reuse_pr_build_artifacts.sh.rej
##[error]Process completed with exit code 1.
...
##[error]No wheels were built.
```
Earlier publish failure run 49644943171 was resolved by #22 (URL bug +
transient deploy-pages metadata); no outstanding failure in our code.

## 5. Next Single Step / Blocker
Owner: review/merge PR #32 (supersedes #28–#31 — close old PRs after merge).
After merge: dispatch `publish-pages.yml` on `main`, verify all 3 indexes with
curl+sha256, re-run `phone-smoke shims` on the Moto G4 Plus against the live
`/shims/simple/`, record run ID/evidence here. Known non-blocking debts:
Termux CI external upstream drift; tag-release ZIP path untested; companion
spec never created; deferred reviewer minors. Blocker: none.
