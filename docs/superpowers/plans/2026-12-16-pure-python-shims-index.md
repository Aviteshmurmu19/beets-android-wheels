<!-- Split from `Docs/Plan 02 (Draft Plans 1+2).md` (owner-private archive, gitignored) on 2026-12-16.
     That file contained two plans: this Plan 1 (shims index, this repo) and Stage 3A
     (`beets-android` Repo 2, deferred until this plan's /shims/simple/ index is live).
     Wording preserved verbatim; only this provenance note was added. -->

# Pure-Python Shims Index (`/shims/simple/`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a third, strictly isolated GitHub Pages PEP 503 wheel index (`/shims/simple/`) to `beets-android-wheels` publishing 5 pure-Python (`py3-none-any`, zero `.so`) wheels—original shims for `numpy 2.99.0`, `lap 0.99.0`, and `jellyfish 1.99.0` plus pure-Python builds of unmodified `PyYAML 6.0.5` and `langdetect 1.0.9`—so Stage 3 (`beets-android` Chaquopy 17.2 two-flavor APK) resolves `beets==2.15.0` on both `armeabi-v7a` (Python 3.11) and `arm64-v8a` (Python 3.13) with zero native wheel compilation.

**Architecture:** Three minimal, self-contained pure-Python shim packages live under `shims/{numpy,lap,jellyfish}/`, while `PyYAML` and `langdetect` are built cleanly from SHA-256-verified official PyPI sdists (`PYYAML_FORCE_LIBYAML=0`) via `scripts/build_shims.py`. A new reusable workflow `.github/workflows/build-shims.yml` builds, verifies zero `.so` files, tests both Chaquopy Android resolver targets (`android_24_armeabi_v7a` Py 3.11.14 and `android_24_arm64_v8a` Py 3.13), and runs an end-to-end zero-native `beets==2.15.0` smoke test before `publish-pages.yml` deploys `/shims/simple/` alongside the untouched `/android/simple/` and `/termux/simple/` indexes.

**Tech Stack:** Python 3.13/3.14 (host/CI), `uv`, `pytest`, `ruff`, `loguru`, `packaging`, `pyelftools`, `httpx`, `pip`, GitHub Actions, `actionlint`, `yamllint`, `shellcheck`.

**Spec:** Derived from `beets-android-prestage3-stresstest-report.md` (2026-12-16) and existing repo `Aviteshmurmu19/beets-android-wheels` (`main` @ `ac23145`, PRs #1–#27).

## Scope Check
- **In scope (this plan):** Plan 1 ONLY — adding `/shims/simple/` inside the existing `beets-android-wheels` repository so Stage 3 has a verified, zero-native PEP 503 index ready to consume.
- **Out of scope (deferred to separate plans):** Stage 3A (`beets-android` Kotlin + Chaquopy 17.2 Smoke APK + `beets_bridge`), Stage 3B (Material 3 UI), and physical testing on Phones 2–5 (postponed by owner; only Moto G4 Plus Android 7 `v7a` is free right now and already passed Stage 2 Termux).

## Global Constraints
- Never modify, fork, or patch upstream library source code (`beets`, `PyYAML`, `langdetect`); `PyYAML` and `langdetect` must be fetched from official PyPI sdists with SHA-256 verification via `scripts/fetch_sdist.py`.
- Strict index isolation: `/shims/simple/` must never be mixed into `/android/simple/` or `/termux/simple/`.
- Every wheel published to `/shims/simple/` MUST be `*-py3-none-any.whl` and contain **zero** native binary members (`.so`, `.pyd`, `.dylib`).
- Exact pinned versions: `numpy == 2.99.0`, `lap == 0.99.0`, `jellyfish == 1.99.0`, `PyYAML == 6.0.5`, `langdetect == 1.0.9`, validated against `beets == 2.15.0` (`Requires-Python >= 3.11.5`).
- All scripts use `scripts.logging_setup.configure_logging` (`loguru` with `diagnose=False`).
- Colab Drive-FUSE constraint: run all `uv` commands with `UV_CACHE_DIR=/tmp/opencode/uv-cache` and `UV_PROJECT_ENVIRONMENT=/tmp/opencode/beets-wheels-venv` (never create `.venv` on Drive FUSE), working from the local SSD clone (`/content/work/JustBeetIt`).
- Never push directly to `main`; every PR must pass the required `Lint and test` status check and stop for human merge; update `reports/latest-status.md` (<120 lines) on completion.
- Physical hardware scope: Phones 2–5 testing is postponed; document Moto G4 Plus (`Android 7`, `armeabi-v7a`) as the only active device for now.

## Review Focus
1. **Rectangular `lapjv(costs, extend_cost=True)` asymmetry (`rows > cols`, `rows << cols`, ties, negative/equal costs):** Naive zero-padding produces wrong assignments on rectangular matrices; `lap.lapjv` must pad cleanly for `extend_cost=True`, return `-1` for unassigned rows/cols, and achieve 0 optimal-cost mismatches against an exact oracle (pinned in Task 3).
2. **Myers bit-parallel `levenshtein_distance` on Unicode/CJK/emoji/empty/>64-char strings:** Character bitmasks must use a Python `dict[str, int]` keyed by Unicode character (never a 256-byte ASCII table) and leverage Python arbitrary-precision `int` so >64-char strings, CJK (`悲しみがとまらない`), emojis, and empty strings have 0 mismatches vs reference DP (pinned in Task 4).
3. **Accidental `.so` leak into `/shims/simple/` (e.g., `PyYAML` compiling `_yaml.cpython-*.so`):** `scripts/build_shims.py` must pass `PYYAML_FORCE_LIBYAML=0`, and `scripts/verify_wheel.py --target shims` must fail if any wheel is not `py3-none-any` or contains any `.so`/`.pyd`/`.dylib` member (pinned in Task 1 and Task 5).
4. **Silent `pip` fallback to native PyPI wheels during Chaquopy Android resolution:** CI must verify `pip download --only-binary=:all:` resolves `beets==2.15.0` using **only `py3-none-any` wheels for `numpy`, `lap`, `jellyfish`, `PyYAML`, `langdetect`** on both `android_24_armeabi_v7a` (`3.11.14`) and `android_24_arm64_v8a` (`3.13`) (pinned in Task 5 and Task 6).
5. **Minimal `numpy` shim interface gaps under `beets/autotag/match.py`:** `beets` calls `np.array(costs)` and iterates/indexes the `lap.lapjv` result; the `numpy` shim must cleanly support `.shape`, `.ndim`, `.size`, `__len__`, `__getitem__` (both `arr[i]` and `arr[i, j]`), `__iter__`, `.tolist()`, `np.asarray`, `np.empty`, and `np.inf` without `AttributeError`/`TypeError` (pinned in Task 2).

---

## File Structure

```text
beets-android-wheels/
├── AGENTS.md                           # Modify: document /shims/simple/ index & Moto G4-only phone policy
├── shims.toml                          # Create: declarative manifest for 3 local shims + 2 pure-sdist packages
├── shims/
│   ├── AGENTS.md                       # Create: scoped rules for pure-Python shims (0 .so, stdlib-only, parity tests)
│   ├── numpy/
│   │   ├── pyproject.toml              # Create: numpy 2.99.0 pure-Python wheel metadata (hatchling/setuptools)
│   │   └── numpy/__init__.py           # Create: minimal pure-Python ndarray + array/asarray/inf shim
│   ├── lap/
│   │   ├── pyproject.toml              # Create: lap 0.99.0 pure-Python wheel metadata
│   │   └── lap/
│   │       ├── __init__.py             # Create: exports lapjv & __version__
│   │       └── _lapjv.py               # Create: pure-Python O(n^3) Jonker-Volgenant/Hungarian solver
│   └── jellyfish/
│       ├── pyproject.toml              # Create: jellyfish 1.99.0 pure-Python wheel metadata
│       └── jellyfish/__init__.py       # Create: Myers bit-parallel levenshtein_distance + jaro/jaro_winkler
├── scripts/
│   ├── AGENTS.md                       # Modify: register build_shims.py & verify_wheel --target shims
│   ├── verify_wheel.py                 # Modify: add expected_target == "shims" (py3-none-any + 0 native libs)
│   └── build_shims.py                  # Create: builds 3 local shims + PyYAML/langdetect pure wheels + verifies all
├── tests/
│   ├── test_verify_wheel.py            # Modify: add shims target tests (passes py3-none-any, rejects .so / arch tag)
│   ├── test_shim_numpy.py              # Create: unit tests for shims/numpy
│   ├── test_shim_lap.py                # Create: parity + rectangular + 57x57 timing tests for shims/lap
│   ├── test_shim_jellyfish.py          # Create: Unicode/CJK/emoji/>64-char parity + 16,245-pair benchmark
│   └── test_build_shims.py             # Create: end-to-end local shim build + PEP 503 index + zero-so checks
├── docs/
│   └── testing-on-phones.md            # Modify: mark Phones 2–5 postponed; document /shims/simple/ Stage 3 usage
├── reports/
│   └── latest-status.md                # Modify: update post-merge handoff status (<120 lines)
├── README.md                           # Modify: document /shims/simple/ index & Chaquopy Gradle snippet
└── .github/
    └── workflows/
        ├── ci-lint.yml                 # Modify: include shims in ruff check
        ├── build-shims.yml             # Create: builds 5 pure wheels, runs both Chaquopy resolver gates + beets smoke test
        └── publish-pages.yml           # Modify: deploy /shims/simple/, add landing link, 3rd tag ZIP, live curl+sha256 verify
```

---

### Task 1: Shims Manifest (`shims.toml`), Nested `shims/AGENTS.md`, & `verify_wheel.py --target shims`

**Files:**
- Create: `shims.toml`
- Create: `shims/AGENTS.md`
- Modify: `AGENTS.md`
- Modify: `scripts/AGENTS.md`
- Modify: `scripts/verify_wheel.py`
- Test: `tests/test_verify_wheel.py`

**Interfaces:**
- Consumes: existing `scripts.verify_wheel.WheelCheckResult` and `verify_wheel(wheel_path: Path, expected_target: str) -> WheelCheckResult`
- Produces:
  - `verify_wheel(wheel_path: Path, expected_target: str) -> WheelCheckResult` supporting `expected_target == "shims"` (requires `py3-none-any` tag and zero `.so`/`.pyd`/`.dylib` members inside the wheel; sets `page_size_ok = True` because there are no ELF binaries)
  - `shims.toml` schema: `[local_shims.<name>]` (`version`, `path`) and `[pure_sdists.<name>]` (`version`, `env`)

- [ ] **Step 1: Create `shims.toml`, `shims/AGENTS.md`, and update root + `scripts/AGENTS.md`**
  - `shims.toml`:
    ```toml
    [local_shims.numpy]
    version = "2.99.0"
    path = "shims/numpy"

    [local_shims.lap]
    version = "0.99.0"
    path = "shims/lap"

    [local_shims.jellyfish]
    version = "1.99.0"
    path = "shims/jellyfish"

    [pure_sdists.PyYAML]
    version = "6.0.5"
    env = { PYYAML_FORCE_LIBYAML = "0" }

    [pure_sdists.langdetect]
    version = "1.0.9"
    env = {}
    ```
  - `shims/AGENTS.md` (~25 lines): shims must be stdlib-only pure Python (`py3-none-any`), zero compiled extensions, never fork upstream repositories, must pass `ruff check` and parity tests before commit.
  - Root `AGENTS.md`: add `/shims/simple/` as the third strictly isolated index alongside `/android/simple/` and `/termux/simple/`; note Phones 2–5 physical testing is postponed (Moto G4 Plus only).
  - `scripts/AGENTS.md`: document `--target shims` on `verify_wheel.py` and the upcoming `build_shims.py`.

- [ ] **Step 2: Write failing tests in `tests/test_verify_wheel.py` (pins Review Focus #3)**
```python
def test_verify_wheel_shims_passes_pure_py3_none_any(tmp_path: Path):
    whl = tmp_path / "lap-0.99.0-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("lap/__init__.py", "def lapjv(c): pass\n")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is True
    assert res.page_size_ok is True
    assert res.errors == ()

def test_verify_wheel_shims_rejects_any_so_member(tmp_path: Path):
    whl = tmp_path / "pyyaml-6.0.5-py3-none-any.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("yaml/__init__.py", "")
        zf.writestr("yaml/_yaml.cpython-313-x86_64-linux-gnu.so", b"\x7fELF")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is False
    assert any("_yaml" in e and ".so" in e for e in res.errors)

def test_verify_wheel_shims_rejects_platform_specific_tag(tmp_path: Path):
    whl = tmp_path / "pyyaml-6.0.5-cp313-cp313-linux_x86_64.whl"
    with zipfile.ZipFile(whl, "w") as zf:
        zf.writestr("yaml/__init__.py", "")
    res = verify_wheel(whl, expected_target="shims")
    assert res.ok is False
    assert any("py3-none-any" in e for e in res.errors)
```

- [ ] **Step 3: Run tests to verify they fail**
Run: `uv run pytest tests/test_verify_wheel.py -k shims -v`
Expected: FAIL (unknown/rejected target `"shims"`)

- [ ] **Step 4: Add `expected_target == "shims"` support to `scripts/verify_wheel.py`**
Update `verify_wheel()` and its CLI `--target` choices (`android-app`, `termux`, `shims`): for `"shims"`, require wheel tags to include `py3-none-any` (all tags have `abi == "none"` and `platform == "any"`), scan `zf.namelist()` and fail with exact member name if any member ends with `.so`, `.pyd`, or `.dylib`, and keep `page_size_ok = True` (no ELF checks required).

- [ ] **Step 5: Run full tests and ruff to verify pass**
Run: `uv run pytest tests/test_verify_wheel.py -v && uv run ruff check scripts tests`
Expected: PASS (all existing + 3 new tests green)

- [ ] **Step 6: Commit**
```bash
git add shims.toml shims/AGENTS.md AGENTS.md scripts/AGENTS.md scripts/verify_wheel.py tests/test_verify_wheel.py
git commit -m "add shims manifest, nested AGENTS.md, and verify_wheel shims target"
```

---

### Task 2: Pure-Python `numpy` Shim Package (`shims/numpy/`)

**Files:**
- Create: `shims/numpy/pyproject.toml`
- Create: `shims/numpy/numpy/__init__.py`
- Test: `tests/test_shim_numpy.py`

**Interfaces:**
- Consumes: Python stdlib only
- Produces (`shims/numpy/numpy/__init__.py`):
  - `__version__ = "2.99.0"`
  - `inf = float("inf")`, `nan = float("nan")`, `float64 = float`, `int64 = int`
  - `class ndarray`: properties `.shape: tuple[int, ...]`, `.ndim: int`, `.size: int`, `.dtype`; methods `__len__`, `__iter__`, `__getitem__(idx)` supporting both `arr[i]` and 2D tuple `arr[i, j]`, `__setitem__(idx, value)`, `tolist() -> list`, `copy() -> ndarray`
  - `array(obj, dtype=None) -> ndarray`, `asarray(obj, dtype=None) -> ndarray`, `empty(shape, dtype=float) -> ndarray`, `zeros(shape, dtype=float) -> ndarray`, `full(shape, fill_value, dtype=None) -> ndarray`

- [ ] **Step 1: Write failing tests in `tests/test_shim_numpy.py` (pins Review Focus #5)**
```python
import importlib.util
from pathlib import Path

def _load_shim_numpy():
    spec = importlib.util.spec_from_file_location("shim_numpy", Path("shims/numpy/numpy/__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def test_shim_numpy_2d_array_shape_indexing_and_tolist():
    np = _load_shim_numpy()
    assert np.__version__ == "2.99.0"
    a = np.array([[1.0, 2.5, 3.0], [4.0, 5.0, 6.5]])
    assert a.shape == (2, 3)
    assert a.ndim == 2
    assert a.size == 6
    assert a[1, 2] == 6.5
    assert a[0].tolist() == [1.0, 2.5, 3.0]
    assert a.tolist() == [[1.0, 2.5, 3.0], [4.0, 5.0, 6.5]]

def test_shim_numpy_1d_iteration_empty_and_inf():
    np = _load_shim_numpy()
    v = np.asarray([0, -1, 2])
    assert v.shape == (3,)
    assert v.ndim == 1
    assert list(v) == [0, -1, 2]
    assert v[1] == -1
    assert np.inf == float("inf")
    e = np.empty((0, 3))
    assert e.shape == (0, 3)
    assert e.size == 0
```

- [ ] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_shim_numpy.py -v`
Expected: FAIL with `FileNotFoundError`

- [ ] **Step 3: Create `shims/numpy/pyproject.toml` and implement `shims/numpy/numpy/__init__.py`**
  - `pyproject.toml`: PEP 621 project `name = "numpy"`, `version = "2.99.0"`, `requires-python = ">=3.11"`, `build-system` using `setuptools` (or `flit_core` — pick one consistent pure-Python backend across all 3 shims, e.g., `setuptools>=68`), zero runtime dependencies.
  - `numpy/__init__.py`: clean nested-list-backed `ndarray` implementing the exact `Produces` interface above, converting inputs recursively in `array()` so mutating the source list does not mutate the `ndarray`, and supporting both integer and `(row, col)` indexing plus slice indexing on 1D/2D arrays.

- [ ] **Step 4: Run tests and ruff to verify pass**
Run: `uv run pytest tests/test_shim_numpy.py -v && uv run ruff check shims/numpy tests/test_shim_numpy.py`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add shims/numpy tests/test_shim_numpy.py
git commit -m "add pure-Python numpy 2.99.0 shim package"
```

---

### Task 3: Pure-Python `lap` Shim Package (`shims/lap/`)

**Files:**
- Create: `shims/lap/pyproject.toml`
- Create: `shims/lap/lap/__init__.py`
- Create: `shims/lap/lap/_lapjv.py`
- Test: `tests/test_shim_lap.py`

**Interfaces:**
- Consumes: Python stdlib only (duck-types any 2D sequence or `ndarray` with `.tolist()` / nested indexing; must NOT crash if real `numpy` or shim `numpy` is passed)
- Produces (`shims/lap/lap/__init__.py` & `_lapjv.py`):
  - `__version__ = "0.99.0"`
  - `lapjv(cost, extend_cost: bool = False, cost_limit: float = math.inf, return_cost: bool = True) -> tuple[float, list[int], list[int]] | tuple[list[int], list[int]]`

- [ ] **Step 1: Write failing tests in `tests/test_shim_lap.py` (pins Review Focus #1)**
```python
import importlib.util
import itertools
import random
import time
from pathlib import Path

def _load_shim_lap():
    pkg_dir = Path("shims/lap")
    spec = importlib.util.spec_from_file_location("lap", pkg_dir / "lap/__init__.py", submodule_search_locations=[str(pkg_dir / "lap")])
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["lap"] = mod
    spec.loader.exec_module(mod)
    return mod

def _brute_force_min_cost(matrix: list[list[float]]) -> float:
    n_rows, n_cols = len(matrix), len(matrix[0])
    if n_rows <= n_cols:
        return min(sum(matrix[r][c] for r, c in enumerate(perm)) for perm in itertools.permutations(range(n_cols), n_rows))
    return min(sum(matrix[r][c] for c, r in enumerate(perm)) for perm in itertools.permutations(range(n_rows), n_cols))

def test_lapjv_rectangular_rows_gt_cols_and_rows_lt_cols():
    lap = _load_shim_lap()
    # 3 local tracks vs 2 release tracks (simulates Anri 悲しみがとまらない + extra track)
    costs_3x2 = [[0.01, 0.90], [0.95, 0.02], [0.85, 0.88]]
    total, x, y = lap.lapjv(costs_3x2, extend_cost=True)
    assert list(x) == [0, 1, -1]
    assert list(y) == [0, 1]
    assert abs(total - 0.03) < 1e-9

    # 2 local tracks vs 6 release tracks (simulates partial album tracks #1 and #4)
    costs_2x6 = [[0.9, 0.02, 0.8, 0.9, 0.9, 0.9], [0.9, 0.9, 0.8, 0.9, 0.05, 0.9]]
    total2, x2, y2 = lap.lapjv(costs_2x6, extend_cost=True)
    assert list(x2) == [1, 4]
    assert list(y2) == [-1, 0, -1, -1, 1, -1]
    assert abs(total2 - 0.07) < 1e-9

def test_lapjv_exact_optimum_against_brute_force_100_random_matrices():
    lap = _load_shim_lap()
    rng = random.Random(42)
    shapes = [(3, 3), (4, 4), (5, 3), (3, 5), (2, 6), (6, 2)]
    for _ in range(100):
        r, c = rng.choice(shapes)
        mat = [[round(rng.uniform(-2.0, 5.0), 3) for _ in range(c)] for _ in range(r)]
        total, x, y = lap.lapjv(mat, extend_cost=True)
        expected = _brute_force_min_cost(mat)
        assert abs(total - expected) < 1e-7
        assert sum(1 for v in x if v != -1) == min(r, c)
        assert sum(1 for v in y if v != -1) == min(r, c)

def test_lapjv_return_cost_false_and_57x57_performance():
    lap = _load_shim_lap()
    rng = random.Random(7)
    x, y = lap.lapjv([[1.0, 2.0], [2.0, 1.0]], return_cost=False)
    assert list(x) == [0, 1] and list(y) == [0, 1]
    mat57 = [[rng.random() for _ in range(57)] for _ in range(57)]
    t0 = time.perf_counter()
    total, x57, y57 = lap.lapjv(mat57, extend_cost=True)
    elapsed = time.perf_counter() - t0
    assert len(x57) == 57 and len(set(x57)) == 57
    assert elapsed < 0.5
```

- [ ] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_shim_lap.py -v`
Expected: FAIL with `FileNotFoundError`

- [ ] **Step 3: Create `shims/lap/pyproject.toml`, `shims/lap/lap/__init__.py`, and `shims/lap/lap/_lapjv.py`**
  - `pyproject.toml`: `name = "lap"`, `version = "0.99.0"`, `requires-python = ">=3.11"`, zero runtime dependencies.
  - `_lapjv.py`: implement the standard O(n³) Hungarian shortest-augmenting-path algorithm (1-indexed potentials `u`, `v`, matching `p`, path `way`) on a padded `n × n` matrix where `n = max(n_rows, n_cols)`:
    - Reject non-square matrices with `ValueError` when `extend_cost=False` and `cost_limit == math.inf`.
    - When `extend_cost=True` and `n_rows != n_cols`, pad dummy rows/cols with a constant shift `pad = 0.0` (valid for rectangular minimum-weight matching of size `min(n_rows, n_cols)` because every real row/col matches `min(r, c)` real pairs and all remaining `|r - c|` rows/cols match dummy entries at identical cost `0.0`—verify: if `cost_limit < math.inf`, use `(n_rows + n_cols)` expansion with `cost_limit / 2.0` on dummy edges).
    - Map any assignment pointing to a dummy index (`>= n_cols` for `x`, `>= n_rows` for `y`) to `-1`, and compute `total_cost` strictly over real assigned pairs `(i, x[i])` where `x[i] != -1`.
    - Return `(total_cost, x, y)` if `return_cost` else `(x, y)`.

- [ ] **Step 4: Run tests and ruff to verify pass**
Run: `uv run pytest tests/test_shim_lap.py -v && uv run ruff check shims/lap tests/test_shim_lap.py`
Expected: PASS (0 mismatches across 100 random shapes + 57×57 < 0.5s)

- [ ] **Step 5: Commit**
```bash
git add shims/lap tests/test_shim_lap.py
git commit -m "add pure-Python lap 0.99.0 Hungarian solver shim"
```

---

### Task 4: Pure-Python `jellyfish` Shim Package (`shims/jellyfish/`)

**Files:**
- Create: `shims/jellyfish/pyproject.toml`
- Create: `shims/jellyfish/jellyfish/__init__.py`
- Test: `tests/test_shim_jellyfish.py`

**Interfaces:**
- Consumes: Python stdlib only
- Produces (`shims/jellyfish/jellyfish/__init__.py`):
  - `__version__ = "1.99.0"`
  - `levenshtein_distance(s1: str, s2: str) -> int` (Myers bit-parallel algorithm with `s1 == s2` fast path)
  - `jaro_similarity(s1: str, s2: str) -> float`
  - `jaro_winkler_similarity(s1: str, s2: str, long_tolerance: bool = False) -> float`

- [ ] **Step 1: Write failing tests in `tests/test_shim_jellyfish.py` (pins Review Focus #2)**
```python
import importlib.util
import random
import time
from pathlib import Path

def _load_shim_jellyfish():
    spec = importlib.util.spec_from_file_location("shim_jellyfish", Path("shims/jellyfish/jellyfish/__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def _ref_dp_levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]

def test_levenshtein_unicode_cjk_emoji_empty_and_over_64_chars():
    jf = _load_shim_jellyfish()
    cases = [
        ("", ""),
        ("", "abc"),
        ("abc", ""),
        ("悲しみがとまらない", "悲しみがとまらない"),
        ("悲しみがとまらない", "悲しみが止まらない"),
        ("🎵 16 BEAT (1985)", "🎶 16(Sixteen)BEAT"),
        ("a" * 80 + "xyz", "a" * 80 + "x_z"),
        ("山下達郎 - " + "LOVE SPACE " * 10, "山下達郎 - " + "LOVE SPACY " * 10),
    ]
    for s1, s2 in cases:
        assert jf.levenshtein_distance(s1, s2) == _ref_dp_levenshtein(s1, s2)

def test_levenshtein_random_parity_200_pairs():
    jf = _load_shim_jellyfish()
    rng = random.Random(123)
    alphabet = "abcde0123 杏里悲し🎵"
    for _ in range(200):
        s1 = "".join(rng.choices(alphabet, k=rng.randint(0, 75)))
        s2 = "".join(rng.choices(alphabet, k=rng.randint(0, 75)))
        assert jf.levenshtein_distance(s1, s2) == _ref_dp_levenshtein(s1, s2)

def test_jaro_and_16245_comparison_benchmark():
    jf = _load_shim_jellyfish()
    assert jf.jaro_similarity("anri", "anri") == 1.0
    assert jf.jaro_winkler_similarity("anri", "anri") == 1.0
    assert 0.8 < jf.jaro_winkler_similarity("martha", "marhta") < 1.0
    a_list = [f"track title variant {i:02d}" for i in range(57)]
    b_list = [f"track title {j:02d}" for j in range(57)]
    t0 = time.perf_counter()
    for _ in range(5):
        for s1 in a_list:
            for s2 in b_list:
                jf.levenshtein_distance(s1, s2)
    assert (time.perf_counter() - t0) < 1.5
```

- [ ] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_shim_jellyfish.py -v`
Expected: FAIL with `FileNotFoundError`

- [ ] **Step 3: Create `shims/jellyfish/pyproject.toml` and implement `shims/jellyfish/jellyfish/__init__.py`**
  - `pyproject.toml`: `name = "jellyfish"`, `version = "1.99.0"`, `requires-python = ">=3.11"`, zero runtime dependencies.
  - `levenshtein_distance(s1: str, s2: str) -> int`: Myers' bit-parallel algorithm (guarantees `m = len(s1)` fits Python's arbitrary-precision `int`; build `peq: dict[str, int]` over `s1` characters; fast paths for `s1 == s2`, empty `s1`, empty `s2`):
    ```python
    def levenshtein_distance(s1: str, s2: str) -> int:
        if s1 == s2:
            return 0
        m, n = len(s1), len(s2)
        if m == 0:
            return n
        if n == 0:
            return m
        if m < n:
            s1, s2 = s2, s1
            m, n = n, m
        peq: dict[str, int] = {}
        for i, ch in enumerate(s1):
            peq[ch] = peq.get(ch, 0) | (1 << i)
        mask = (1 << m) - 1
        high_bit = 1 << (m - 1)
        pv = mask
        mv = 0
        score = m
        for ch in s2:
            eq = peq.get(ch, 0)
            xv = eq | mv
            xh = (((eq & pv) + pv) ^ pv) | eq
            ph = mv | (~(xh | pv) & mask)
            mh = pv & xh
            if ph & high_bit:
                score += 1
            elif mh & high_bit:
                score -= 1
            ph = ((ph << 1) | 1) & mask
            mh = (mh << 1) & mask
            pv = mh | (~(xv | ph) & mask)
            mv = ph & xv
        return score
    ```
  - Also implement standard pure-Python `jaro_similarity` and `jaro_winkler_similarity`.

- [ ] **Step 4: Run tests and ruff to verify pass**
Run: `uv run pytest tests/test_shim_jellyfish.py -v && uv run ruff check shims/jellyfish tests/test_shim_jellyfish.py`
Expected: PASS (0 mismatches across CJK/emoji/>64 chars/200 random pairs + 16,245 benchmark < 1.5s)

- [ ] **Step 5: Commit**
```bash
git add shims/jellyfish tests/test_shim_jellyfish.py
git commit -m "add pure-Python jellyfish 1.99.0 shim with Myers bit-parallel Levenshtein"
```

---

### Task 5: Pure-Python Wheel Builder Script (`scripts/build_shims.py`)

**Files:**
- Create: `scripts/build_shims.py`
- Test: `tests/test_build_shims.py`

**Interfaces:**
- Consumes:
  - `scripts.logging_setup.configure_logging`
  - `scripts.fetch_sdist.fetch_sdist`
  - `scripts.verify_wheel.verify_wheel`
  - `scripts.generate_pep503.generate_index`
- Produces (`scripts/build_shims.py`):
  - `build_local_shim(pkg_dir: Path, out_dir: Path) -> Path`
  - `build_pure_sdist_wheel(name: str, version: str, out_dir: Path, env_overrides: dict[str, str], work_dir: Path) -> Path`
  - `build_all_shims(manifest_path: Path, out_dir: Path, results_dir: Path | None = None, include_sdists: bool = True) -> list[Path]`
  - CLI (`python -m scripts.build_shims --manifest shims.toml --out-dir shims-wheels --results-dir shims-results [--local-only] [--log-jsonl ...]`)

- [ ] **Step 1: Write failing tests in `tests/test_build_shims.py` (pins Review Focus #3 & #4 local index contract)**
```python
from pathlib import Path
from scripts.build_shims import build_all_shims
from scripts.generate_pep503 import generate_index
from scripts.verify_wheel import verify_wheel

def test_build_local_shims_produces_verified_zero_so_wheels_and_pep503(tmp_path: Path):
    out_dir = tmp_path / "wheels"
    res_dir = tmp_path / "results"
    built = build_all_shims(Path("shims.toml"), out_dir, results_dir=res_dir, include_sdists=False)
    names = sorted(p.name for p in built)
    assert names == [
        "jellyfish-1.99.0-py3-none-any.whl",
        "lap-0.99.0-py3-none-any.whl",
        "numpy-2.99.0-py3-none-any.whl",
    ]
    for whl in built:
        check = verify_wheel(whl, expected_target="shims")
        assert check.ok is True, check.errors
    assert len(list(res_dir.glob("*.json"))) == 3

    idx_root = generate_index(out_dir, tmp_path / "simple")
    html = idx_root.read_text(encoding="utf-8")
    assert 'href="jellyfish/"' in html
    assert 'href="lap/"' in html
    assert 'href="numpy/"' in html
```

- [ ] **Step 2: Run test to verify it fails**
Run: `uv run pytest tests/test_build_shims.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.build_shims'`

- [ ] **Step 3: Implement `scripts/build_shims.py`**
  - `build_local_shim(pkg_dir, out_dir)`: runs `uv build --wheel --out-dir <out_dir> <pkg_dir>` (or `sys.executable -m pip wheel --no-deps --wheel-dir <out_dir> <pkg_dir>`), returns the built `.whl`.
  - `build_pure_sdist_wheel(name, version, out_dir, env_overrides, work_dir)`: calls `fetch_sdist(name, version, work_dir)` (SHA-256 verified), extracts tarball, runs `pip wheel --no-deps --wheel-dir <out_dir> <extracted_dir>` with `os.environ | env_overrides` (ensuring `PYYAML_FORCE_LIBYAML=0` for `PyYAML`), and verifies the resulting `.whl` has `py3-none-any` tag and zero `.so` files.
  - `build_all_shims(...)`: reads `shims.toml` via `tomllib`, builds every `[local_shims.*]` (and every `[pure_sdists.*]` when `include_sdists=True`), runs `verify_wheel(whl, expected_target="shims")` on every wheel, writes per-wheel JSON to `results_dir` when supplied, and raises `RuntimeError` if any wheel fails verification.

- [ ] **Step 4: Run tests and ruff to verify pass**
Run: `uv run pytest tests/test_build_shims.py -v && uv run ruff check scripts shims tests`
Expected: PASS (3 local shim wheels built, verified zero `.so`, PEP 503 index generated)

- [ ] **Step 5: Commit**
```bash
git add scripts/build_shims.py tests/test_build_shims.py
git commit -m "add build_shims.py to build and verify pure-Python shim and sdist wheels"
```

---

### Task 6: CI Workflow (`build-shims.yml`) & `publish-pages.yml` Integration

**Files:**
- Create: `.github/workflows/build-shims.yml`
- Modify: `.github/workflows/ci-lint.yml`
- Modify: `.github/workflows/publish-pages.yml`

**Interfaces:**
- Consumes: `scripts/build_shims.py`, `scripts/verify_wheel.py`, `scripts/generate_pep503.py`, `scripts/write_summary.py`, existing `publish-pages.yml` layout (`site/<target>/simple/<pkg>/` with wheels copied beside `<pkg>/index.html` and post-deploy `curl` + `sha256sum` verification)
- Produces:
  - Reusable workflow `.github/workflows/build-shims.yml` exporting artifact `shims-wheels` (5 `py3-none-any` wheels)
  - Live PEP 503 index at `https://aviteshmurmu19.github.io/beets-android-wheels/shims/simple/` + link on `site/index.html` + `shims-wheels-${TAG}.zip` on tagged releases

- [ ] **Step 1: Update `.github/workflows/ci-lint.yml`**
Include `shims` in the ruff check command (`uv run ruff check scripts shims tests`) while keeping the job name verbatim **`Lint and test`** (required by `protect-main` ruleset!).

- [ ] **Step 2: Create `.github/workflows/build-shims.yml` (pins Review Focus #3 & #4 in CI)**
  - Triggers: `workflow_dispatch`, `pull_request` (paths: `shims/**`, `shims.toml`, `scripts/build_shims.py`, `scripts/verify_wheel.py`, `.github/workflows/build-shims.yml`), `workflow_call`.
  - Top-level `permissions: { contents: read }`.
  - Single `build-shims` job (`runs-on: ubuntu-latest`, Python 3.13 via `astral-sh/setup-uv`):
    1. Run `uv run python -m scripts.build_shims --manifest shims.toml --out-dir shims-wheels --results-dir shims-results --log-jsonl reports/shims-run.jsonl`.
    2. Generate a local test PEP 503 index at `/tmp/test-shims/simple` (copying all 5 `.whl` files beside their `<pkg>/index.html`).
    3. **Chaquopy Resolver Gate 1 (`legacyV7a`, Python 3.11.14, `android_24_armeabi_v7a`):** run `pip download --only-binary=:all: --platform android_24_armeabi_v7a --platform android_21_armeabi_v7a --python-version 3.11.14 --implementation cp --abi cp311 --extra-index-url file:///tmp/test-shims/simple --extra-index-url https://chaquo.com/pypi-13.1/ -d /tmp/dl-v7a beets==2.15.0` and assert all downloaded wheels in `/tmp/dl-v7a` are `*-py3-none-any.whl` (0 native wheels!).
    4. **Chaquopy Resolver Gate 2 (`modern`, Python 3.13, `android_24_arm64_v8a`):** run `pip download --only-binary=:all: --platform android_24_arm64_v8a --python-version 3.13 --implementation cp --abi cp313 --extra-index-url file:///tmp/test-shims/simple --extra-index-url https://chaquo.com/pypi-13.1/ -d /tmp/dl-v8a beets==2.15.0` and assert `numpy`, `lap`, `jellyfish`, `pyyaml` all resolved from the `py3-none-any` shims (zero native `numpy`/`lap`/`jellyfish`/`pyyaml` wheels!).
    5. **Zero-Native `beets==2.15.0` End-to-End Smoke Test:** create a fresh venv at `/tmp/smoke-venv`, install `beets==2.15.0` + `beets[fetchart,embedart]` deps from `--extra-index-url file:///tmp/test-shims/simple`, verify `beets` + `musicbrainz`/`fetchart`/`embedart`/`fromfilename` import cleanly, run `assign_items` on a 3×2 rectangular cost matrix and `string_dist("悲しみがとまらない", "悲しみが止まらない")`, and assert `numpy`/`lap`/`jellyfish`/`yaml` loaded from pure `.py` files (0 `.so`).
    6. Run `uv run python -m scripts.write_summary --results-dir shims-results --report reports/shims-status.md --stage "Shims" --fail-on-empty` (`if: always()`).
    7. Upload `shims-wheels` (`shims-wheels/*.whl`) and debug artifacts (`reports/*`, `shims-results/*.json`) with `if: always()`.

- [ ] **Step 3: Wire `build-shims.yml` into `.github/workflows/publish-pages.yml`**
  - Add `build-shims` caller job (`uses: ./.github/workflows/build-shims.yml`, NO `concurrency:` block in the reusable workflow to avoid the PR #17 concurrency collision!).
  - Update `publish` job: `needs: [build, build-termux, build-shims]` (fail-closed), download `shims-wheels`, add zero-`.whl` fail-closed guard for `shims-wheels`, copy wheels beside `site/shims/simple/<pkg>/index.html` using the exact same proven layout as `android` and `termux`, add the `/shims/simple/` link to `site/index.html`, create `shims-wheels-${TAG}.zip` on tagged releases alongside the existing two ZIPs, and extend the post-deploy live `curl` + `sha256sum` verification step to verify `/shims/simple/lap/` and `/shims/simple/jellyfish/` return HTTP 200 with exact SHA-256 match!

- [ ] **Step 4: Run all local YAML, shell, lint, and pytest gates**
Run: `actionlint && yamllint -d "{extends: relaxed, rules: {line-length: {max: 140}}}" .github/workflows && uv run ruff check scripts shims tests && uv run pytest -v`
Expected: Exit code `0` across all 4 tools

- [ ] **Step 5: Commit**
```bash
git add .github/workflows/ci-lint.yml .github/workflows/build-shims.yml .github/workflows/publish-pages.yml
git commit -m "add build-shims CI workflow with Chaquopy resolver gates and Pages publish"
```

---

### Task 7: Docs Update, Moto G4 Plus Status Policy, & Post-Deploy Handoff Report

**Files:**
- Modify: `README.md`
- Modify: `docs/testing-on-phones.md`
- Modify: `reports/latest-status.md`

**Interfaces:**
- Consumes: live Pages URLs (`/`, `/android/simple/`, `/termux/simple/`, `/shims/simple/`)
- Produces: up-to-date consumer documentation + <120-line handoff report for Stage 3A kickoff

- [ ] **Step 1: Update `README.md` and `docs/testing-on-phones.md`**
  - `README.md`: list all 3 isolated indexes (`/android/simple/`, `/termux/simple/`, `/shims/simple/`) and show the exact Chaquopy 17.2 Gradle `pip { options("--extra-index-url", "https://aviteshmurmu19.github.io/beets-android-wheels/shims/simple/"); install("beets==2.15.0") }` snippet.
  - `docs/testing-on-phones.md`: explicitly mark Phones 2–5 as **POSTPONED** (owner currently has only Phone 1 — Moto G4 Plus, Android 7 `v7a` — free, which already **PASS**ed Stage 2 Termux), and add a short optional `/shims/simple/` Moto G4 Plus Termux sanity check (`pip install --only-binary=:all: --extra-index-url .../shims/simple/ numpy lap jellyfish`).

- [ ] **Step 2: Update `reports/latest-status.md` (<120 lines, 5-section contract)**
  - Record exact branch/PR/commit, `build-shims.yml` CI verification (both Chaquopy resolver gates + zero-native `beets 2.15.0` smoke test), and after human merge + `publish-pages.yml` dispatch, record the live publish run ID and live `curl` + `sha256sum` proof for `/shims/simple/`.

- [ ] **Step 3: Run final local verification suite**
Run: `uv run pytest -v && uv run ruff check scripts shims tests && actionlint && yamllint -d "{extends: relaxed, rules: {line-length: {max: 140}}}" .github/workflows`
Expected: All tests pass, zero warnings/errors, `git grep` confirms zero secrets/IPs

- [ ] **Step 4: Commit & open PR**
```bash
git add README.md docs/testing-on-phones.md reports/latest-status.md
git commit -m "document /shims/simple/ index and postponed multi-phone testing status"
```
Stop at the PR merge gate for human approval. After merge, dispatch `publish-pages.yml` on `main`, confirm all 3 live indexes (`/android/simple/`, `/termux/simple/`, `/shims/simple/`) pass the post-deploy `curl` + `sha256sum` check, and report back so we can write the Stage 3A (`beets-android`) spec and plan.

---

## Execution Handoff

Plan complete — save it to `docs/superpowers/plans/2026-12-16-pure-python-shims-index.md` and hand it to your Colab OpenCode agent. Please review the plan. Which execution approach would you prefer OpenCode to use?

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - One agent implements every task sequentially in a session, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

For this plan I recommend **Subagent-driven** (running linearly on local SSD `/content/work/JustBeetIt` without Drive-FUSE worktrees), because Tasks 2–4 implement math-sensitive shims (`lapjv` rectangular padding, Myers bit-parallel Levenshtein) and Task 6 wires directly into live `publish-pages.yml` where a subtle mistake could break the existing `/android/simple/` or `/termux/simple/` indexes. Does the plan capture what you want, and which approach should we use?
