# AGENTS.md — docs/ (read root AGENTS.md first)

Documentation in this tree is part of the contract, not decoration. Agents execute
from these files when they have no other context.

## Contents and their rules

- `superpowers/plans/2026-12-15-beets-android-wheels-stage1-stage2.md` — **the plan**
  (Tasks 1–9, Stages 1–2, Repo 1). Extracted from `Docs/Chats 01.md` on 2026-12-15;
  formatting restored, wording preserved. Check off `- [ ]` steps as verifiably done.
  Do not rewrite task Interfaces to fit an implementation — deviations go in
  `reports/latest-status.md` with a reason, and the plan is amended explicitly if accepted.
- `superpowers/specs/2026-12-15-beets-android-wheels-spec.md` — companion design notes,
  to be created before execution per plan **Spec** line (not yet created).
- `testing-on-phones.md` — Task 9 deliverable: exact binary-only smoke-test commands
  for Android 7 v7a, Android 11 v7a, Android 10/15/16 v8a (Termux: all five;
  PEP 738 app wheels: the three v8a phones only). Commands must use `--only-binary=:all:`
  so pip can never silently fall back to compiling on-device.

## Rules

- `Docs/Chats 01.md` (repo root of workspace, outside the future git repo tree) is the
  original helper-agent conversation archive: **never edit or delete it.**
- Keep paths repo-relative and valid from the repo root (`beets-android-wheels/`).
- Any doc claiming a command works must have been run (or marked UNTESTED with why),
  per root verification rules. Untested build claims are labelled, never presented as fact.
- New docs go in the subtree a fresh agent would look in first: plans → `superpowers/plans/`,
  specs → `superpowers/specs/`, user/device guides → here.
