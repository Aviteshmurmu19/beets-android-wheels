# Latest Status — beets-android-wheels (Repo 1) — Plan 02 shims LIVE + all 3 indexes verified

## 1. Stage & Current Goal
PRs #28–#31 integrated via PR #32; Termux CI unblocked via PR #33; all three
indexes (Android app, Termux, pure-Python shims) are live, deployed by
publish-pages run 50002437477, and independently verified. Goal now: Plan 02
is complete for Repo 1; next is owner decision to start Plan 02 Plan 2 /
Stage 3A (`beets-android`, Repo 2) using `docs/Plan 02 (Draft Plans 1+2).md`.
Phone 1 (Moto G4 Plus, Android 7 `v7a`) is active and verified; Phones 2–5
are unavailable.

## 2. State
- Repo: https://github.com/Aviteshmurmu19/beets-android-wheels (public);
  `protect-main` requires PR + `Lint and test` status check.
- `main` @ `137e6e1` (PR #33). Merged: #28 `docs/session-handoff-2026-12-15`,
  #29 `chore/agent-utils`, #30 `feat/shims-index` (Plan 02 Tasks 1–7),
  #31 `docs/session-handoff-2026-12-16` via PR #32 `3af0197`
  (integration/merge-open-prs); #33 `137e6e1` fixes Termux CI stale patch.
- Plan 02 shims: `/shims/simple/` pure-Python index (`numpy 2.99.0`,
  `lap 0.99.0`, `jellyfish 1.99.0`, `PyYAML 6.0.5`, `langdetect 1.0.9`),
  `build_shims.py`, `build-shims.yml` (Chaquopy resolver gates + zero-native
  `beets==2.15.0` smoke), `publish-pages.yml` shims integration, utils/
  helpers, 59 tests.
- Publish run 50002437477 (workflow_dispatch on `main` @ `137e6e1`):
  SUCCESS — Android, Termux (6/6 legs), shims (5 wheels), Deploy, and Verify
  live wheel downloads all green.
- LIVE indexes (all HTTP 200, verified 2026-12-17):
  - Root: https://aviteshmurmu19.github.io/beets-android-wheels/
  - Android: https://aviteshmurmu19.github.io/beets-android-wheels/android/simple/
  - Termux: https://aviteshmurmu19.github.io/beets-android-wheels/termux/simple/
  - Shims: https://aviteshmurmu19.github.io/beets-android-wheels/shims/simple/
- Independent live check: all 5 shims index pages HTTP 200; downloaded wheels
  match `#sha256=` fragments (jellyfish 5e327bb3bfa7, lap d72299b93100,
  numpy ab363b76b026, pyyaml 214bd811523b, langdetect 049469199fb0).

## 3. Checks Run
- PR #32 head `e2a58e4`: `Lint and test` PASS, `Build pure-Python shim
  wheels` PASS, `Build Android App Wheels` PASS; `Build Termux Wheels` failed
  on external stale patch (fixed in #33).
- PR #33 head `f0ddd22`: `Lint and test` PASS; all 6 `Build Termux Wheels`
  legs PASS (3m44s–5m37s), `Prepare matrix` PASS; mergeState CLEAN.
- Integration branch `bash utils/check.sh`: pytest 59 passed, ruff,
  actionlint, yamllint, shellcheck, secret-scan all PASS.
- On-device Moto G4 Plus fresh Termux (2026-12-17, SSH over Tailscale):
  Python 3.14.10, NumPy 2.5.5, libc++ 30; live Termux index binary-only
  install `jellyfish 1.3.0` + `lap 0.5.14` PASS, both import tests PASS.
- On-device live shims check (`phone-smoke shims`, isolated venv, HTTP index):
  installed `2.99.0 0.99.0 1.99.0`, `jaro_similarity` PASS, `SHIMS_SMOKE_OK`.
- On-device `phone-smoke info`: page_size 4096, termux index 200, shims 200.

## 4. Verbatim Failure Excerpt
Resolved by PR #33 (Termux run 49914091943, all 6 legs, same external cause):
```
Applying patch: ./common-files/building-system-patches/0700-auto-update.patch
Applying patch: ./common-files/building-system-patches/0701-allow-reuse-pr.patch
1 out of 8 hunks FAILED -- saving rejects to file scripts/utils/termux_reuse_pr_build_artifacts.sh.rej
##[error]Process completed with exit code 1.
...
##[error]No wheels were built.
```
Root cause: `pypi-wheel-builder` 0701 patch stale vs current `termux-packages`
after upstream commit 576a829 changed `termux_reuse_pr_build_artifacts.sh`;
TUR refreshed its 0007 equivalent 2026-12-16. Fix in our workflow: remove
stale 0701 after copying TUR over pypi-wheel-builder; no upstream library
source modified. No outstanding failure now.

## 5. Next Single Step / Blocker
Owner: confirm starting Plan 02 Plan 2 / Stage 3A (`beets-android`, separate
new repo) — owner choices still pending from earlier handoff (distribution
target; tagger-only vs tagger+ffmpeg). Known non-blocking debts: tag-release
ZIP path untested live (no tags yet); companion spec never created; deferred
reviewer minors. Blocker: none.
