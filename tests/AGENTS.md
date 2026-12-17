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
  1. `test_verify_wheel.py` — 4 KB-aligned `.so` fails, error names the member and `0x1000`; `--target shims` requires `py3-none-any` (rejects non-py3 interpreter e.g. `cp313-none-any`/`py2-none-any`) and rejects `.so`/`.pyd`/`.dylib` members with the exact member name.
  2. `test_check_pypi_updates.py` — official `android_24_arm64_v8a` wheel ⇒ `upstream_android_available=True`.
  3. `test_logging_setup.py` — sentinel secret absent from stderr **and** `run.jsonl`.
  4. `test_fetch_sdist.py` — SHA-256 mismatch raises `ValueError`, temp dir left empty.
  5. `test_generate_pep503.py` — normalization (`PyYAML`, `charset_normalizer`) + empty dir.
  6. `test_shim_numpy.py` — Review Focus #5: `.shape/.ndim/.size`, `arr[i]` + `arr[i,j]`,
     `__iter__`, `.tolist()`, `asarray`, `empty`, `inf`; `array()` preserves
     zero-size shape/dtype on ndarray inputs.
  7. `test_shim_lap.py` — Review Focus #1: rectangular `lapjv(..., extend_cost=True)`
     (`rows > cols`, `rows << cols`) returns `-1` unassigned and 0 optimal-cost
     mismatches vs brute-force oracle; 57×57 timing budget.
  8. `test_shim_jellyfish.py` — Review Focus #2: Myers `levenshtein_distance` via
     `dict[str, int]` + arbitrary-precision ints; CJK/emoji/empty/>64-char parity
     vs reference DP; 200 random pairs; 16,245-pair benchmark `< 1.5s`.
  9. `test_build_shims.py` — local shims build as `py3-none-any` with zero `.so`,
     pass `verify_wheel(..., "shims")`, emit 3 result JSONs, PEP 503 index has
     `jellyfish/`, `lap/`, `numpy/` links. Note: this test invokes `uv build`
     (may fetch build backend metadata on a cold cache; it must never call real
     PyPI/GitHub APIs itself).
- Shims tests live alongside script tests as `test_shim_<name>.py`; backend is
  setuptools across all shims; keep tests Python 3.13-compatible and deterministic.
- Run order: your file first (`uv run pytest tests/test_<module>.py -v`), then full
  suite (`uv run pytest -v`) before committing. A red full suite blocks your commit.
- Fixtures/helpers (fake ELF/wheel builders) live in the test file that uses them;
  keep them minimal and deterministic.
- New behavior without a failing-first test does not merge. Bug fix ⇒ regression
  test that fails on the old code first.
