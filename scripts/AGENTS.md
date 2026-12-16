# AGENTS.md — scripts/ (read root AGENTS.md first)

Load skills `upstream-wheel-management` and `uv`/`modern-python` (root AGENTS.md →
Required skills) before changing `packages.toml` handling or adding a library.
Small, unit-tested Python helpers. Workflows in `.github/workflows/*.yml` are thin
orchestrators that **call these scripts** — keep logic here, never bury it in YAML
`run:` blocks where it cannot be tested in Colab.

## Module map (implement per plan task interfaces exactly)

| Module | Plan task | Responsibility |
|---|---|---|
| `manifest.py` | 1 | Parse `packages.toml` → `PackageSpec`, GitHub matrix JSON |
| `logging_setup.py` | 2 | `loguru` stderr + JSONL sinks, `diagnose=False` on **all** sinks |
| `fetch_sdist.py` | 3 | Fetch PyPI sdist, verify SHA-256, delete partial file on mismatch |
| `verify_wheel.py` | 4 | PEP 425 tags, 16 KB ELF `p_align >= 0x4000`, DT_NEEDED forbidden-glibc check (`libc.so.6`, `ld-linux*`, `libstdc++.so*`) on every `.so`; `--target shims` requires `py3-none-any` and rejects any `.so`/`.pyd`/`.dylib` member (`page_size_ok=True`, no ELF checks) |
| `generate_pep503.py` | 5 | Static PEP 503 index, `normalize_name`, sorted `#sha256=` links |
| `check_pypi_updates.py` | 6 | PyPI updates; flag `upstream_android_available` |
| `write_summary.py` | 7 | `$GITHUB_STEP_SUMMARY` table + `reports/latest-status.md` (<120 lines) |
| `build_shims.py` | shims plan, upcoming | Build the 3 local shims + `PyYAML`/`langdetect` pure wheels declared in `shims.toml` (SHA-256-verified sdists, `PYYAML_FORCE_LIBYAML=0`), then verify each with `verify_wheel.py --target shims` |

## Rules for every script here

- **Re-read root `AGENTS.md` hard rules before editing.** In particular: never fork or
  patch upstream source; fetch official PyPI sdists only.
- `loguru` only, with `diagnose=False` on every sink — a local secret variable must
  never appear in stderr or JSONL tracebacks (pinned by Task 2 test; never weaken it).
- Full type annotations; stdlib first (`tomllib`, `dataclasses`, `zipfile`, `hashlib`);
  third-party limited to plan deps: `loguru`, `pyelftools`, `packaging`, `httpx`.
- Pure/testable functions take injectable clients/paths (e.g. `httpx.Client | None`,
  `tmp_path`-friendly) so `tests/` never touches the network.
- Deterministic output: sort packages, files, and links. Errors are structured
  (`WheelCheckResult`, `UpdateCandidate`) — not just printed exceptions.
- Every module gets a CLI (`if __name__ == "__main__"` or `cli()`) only as specified
  in its plan task Interfaces. CLI exit codes: `0` pass, `1` verification failure.
- Before committing: `uv run ruff check scripts tests` (scoped — vendored skills under `.agents/`/`.opencode/` fail ruff-on-root) and `uv run pytest <your test file> -v`,
  then the full `uv run pytest -v` if you touched shared code (`manifest`, `logging_setup`).
- Update `reports/latest-status.md` after completing your task (see `reports/AGENTS.md`).
