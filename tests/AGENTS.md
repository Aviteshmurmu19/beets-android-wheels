# AGENTS.md — tests/ (read root AGENTS.md and scripts/AGENTS.md first)

Load skill `test-driven-development` (see root AGENTS.md → Required skills) **before**
writing any implementation code. Strict TDD per plan task: **write the failing test,
run it, confirm the expected failure, then implement.** Skipping the red step is a process violation — record
both the failing and passing runs in `reports/latest-status.md`.

## Rules

- One test file per script: `test_<module>.py`, mirroring the plan's **Files** list.
- Tests must match the plan's pinned snippets/interfaces. If reality forces a change,
  note the deviation + reason in `reports/latest-status.md` — never silently edit a
  test expectation to make an implementation pass.
- **No network in tests:** use `httpx.MockTransport`, `tmp_path`, in-memory zips.
  No real PyPI calls, no real GitHub calls, no sleeps/polling.
- Cases that must never be weakened or deleted (plan Review Focus):
  1. `test_verify_wheel.py` — 4 KB-aligned `.so` fails, error names the member and `0x1000`.
  2. `test_check_pypi_updates.py` — official `android_24_arm64_v8a` wheel ⇒ `upstream_android_available=True`.
  3. `test_logging_setup.py` — sentinel secret absent from stderr **and** `run.jsonl`.
  4. `test_fetch_sdist.py` — SHA-256 mismatch raises `ValueError`, temp dir left empty.
  5. `test_generate_pep503.py` — normalization (`PyYAML`, `charset_normalizer`) + empty dir.
- Run order: your file first (`uv run pytest tests/test_<module>.py -v`), then full
  suite (`uv run pytest -v`) before committing. A red full suite blocks your commit.
- Fixtures/helpers (fake ELF/wheel builders) live in the test file that uses them;
  keep them minimal and deterministic.
- New behavior without a failing-first test does not merge. Bug fix ⇒ regression
  test that fails on the old code first.
