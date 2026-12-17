import importlib.util
import itertools
import random
import time
from pathlib import Path

import pytest


def _load_shim_lap():
    pkg_dir = Path("shims/lap")
    spec = importlib.util.spec_from_file_location("lap", pkg_dir / "lap/__init__.py", submodule_search_locations=[str(pkg_dir / "lap")])
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["lap"] = mod
    spec.loader.exec_module(mod)
    return mod

def _load_shim_numpy():
    spec = importlib.util.spec_from_file_location("shim_numpy", Path("shims/numpy/numpy/__init__.py"))
    mod = importlib.util.module_from_spec(spec)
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
    _total, x57, _y57 = lap.lapjv(mat57, extend_cost=True)
    elapsed = time.perf_counter() - t0
    assert len(x57) == 57 and len(set(x57)) == 57
    assert elapsed < 0.5


def test_lapjv_version_and_shim_ndarray_input():
    lap = _load_shim_lap()
    assert lap.__version__ == "0.99.0"
    np_shim = _load_shim_numpy()
    costs = np_shim.array([[0.01, 0.90], [0.95, 0.02]])
    total, x, y = lap.lapjv(costs, extend_cost=True)
    assert list(x) == [0, 1]
    assert list(y) == [0, 1]
    assert abs(total - 0.03) < 1e-9


def test_lapjv_zero_size_shim_ndarray_shapes():
    lap = _load_shim_lap()
    np_shim = _load_shim_numpy()
    total, x, y = lap.lapjv(np_shim.empty((0, 3)), extend_cost=True)
    assert total == 0.0
    assert list(x) == []
    assert list(y) == [-1, -1, -1]
    total, x, y = lap.lapjv(np_shim.empty((2, 0)), extend_cost=True)
    assert total == 0.0
    assert list(x) == [-1, -1]
    assert list(y) == []


def test_lapjv_non_square_without_extend_cost_raises():
    lap = _load_shim_lap()
    with pytest.raises(ValueError):
        lap.lapjv([[1.0, 2.0]], extend_cost=False)
