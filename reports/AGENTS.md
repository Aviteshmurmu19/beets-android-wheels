# AGENTS.md — reports/ (read root AGENTS.md first)

`reports/latest-status.md` is the multi-session handoff contract between agents
(local agent, subagents, helper agents on other machines). It is how a fresh agent
with zero context resumes correct work. Treat it as mandatory, not optional.

## Update it after EVERY task and EVERY failed CI run

Five sections, **under 120 lines total** (enforced for generated summaries by Task 7):

1. **Stage & current goal** — e.g. `Stage 1 — Task 4: verify_wheel 16 KB check`.
2. **State** — branch name, latest commit SHA, PR link/number, CI run ID + URL.
3. **Checks run** — exact commands (`uv run pytest -v`, `actionlint`, …) and pass/fail each.
4. **Verbatim failure excerpt** — exact 15–30 lines from `gh run view --log-failed`
   or `reports/run.jsonl`. Copy-paste, never paraphrase, never summarize away the error.
5. **Next single step / blocker** — one concrete next action, or the one decision needed.

## Rules

- No secrets, tokens, or env dumps in this file — ever. Redact if CI output contained any.
- `latest-status.md` is committed to the active task branch so it survives Colab
  disconnects. Raw `run.jsonl` logs are CI artifacts (uploaded `if: always()`),
  not committed history.
- If a plan deviation was forced (test/interface change), state it here explicitly
  with reason — silent drift between plan and code is forbidden (see root `AGENTS.md`).
- Success path: sections 4 may be "none" and section 5 names the next plan task.
- A fresh subagent reads this file **before** its task's plan section, and rewrites
  it when done. If this file is stale, that is the first bug to fix.
