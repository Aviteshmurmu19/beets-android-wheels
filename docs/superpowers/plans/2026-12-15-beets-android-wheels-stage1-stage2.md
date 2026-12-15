# Beets Android Wheels (Stages 1 & 2) Implementation Plan

> **Source:** Clean markdown extracted 2026-12-15 from `Plan 01 Superset.txt` (owner-supplied superset of the helper-agent plan in `Docs/Chats 01.md`). The `.txt` was deleted after extraction per owner instruction. This replaces an earlier whitespace-restored reconstruction.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Build a zero-fork, YAML-and-Python CI/CD repository (`beets-android-wheels`) that automatically compiles, verifies, and publishes PEP 738 Android App wheels (Stage 1) and Termux wheels for Android 7–17 (Stage 2) to a static GitHub Pages PEP 503 index, managed safely by headless Linux AI agents (OpenCode in Colab).

**Architecture:** One declarative `packages.toml` manifest drives thin GitHub Actions workflows (`.github/workflows/*.yml`) that call small, unit-tested Python scripts (`scripts/*.py`) rather than inline shell logic. Stage 1 builds PEP 738 64-bit wheels via `cibuildwheel --platform android` (`arm64_v8a`, `x86_64`), Stage 2 builds Termux wheels via Termux’s cross-build container (`arm`/`v7a`, `aarch64`/`v8a`, `x86_64`), and both publish into isolated GitHub Pages indexes (`/android/simple/` and `/termux/simple/`) with `loguru` JSONL logs and standardized handoff reports for multi-session AI agents.

**Tech Stack:** Python 3.13/3.14, `uv`, `ruff`, `pytest`, `loguru`, `pyelftools`, `packaging`, `httpx`, `cibuildwheel` (v3.4+ / v4.x), `ghcr.io/termux/package-builder`, GitHub Actions, `actionlint`, `yamllint`, `zizmor`, `gh` CLI, OpenCode (`AGENTS.md`).

**Spec:** Conversation requirements (Stages 1–3 roadmap, Dec 2026); save companion design notes to `docs/superpowers/specs/2026-12-15-beets-android-wheels-spec.md` before execution.

## Scope Check
This effort spans two independent repositories/subsystems:
1. **Repo 1 (`beets-android-wheels` — covered by THIS plan):** Stage 1 (PEP 738 Android App wheels + dev/agent infrastructure) and Stage 2 (Termux Android 7–17 wheels across `arm`, `aarch64`, `x86_64`). Produces working, independently testable wheel indexes on GitHub Pages.
2. **Repo 2 (`beets-android` — separate future plan):** Stage 3 (Kotlin + Jetpack Compose Material 3 frontend + Chaquopy 17.2 + headless `beets_bridge`). Break into its own plan after Stage 1’s `/android/simple/` index is live and verified.

## Global Constraints
- Never fork, vendor, or patch upstream library source code inside this repository; always fetch official PyPI sdists at build time.
- Stage 1 (PEP 738 Android App wheels): `minSdk 24` (`android_24_*`), Python `3.13` and `3.14`, 64-bit ABIs `arm64_v8a` and `x86_64`, mandatory 16 KB ELF page alignment (`p_align >= 0x4000` / `16384`) on every compiled `.so`.
- Stage 2 (Termux wheels): Android 7–17 across `arm` (`armeabi-v7a`), `aarch64` (`arm64-v8a`), and `x86_64`, published strictly to `/termux/simple/` (never mixed with `/android/simple/`).
- Every Python script uses `loguru` with `diagnose=False` on all sinks so secrets (`GH_TOKEN`, `.env`) can never leak into tracebacks.
- Every GitHub Actions workflow declares top-level `permissions: { contents: read }`, uses `fail-fast: false` on package matrices, elevates permissions only on publish jobs, and passes `actionlint` and `yamllint`.
- Nested `AGENTS.md` files (following `agents.md` precedence) govern root, `scripts/`, and `.github/`; agents never push directly to `main` and always update `reports/latest-status.md` (<120 lines) after every task or failed run.
- Headless Colab environment installs only lightweight CLI/lint/test tools (`uv`, `ruff`, `pytest`, `actionlint`, `yamllint`, `shellcheck`, `gh`, `opencode`); Android NDK, Rust, and Docker run strictly on GitHub Actions runners.

## Review Focus
1. **4 KB-aligned `.so` inside a Rust Android wheel (`jellyfish`):** `cibuildwheel` Rust Android builds can produce `p_align == 0x1000` (`4096`) unless `-C link-arg=-Wl,-z,max-page-size=16384` is applied; `verify_wheel.py` must fail with the exact `.so` member name and alignment hex value when `p_align < 0x4000` (pinned in Task 4).
2. **Upstream package starts shipping official Android wheels on PyPI:** `check_pypi_updates.py` must inspect PyPI’s release `urls` for an `android_24_arm64_v8a` wheel and flag `upstream_android_available=True` instead of proposing redundant builds (pinned in Task 6).
3. **Secret leakage in `loguru` tracebacks:** An uncaught exception in a function holding a local secret variable (e.g., `gh_token`) must never emit the secret value to `stderr` or `reports/run.jsonl` (pinned in Task 2).
4. **Corrupted or tampered PyPI sdist download:** `fetch_sdist.py` must compare downloaded bytes against PyPI’s `digests.sha256`, raise `ValueError` on mismatch, and delete any partial file before returning (pinned in Task 3).
5. **PEP 503 name normalization and empty wheel directories:** Package names with mixed case, underscores, or dots (`PyYAML`, `charset_normalizer`) must normalize to lowercase hyphenated directories (`pyyaml`, `charset-normalizer`) with sorted `#sha256=` links, and an empty `wheels_dir` must still emit a valid empty `index.html` without crashing (pinned in Task 5).

---

## File Structure

```text
beets-android-wheels/
├── AGENTS.md                         # Global AI-agent rules, security boundaries, handoff report template
├── pyproject.toml                    # uv/Python project metadata, ruff & pytest config, script deps
├── packages.toml                     # Declarative plug-in/plug-out library manifest
├── colab/
│   └── bootstrap.sh                  # 20-second headless Colab setup (uv, gh, actionlint, yamllint, opencode)
├── scripts/
│   ├── AGENTS.md                     # Scoped rules for Python scripts (loguru diagnose=False, ruff, pytest)
│   ├── __init__.py                   # Package marker for clean test imports
│   ├── manifest.py                   # Parses packages.toml and generates GitHub Actions matrix JSON
│   ├── logging_setup.py              # Configures loguru stderr + JSONL sinks with diagnose=False
│   ├── fetch_sdist.py                # Fetches official PyPI sdist tarball and verifies SHA-256
│   ├── verify_wheel.py               # Verifies PEP 425 wheel tags, 16 KB ELF alignment, & DT_NEEDED libs
│   ├── generate_pep503.py            # Generates static PEP 503 HTML index (/simple/) with SHA-256 fragments
│   ├── check_pypi_updates.py         # Queries PyPI JSON API for updates & official Android wheel availability
│   └── write_summary.py              # Writes $GITHUB_STEP_SUMMARY table + reports/latest-status.md (<120 lines)
├── tests/
│   ├── test_manifest.py
│   ├── test_logging_setup.py
│   ├── test_fetch_sdist.py
│   ├── test_verify_wheel.py
│   ├── test_generate_pep503.py
│   ├── test_check_pypi_updates.py
│   └── test_write_summary.py
├── reports/
│   └── .gitkeep                      # Output location for latest-status.md and CI JSONL logs
├── docs/
│   └── testing-on-phones.md          # Exact smoke-test commands for Android 7/11 v7a & Android 10/15/16 v8a
└── .github/
    ├── AGENTS.md                     # Scoped rules for YAML (actionlint, minimal permissions, fail-fast: false)
    ├── dependabot.yml                # Automated updates for GitHub Actions & Python dev tools
    └── workflows/
        ├── ci-lint.yml               # Runs actionlint, yamllint, shellcheck, ruff, pytest on every PR
        ├── build-android-app.yml     # Stage 1: cibuildwheel --platform android (arm64_v8a, x86_64)
        ├── build-termux.yml          # Stage 2: Termux Docker cross-build (arm, aarch64, x86_64)
        ├── auto-update-pypi.yml      # Weekly cron: bumps packages.toml via PR when PyPI updates
        └── publish-pages.yml         # Publishes verified wheels to GitHub Releases + GitHub Pages
```

---

### Task 1: Project Scaffolding, `packages.toml`, Nested `AGENTS.md`, & Manifest Parser

**Files:**
- Create: `pyproject.toml`
- Create: `packages.toml`
- Create: `AGENTS.md`
- Create: `scripts/AGENTS.md`
- Create: `.github/AGENTS.md`
- Create: `colab/bootstrap.sh`
- Create: `reports/.gitkeep`
- Create: `scripts/__init__.py`
- Create: `scripts/manifest.py`
- Test: `tests/test_manifest.py`

**Interfaces:**
- Consumes: Python 3.13+ stdlib `tomllib`, `dataclasses`, `pathlib.Path`, `json`
- Produces:
  - `VALID_TARGETS: frozenset[str] = frozenset({"android-app", "termux"})`
  - `@dataclass(frozen=True) class PackageSpec(name: str, version: str, targets: tuple[str, ...], rust: bool, build_requires: tuple[str, ...], import_test: str)`
  - `load_manifest(path: Path) -> list[PackageSpec]`
  - `build_matrix(specs: list[PackageSpec], target: str) -> list[dict[str, object]]`

- [x] **Step 1: Scaffold `pyproject.toml`, `packages.toml`, nested `AGENTS.md`, `colab/bootstrap.sh`, and `reports/.gitkeep`**
  - `pyproject.toml`: `requires-python = ">=3.13"`, dependencies `["loguru>=0.7", "pyelftools>=0.31", "packaging>=24.0", "httpx>=0.28"]`, dev dependencies `["pytest>=8.0", "ruff>=0.8"]`, `[tool.pytest.ini_options] pythonpath = ["."]`.
  - `packages.toml`: define `[packages.jellyfish]` (`version = "1.3.0"`, `targets = ["android-app", "termux"]`, `rust = true`, `build_requires = []`, `import_test = "import jellyfish; assert jellyfish.jaro_similarity('anri', 'anri') == 1.0"`) and `[packages.lap]` (`version = "0.5.14"`, `targets = ["android-app", "termux"]`, `rust = false`, `build_requires = ["numpy"]`, `import_test = "import lap, numpy as np; lap.lapjv(np.array([[1.0, 2.0], [2.0, 1.0]]))"`).
  - `AGENTS.md` (~40 lines): encode Global Constraints + mandatory 5-section `reports/latest-status.md` handoff template (<120 lines: Stage & Goal, State, Checks Run, Verbatim Failure Excerpt, Next Single Step).
  - `scripts/AGENTS.md` (~25 lines): `loguru` with `diagnose=False`, type annotations, `ruff check` + `pytest` required before commit.
  - `.github/AGENTS.md` (~25 lines): `permissions: { contents: read }`, `fail-fast: false`, `actionlint` + `yamllint` required before commit.
  - `colab/bootstrap.sh`: `set -euo pipefail`; installs `uv`, `gh`, `actionlint`, `yamllint`, `shellcheck`, runs `uv sync --extra dev`, checks `GH_TOKEN` env var without printing it.

- [x] **Step 2: Write the failing test in `tests/test_manifest.py`**
```python
from pathlib import Path
import pytest
from scripts.manifest import PackageSpec, build_matrix, load_manifest

def test_load_manifest_reads_repo_packages():
    specs = load_manifest(Path("packages.toml"))
    names = [s.name for s in specs]
    assert names == ["jellyfish", "lap"]
    assert specs[0].rust is True
    assert specs[1].build_requires == ("numpy",)

def test_load_manifest_rejects_unknown_target(tmp_path: Path):
    bad = tmp_path / "packages.toml"
    bad.write_text('[packages.foo]\nversion = "1.0"\ntargets = ["ios"]\nimport_test = "import foo"\n')
    with pytest.raises(ValueError, match="Unknown target"):
        load_manifest(bad)

def test_build_matrix_filters_by_target():
    specs = [
        PackageSpec("jellyfish", "1.3.0", ("android-app", "termux"), True, (), "import jellyfish"),
        PackageSpec("onlyapp", "1.0.0", ("android-app",), False, (), "import onlyapp"),
    ]
    rows = build_matrix(specs, "termux")
    assert len(rows) == 1
    assert rows[0]["name"] == "jellyfish"
    assert rows[0]["version"] == "1.3.0"
    assert rows[0]["rust"] is True
```

- [x] **Step 3: Run test to verify it fails**
Run: `uv run pytest tests/test_manifest.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.manifest'`

- [x] **Step 4: Implement `scripts/manifest.py`**
Implement `VALID_TARGETS`, `PackageSpec`, `load_manifest(path: Path) -> list[PackageSpec]` (validating non-empty `version`, `import_test`, and all targets in `VALID_TARGETS`), `build_matrix(specs: list[PackageSpec], target: str) -> list[dict[str, object]]`, plus a `if __name__ == "__main__":` CLI printing `json.dumps({"include": build_matrix(...)})` for `--manifest` and `--target` (consumed directly by GitHub Actions matrix setup steps).

- [x] **Step 5: Run tests and linters to verify pass**
Run: `uv run pytest tests/test_manifest.py -v && uv run ruff check scripts/manifest.py tests/test_manifest.py && shellcheck colab/bootstrap.sh`
Expected: PASS (3 passed, 0 lint warnings)

- [x] **Step 6: Commit**
```bash
git add pyproject.toml packages.toml AGENTS.md scripts/ .github/AGENTS.md colab/bootstrap.sh reports/.gitkeep tests/test_manifest.py
git commit -m "scaffold repo structure, nested AGENTS.md, and manifest parser"
```

---

### Task 2: Secret-Safe `loguru` Logging Setup (`scripts/logging_setup.py`)

**Files:**
- Create: `scripts/logging_setup.py`
- Test: `tests/test_logging_setup.py`

**Interfaces:**
- Consumes: `loguru.logger`
- Produces: `configure_logging(jsonl_path: Path | None = None, level: str = "INFO") -> None`

- [x] **Step 1: Write the failing test in `tests/test_logging_setup.py` (pins Review Focus #3)**
```python
import json
from pathlib import Path
from loguru import logger
from scripts.logging_setup import configure_logging

def test_configure_logging_writes_valid_jsonl_and_hides_local_secrets(tmp_path: Path, capsys):
    jsonl = tmp_path / "run.jsonl"
    configure_logging(jsonl_path=jsonl, level="INFO")
    sentinel = "ghp_SUPER_SECRET_SENTINEL_99999"

    def explode():
        gh_token = sentinel  # noqa: F841
        raise RuntimeError("boom")

    try:
        explode()
    except RuntimeError:
        logger.exception("operation failed")

    err_output = capsys.readouterr().err
    raw_jsonl = jsonl.read_text(encoding="utf-8")
    assert sentinel not in err_output
    assert sentinel not in raw_jsonl
    records = [json.loads(line) for line in raw_jsonl.strip().splitlines()]
    assert any(r["record"]["message"] == "operation failed" for r in records)
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_logging_setup.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.logging_setup'`

- [x] **Step 3: Implement `configure_logging(jsonl_path: Path | None = None, level: str = "INFO") -> None` in `scripts/logging_setup.py`**
Call `logger.remove()`, add a `sys.stderr` sink with `backtrace=True, diagnose=False, level=level`, and when `jsonl_path` is provided create parent dirs and add a file sink with `serialize=True, backtrace=True, diagnose=False, level=level`.

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_logging_setup.py -v && uv run ruff check scripts/logging_setup.py tests/test_logging_setup.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/logging_setup.py tests/test_logging_setup.py
git commit -m "add secret-safe loguru logging with JSONL sink"
```

---

### Task 3: PyPI Source Tarball Fetcher with SHA-256 Verification (`scripts/fetch_sdist.py`)

**Files:**
- Create: `scripts/fetch_sdist.py`
- Test: `tests/test_fetch_sdist.py`

**Interfaces:**
- Consumes: `scripts.logging_setup.configure_logging`, `httpx`
- Produces: `fetch_sdist(name: str, version: str, dest_dir: Path, client: httpx.Client | None = None) -> Path`

- [x] **Step 1: Write the failing test in `tests/test_fetch_sdist.py` (pins Review Focus #4)**
```python
import hashlib
from pathlib import Path
import httpx
import pytest
from scripts.fetch_sdist import fetch_sdist

def _mock_client(payload: bytes, advertised_sha: str) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/json"):
            return httpx.Response(200, json={
                "urls": [{
                    "packagetype": "sdist",
                    "filename": "jellyfish-1.3.0.tar.gz",
                    "url": "https://files.example/jellyfish-1.3.0.tar.gz",
                    "digests": {"sha256": advertised_sha},
                }]
            })
        return httpx.Response(200, content=payload)
    return httpx.Client(transport=httpx.MockTransport(handler))

def test_fetch_sdist_downloads_and_verifies_sha256(tmp_path: Path):
    data = b"valid-sdist-bytes"
    sha = hashlib.sha256(data).hexdigest()
    out = fetch_sdist("jellyfish", "1.3.0", tmp_path, client=_mock_client(data, sha))
    assert out == tmp_path / "jellyfish-1.3.0.tar.gz"
    assert out.read_bytes() == data

def test_fetch_sdist_rejects_bad_sha256_and_cleans_up(tmp_path: Path):
    client = _mock_client(b"corrupted-bytes", "0" * 64)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        fetch_sdist("jellyfish", "1.3.0", tmp_path, client=client)
    assert list(tmp_path.iterdir()) == []
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_fetch_sdist.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.fetch_sdist'`

- [x] **Step 3: Implement `fetch_sdist(...)` in `scripts/fetch_sdist.py`**
Query `https://pypi.org/pypi/{name}/{version}/json`, select the entry with `packagetype == "sdist"`, stream download to a `.part` file inside `dest_dir`, verify `hashlib.sha256` against `digests["sha256"]`, unlink `.part` and raise `ValueError("SHA-256 mismatch ...")` on failure, otherwise atomically rename to `dest_dir / filename`. Add CLI (`--name`, `--version`, `--dest`, `--log-jsonl`).

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_fetch_sdist.py -v && uv run ruff check scripts/fetch_sdist.py tests/test_fetch_sdist.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/fetch_sdist.py tests/test_fetch_sdist.py
git commit -m "add PyPI sdist fetcher with strict SHA-256 verification"
```

---

### Task 4: Wheel Tag & 16 KB ELF Page-Alignment Verifier (`scripts/verify_wheel.py`)

**Files:**
- Create: `scripts/verify_wheel.py`
- Test: `tests/test_verify_wheel.py`

**Interfaces:**
- Consumes: `scripts.logging_setup.configure_logging`, `pyelftools.elf.elffile.ELFFile`, `packaging.utils.parse_wheel_filename`
- Produces:
  - `@dataclass(frozen=True) class WheelCheckResult(wheel: str, target: str, abis: tuple[str, ...], ok: bool, page_size_ok: bool, errors: tuple[str, ...])`
  - `verify_wheel(wheel_path: Path, expected_target: str) -> WheelCheckResult`
  - `cli(argv: list[str] | None = None) -> int`

- [x] **Step 1: Write the failing test in `tests/test_verify_wheel.py` (pins Review Focus #1)**
```python
import struct
import zipfile
from pathlib import Path
from scripts.verify_wheel import verify_wheel

def _make_minimal_elf64(p_align: int) -> bytes:
    # Minimal 64-bit little-endian ELF with one PT_LOAD program header (64B ehdr + 56B phdr)
    ehdr = struct.pack(
        "<16sHHIQQQIHHHHHH",
        b"\x7fELF\x02\x01\x01" + b"\x00" * 9,
        3, 183, 1, 0, 64, 0, 0, 64, 56, 1, 0, 0, 0,
    )
    phdr = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 120, 120, p_align)
    return ehdr + phdr

def _make_wheel(path: Path, so_bytes: bytes) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("jellyfish/_rustyfish.cpython-314-aarch64-linux-android.so", so_bytes)
    return path

def test_verify_wheel_passes_16kb_aligned_android_wheel(tmp_path: Path):
    whl = _make_wheel(tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl", _make_minimal_elf64(0x4000))
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is True
    assert res.page_size_ok is True
    assert res.errors == ()

def test_verify_wheel_fails_4kb_aligned_so_with_exact_member_and_hex(tmp_path: Path):
    whl = _make_wheel(tmp_path / "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl", _make_minimal_elf64(0x1000))
    res = verify_wheel(whl, expected_target="android-app")
    assert res.ok is False
    assert res.page_size_ok is False
    assert any("_rustyfish" in e and "0x1000" in e for e in res.errors)
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_verify_wheel.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.verify_wheel'`

- [x] **Step 3: Implement `verify_wheel.py`**
Parse filename via `parse_wheel_filename`; for `expected_target == "android-app"`, verify every platform tag starts with `android_24_` and ends with `arm64_v8a` or `x86_64`. Open the wheel with `zipfile.ZipFile`, inspect every `.so` member via `ELFFile(io.BytesIO(data))`, check all `PT_LOAD` segments have `p_align >= 0x4000` (16384) for 64-bit targets (`arm64_v8a`, `aarch64`, `x86_64`), and record exact error strings including member path and `hex(p_align)`. Add `cli()` supporting `--wheel`, `--target`, `--result-json` (writes `asdict(result)` JSON for Task 7), returning exit code `0` on `ok` and `1` on failure.

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_verify_wheel.py -v && uv run ruff check scripts/verify_wheel.py tests/test_verify_wheel.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/verify_wheel.py tests/test_verify_wheel.py
git commit -m "add PEP 425 wheel and 16KB ELF alignment verifier"
```

---

### Task 5: Static PEP 503 Simple Repository Index Generator (`scripts/generate_pep503.py`)

**Files:**
- Create: `scripts/generate_pep503.py`
- Test: `tests/test_generate_pep503.py`

**Interfaces:**
- Consumes: `scripts.logging_setup.configure_logging`, `packaging.utils.parse_wheel_filename`
- Produces:
  - `normalize_name(name: str) -> str`
  - `generate_index(wheels_dir: Path, output_dir: Path, base_url: str = "") -> Path`

- [x] **Step 1: Write the failing test in `tests/test_generate_pep503.py` (pins Review Focus #5)**
```python
import hashlib
from pathlib import Path
from scripts.generate_pep503 import generate_index, normalize_name

def test_normalize_name_follows_pep503():
    assert normalize_name("PyYAML") == "pyyaml"
    assert normalize_name("charset_normalizer") == "charset-normalizer"
    assert normalize_name("Foo.Bar__Baz") == "foo-bar-baz"

def test_generate_index_creates_normalized_dirs_with_sha256(tmp_path: Path):
    wdir = tmp_path / "wheels"
    odir = tmp_path / "simple"
    wdir.mkdir()
    whl = wdir / "charset_normalizer-3.5.3-cp314-cp314-android_24_arm64_v8a.whl"
    whl.write_bytes(b"wheel-content")
    sha = hashlib.sha256(b"wheel-content").hexdigest()

    root = generate_index(wdir, odir, base_url="https://github.com/u/r/releases/download/v1")
    assert 'href="charset-normalizer/"' in root.read_text(encoding="utf-8")
    pkg_html = (odir / "charset-normalizer" / "index.html").read_text(encoding="utf-8")
    assert f"https://github.com/u/r/releases/download/v1/{whl.name}#sha256={sha}" in pkg_html

def test_generate_index_handles_empty_wheel_dir(tmp_path: Path):
    wdir = tmp_path / "empty"
    odir = tmp_path / "simple"
    wdir.mkdir()
    root = generate_index(wdir, odir)
    assert root.exists()
    assert "<!DOCTYPE html>" in root.read_text(encoding="utf-8")
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_generate_pep503.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.generate_pep503'`

- [x] **Step 3: Implement `scripts/generate_pep503.py`**
Implement `normalize_name(name: str) -> str` using `re.sub(r"[-_.]+", "-", name).lower()`. In `generate_index()`, group sorted `*.whl` files by `normalize_name(parse_wheel_filename(p.name)[0])`, compute SHA-256 per file, emit PEP 503 HTML5 `index.html` at `output_dir / "index.html"` and `output_dir / pkg / "index.html"` (HTML-escaping names/URLs). Add CLI (`--wheels-dir`, `--output-dir`, `--base-url`).

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_generate_pep503.py -v && uv run ruff check scripts/generate_pep503.py tests/test_generate_pep503.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/generate_pep503.py tests/test_generate_pep503.py
git commit -m "add static PEP 503 index generator with SHA-256 hashes"
```

---

### Task 6: PyPI Update Checker & Official Android Wheel Detector (`scripts/check_pypi_updates.py`)

**Files:**
- Create: `scripts/check_pypi_updates.py`
- Test: `tests/test_check_pypi_updates.py`

**Interfaces:**
- Consumes: `scripts.manifest.load_manifest`, `scripts.logging_setup.configure_logging`, `packaging.version.Version`, `httpx`
- Produces:
  - `@dataclass(frozen=True) class UpdateCandidate(name: str, current_version: str, latest_version: str, upstream_android_available: bool)`
  - `check_updates(manifest_path: Path, client: httpx.Client | None = None) -> list[UpdateCandidate]`

- [x] **Step 1: Write the failing test in `tests/test_check_pypi_updates.py` (pins Review Focus #2)**
```python
from pathlib import Path
import httpx
from scripts.check_pypi_updates import check_updates

def _pypi_client(responses: dict[str, dict]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        pkg = request.url.path.split("/")[2]
        return httpx.Response(200, json=responses[pkg])
    return httpx.Client(transport=httpx.MockTransport(handler))

def test_check_updates_detects_new_version_and_upstream_android_wheels(tmp_path: Path):
    m = tmp_path / "packages.toml"
    m.write_text(
        '[packages.jellyfish]\nversion = "1.3.0"\ntargets = ["android-app"]\nimport_test = "import jellyfish"\n'
        '[packages.lap]\nversion = "0.5.14"\ntargets = ["android-app"]\nimport_test = "import lap"\n'
    )
    client = _pypi_client({
        "jellyfish": {
            "info": {"version": "1.4.0"},
            "urls": [{"packagetype": "sdist", "filename": "jellyfish-1.4.0.tar.gz"}],
        },
        "lap": {
            "info": {"version": "0.6.0"},
            "urls": [{"packagetype": "bdist_wheel", "filename": "lap-0.6.0-cp314-cp314-android_24_arm64_v8a.whl"}],
        },
    })
    updates = check_updates(m, client=client)
    by_name = {u.name: u for u in updates}
    assert by_name["jellyfish"].latest_version == "1.4.0"
    assert by_name["jellyfish"].upstream_android_available is False
    assert by_name["lap"].latest_version == "0.6.0"
    assert by_name["lap"].upstream_android_available is True
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_check_pypi_updates.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.check_pypi_updates'`

- [x] **Step 3: Implement `scripts/check_pypi_updates.py`**
Load manifest, query `https://pypi.org/pypi/{name}/json`, compare `Version(latest) > Version(spec.version)`, check whether any wheel filename in `urls` contains `android_` and `arm64_v8a`, and return `UpdateCandidate` entries. Add CLI (`--manifest`, `--apply` which updates `packages.toml` in-place ONLY for candidates where `upstream_android_available is False`, and logs a warning for candidates where PyPI now ships official Android wheels).

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_check_pypi_updates.py -v && uv run ruff check scripts/check_pypi_updates.py tests/test_check_pypi_updates.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/check_pypi_updates.py tests/test_check_pypi_updates.py
git commit -m "add PyPI update checker with official Android wheel detection"
```

---

### Task 7: GitHub Step Summary & Agent Handoff Report Writer (`scripts/write_summary.py`)

**Files:**
- Create: `scripts/write_summary.py`
- Test: `tests/test_write_summary.py`

**Interfaces:**
- Consumes: `WheelCheckResult` JSON files produced by `scripts/verify_wheel.py`
- Produces:
  - `render_summary(results: list[dict[str, object]], stage: str, run_id: str | None = None) -> str`
  - `write_summary(results_dir: Path, report_path: Path, stage: str, step_summary_path: Path | None = None) -> None`

- [x] **Step 1: Write the failing test in `tests/test_write_summary.py`**
```python
import json
from pathlib import Path
from scripts.write_summary import write_summary

def test_write_summary_outputs_table_and_stays_under_120_lines(tmp_path: Path):
    rdir = tmp_path / "results"
    rdir.mkdir()
    (rdir / "jellyfish.json").write_text(json.dumps({
        "wheel": "jellyfish-1.3.0-cp314-cp314-android_24_arm64_v8a.whl",
        "target": "android-app",
        "abis": ["android_24_arm64_v8a"],
        "ok": True,
        "page_size_ok": True,
        "errors": [],
    }))
    report = tmp_path / "latest-status.md"
    gh_sum = tmp_path / "gh_summary.md"

    write_summary(rdir, report, stage="Stage 1", step_summary_path=gh_sum)
    txt = report.read_text(encoding="utf-8")
    assert "jellyfish-1.3.0" in txt
    assert "PASS" in txt
    assert len(txt.splitlines()) <= 120
    assert gh_sum.read_text(encoding="utf-8") == txt
```

- [x] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_write_summary.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.write_summary'`

- [x] **Step 3: Implement `scripts/write_summary.py`**
Read all `*.json` files in `results_dir`, render a compact Markdown table (`Wheel | Target | Status | 16 KB | Errors`) plus a short failure section (truncating error details so total output stays <= 120 lines), write to `report_path`, and append to `step_summary_path` (defaulting to `Path(os.environ["GITHUB_STEP_SUMMARY"])` when set). Add CLI (`--results-dir`, `--report`, `--stage`).

- [x] **Step 4: Run test to verify it passes**
Run: `uv run pytest tests/test_write_summary.py -v && uv run ruff check scripts/write_summary.py tests/test_write_summary.py`
Expected: PASS

- [x] **Step 5: Commit**
```bash
git add scripts/write_summary.py tests/test_write_summary.py
git commit -m "add GitHub Step Summary and compact agent handoff report writer"
```

---

### Task 8: Stage 1 GitHub Actions Workflows & Dependabot (PEP 738 Android App Wheels)

**Files:**
- Create: `.github/dependabot.yml`
- Create: `.github/workflows/ci-lint.yml`
- Create: `.github/workflows/build-android-app.yml`
- Create: `.github/workflows/auto-update-pypi.yml`
- Create: `.github/workflows/publish-pages.yml`

**Interfaces:**
- Consumes: `scripts/manifest.py`, `scripts/fetch_sdist.py`, `scripts/verify_wheel.py`, `scripts/generate_pep503.py`, `scripts/check_pypi_updates.py`, `scripts/write_summary.py`
- Produces: Static PEP 503 wheel index at `https://<owner>.github.io/<repo>/android/simple/` + GitHub Release assets + automated weekly update PRs

- [x] **Step 1: Write `.github/dependabot.yml` and `.github/workflows/ci-lint.yml`**
  - `dependabot.yml`: weekly updates for `github-actions` and `pip` ecosystems.
  - `ci-lint.yml`: triggers on `pull_request` and `push` to `main`; `permissions: { contents: read }`; runs `actionlint`, `yamllint .github/workflows`, `shellcheck colab/bootstrap.sh`, `uv run ruff check .`, and `uv run pytest -v`.

- [x] **Step 2: Write `.github/workflows/build-android-app.yml`**
  - Triggers: `workflow_dispatch`, `pull_request` (paths: `packages.toml`, `scripts/**`, `.github/workflows/build-android-app.yml`), and `workflow_call`.
  - Top-level `permissions: { contents: read }`.
  - `prepare` job: runs `uv run python -m scripts.manifest --manifest packages.toml --target android-app` to output dynamic `matrix`.
  - `build` job (`needs: prepare`, `strategy.fail-fast: false`, `runs-on: ubuntu-latest`):
    - Fetches sdist via `scripts/fetch_sdist.py`, extracts it, installs Rust Android targets (`aarch64-linux-android`, `x86_64-linux-android`) when `matrix.rust == true`.
    - Sets `CIBW_PLATFORM=android`, `CIBW_ARCHS_ANDROID="arm64_v8a x86_64"`, `CIBW_BUILD="cp313-* cp314-*"`, `ANDROID_API_LEVEL=24`, `CIBW_TEST_COMMAND="${{ matrix.import_test }}"`, and `CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"` + `CARGO_TARGET_X86_64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"` (preventing `pypa/cibuildwheel#3098` 4 KB Rust binaries).
    - Runs `uvx cibuildwheel --output-dir wheelhouse <extracted_dir>` inside `::group::Building ${{ matrix.name }}` / `::endgroup::`.
    - Runs `scripts/verify_wheel.py --target android-app --result-json results/...` on every built `.whl`.
    - Runs `scripts/write_summary.py` (`if: always()`) and uploads `wheelhouse/*.whl`, `results/*.json`, and `reports/*` as artifacts (`if: always()`).

- [x] **Step 3: Write `.github/workflows/auto-update-pypi.yml` and `.github/workflows/publish-pages.yml`**
  - `auto-update-pypi.yml`: weekly cron (`0 6 * * 1`) + `workflow_dispatch`; runs `scripts/check_pypi_updates.py --manifest packages.toml --apply`; opens PR via `peter-evans/create-pull-request` with `permissions: { contents: write, pull-requests: write }`.
  - `publish-pages.yml`: `workflow_dispatch` + `push` on tags `v*`; calls `build-android-app.yml` (and later `build-termux.yml`), downloads wheel artifacts, creates/updates GitHub Release assets, runs `scripts/generate_pep503.py` for `/android/simple/`, and deploys via `actions/deploy-pages` (`permissions: { contents: write, pages: write, id-token: write }` on deploy job only).

- [x] **Step 4: Lint all YAML workflows locally before pushing**
Run: `actionlint && yamllint -d "{extends: relaxed, rules: {line-length: {max: 140}}}" .github/workflows && zizmor .github/workflows`
Expected: Exit code `0` with zero errors

- [x] **Step 5: Commit**
```bash
git add .github/
git commit -m "add Stage 1 PEP 738 Android wheel CI, auto-update, and Pages workflows"
```

---

### Task 9: Stage 2 Termux Wheel Workflow (`v7a`, `v8a`, `x86_64`) & 5-Phone Verification Guide

**Files:**
- Create: `.github/workflows/build-termux.yml`
- Modify: `.github/workflows/publish-pages.yml` (wire Stage 2 Termux artifacts into `/termux/simple/`)
- Create: `docs/testing-on-phones.md`

**Interfaces:**
- Consumes: `scripts/manifest.py`, `scripts/fetch_sdist.py`, `scripts/verify_wheel.py`, `scripts/generate_pep503.py`, `scripts/write_summary.py`
- Produces: Static Termux PEP 503 wheel index at `https://<owner>.github.io/<repo>/termux/simple/` supporting Android 7–17 across `arm` (`v7a`), `aarch64` (`v8a`), and `x86_64`

- [x] **Step 1: Write `.github/workflows/build-termux.yml`**
  - Triggers: `workflow_dispatch`, `pull_request` (paths: `packages.toml`, `scripts/**`, `.github/workflows/build-termux.yml`), and `workflow_call`.
  - Top-level `permissions: { contents: read }`.
  - `prepare` job: queries `scripts/manifest.py --target termux` and expands across Termux arches `["arm", "aarch64", "x86_64"]` with `fail-fast: false`.
  - `build` job (`runs-on: ubuntu-latest`): runs inside Termux’s official cross-build Docker environment (`ghcr.io/termux/package-builder` / `termux-user-repository/pypi-wheel-builder` pattern), builds the PyPI sdist wheel against Termux’s Python + NDK sysroot for each arch (`arm` = `v7a`, `aarch64` = `v8a`, `x86_64`), verifies with `scripts/verify_wheel.py --target termux`, writes summary, and uploads artifacts (`if: always()`).

- [x] **Step 2: Wire Termux artifacts into `.github/workflows/publish-pages.yml`**
  - Add `call-termux` job calling `./.github/workflows/build-termux.yml` alongside Stage 1, and run `scripts/generate_pep503.py` into `site/termux/simple/` so `/android/simple/` and `/termux/simple/` remain strictly separated under one GitHub Pages deployment.

- [x] **Step 3: Write `docs/testing-on-phones.md`**
  - Document exact binary-only smoke-test commands for all 5 physical phones:
    - **Termux (all 5 phones: Android 7 `v7a`, Android 11 `v7a`, Android 10 `v8a`, Android 15 `v8a`, Android 16 `v8a`):**
      `pip install --force-reinstall --only-binary=:all: --extra-index-url https://<owner>.github.io/beets-android-wheels/termux/simple/ jellyfish lap` followed by `python3 -c "<import_test>"`.
    - **Android App / PEP 738 (Android 10 `v8a`, Android 15 `v8a`, Android 16 `v8a`):** Chaquopy 17.2 Gradle `extraIndexUrl("https://<owner>.github.io/beets-android-wheels/android/simple/")` check + `os.sysconf("SC_PAGE_SIZE")` check confirming 16 KB load on Android 15/16.

- [x] **Step 4: Run full local verification suite**
Run: `uv run pytest -v && uv run ruff check . && actionlint && yamllint -d "{extends: relaxed, rules: {line-length: {max: 140}}}" .github/workflows && shellcheck colab/bootstrap.sh`
Expected: All tests pass, zero lint errors

- [x] **Step 5: Commit**
```bash
git add .github/workflows/build-termux.yml .github/workflows/publish-pages.yml docs/testing-on-phones.md
git commit -m "add Stage 2 Termux wheel workflow (v7a, v8a, x86_64) and phone test guide"
```

---

## Execution Handoff

Plan complete — save it to `docs/superpowers/plans/2026-12-15-beets-android-wheels-stage1-stage2.md`. Please review the plan. Which execution approach would you prefer?

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - One agent implements every task sequentially in a session, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

For this plan I recommend **Subagent-driven**, because Tasks 1–7 build tightly coupled interfaces (`PackageSpec`, `WheelCheckResult`, `UpdateCandidate`, PEP 503 layout) consumed directly by the GitHub Actions workflows in Tasks 8–9, and a missed ELF 16 KB alignment check or leaked secret in `loguru` would ship broken wheels or expose tokens on public CI logs. Does the plan capture what you want, and which approach should we use?
