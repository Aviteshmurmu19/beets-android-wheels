# AGENTS.md — shims/ (read root AGENTS.md first)

Original, minimal pure-Python shims (`numpy`, `lap`, `jellyfish`) declared in
`shims.toml` and published only to the strictly isolated `/shims/simple/`
index. `PyYAML` and `langdetect` are NOT shims: they are built unchanged
from SHA-256-verified official PyPI sdists (see `shims.toml`).

## Rules

- Stdlib-only pure Python: every shim wheel must be `*-py3-none-any.whl`
  with zero compiled extensions — no `.so`, `.pyd`, or `.dylib` members.
- Never fork, vendor, copy, or patch upstream repositories or releases
  (`numpy`, `lap`, `jellyfish`, `PyYAML`, `langdetect`, …). Shims here are
  original implementations of the minimal interface `beets` needs, written
  from scratch in this repo; upstream sdists are fetched unmodified.
- Never mix indexes: shims publish only to `/shims/simple/`, never to
  `/android/simple/` or `/termux/simple/` (root AGENTS.md hard rule 5).
- `shims.toml` is the plug-in point for this index, mirroring
  `packages.toml`: add/remove a shim or pure sdist there, never by editing
  workflow matrices by hand.
- No network and no third-party imports in shim code or shim tests:
  tests use `tmp_path`/in-memory fixtures only (see `tests/AGENTS.md`).
- Before committing shim code or tests: `uv run ruff check scripts tests
  shims` and the parity tests for the touched shim must pass
  (`uv run pytest tests/test_shim_<name>.py -v`), and every built wheel
  must pass `scripts/verify_wheel.py --target shims` (Review Focus #3:
  an accidental `.so` leak, e.g. `_yaml`, must fail verification).
