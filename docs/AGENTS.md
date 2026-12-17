# AGENTS.md — docs/ (read root AGENTS.md first)

Documentation in this tree is part of the contract, not decoration. Agents execute
from these files when they have no other context.

## Contents and their rules

- `superpowers/plans/2026-12-15-beets-android-wheels-stage1-stage2.md` — Plan 01
  (Tasks 1–9, Stages 1–2, Repo 1). Extracted from `Docs/Chats 01.md` on 2026-12-15;
  formatting restored, wording preserved. Check off `- [ ]` steps as verifiably done.
  Do not rewrite task Interfaces to fit an implementation — deviations go in
  `reports/latest-status.md` with a reason, and the plan is amended explicitly if accepted.
- `superpowers/plans/2026-12-16-pure-python-shims-index.md` — Plan 02 Plan 1
  (Tasks 1–7, pure-Python `/shims/simple/` index). Plan 02 Plan 2
  (`beets-android` Stage 3A Repo 2) was executed in Repo 2 and is COMPLETE
  (PRs #1–#11; smoke PASS 2026-12-17); draft remains owner-private in
  `Docs/Plan 02 (Draft Plans 1+2).md`.
- `superpowers/specs/2026-12-15-beets-android-wheels-spec.md` — companion design notes,
  to be created before execution per plan **Spec** line (not yet created).
- `testing-on-phones.md` — binary-only smoke-test commands + hardware matrix.
  Phones 2–5 are currently unavailable; Moto G4 Plus (Android 7 `v7a`) is the
  active device (app Stage 3A smoke FINAL PASS 2026-12-17; fresh-Termux verified
  2026-12-17). Includes the `/shims/simple/` sanity check (use an isolated venv:
  `lap==0.99.0`, `jellyfish==1.99.0`, `numpy==2.99.0`; `--only-binary=:all:`,
  never `--force-reinstall`, install `libc++`).

## Rules

- `Docs/Chats 01.md` (repo root of workspace, outside the future git repo tree) is the
  original helper-agent conversation archive: **never edit or delete it.**
- Keep paths repo-relative and valid from the repo root (`beets-android-wheels/`).
- Any doc claiming a command works must have been run (or marked UNTESTED with why),
  per root verification rules. Untested build claims are labelled, never presented as fact.
- New docs go in the subtree a fresh agent would look in first: plans → `superpowers/plans/`,
  specs → `superpowers/specs/`, user/device guides → here.
