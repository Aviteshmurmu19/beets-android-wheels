import importlib.util
import math
from pathlib import Path

import pytest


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


def test_shim_numpy_constants_and_dtype():
    np = _load_shim_numpy()
    assert math.isnan(np.nan)
    assert np.float64 is float
    assert np.int64 is int
    assert np.array([1.0, 2.0]).dtype is float
    assert np.array([1, 2]).dtype is int
    assert np.array([[1.0, 2]]).dtype is float


def test_shim_numpy_array_copies_source():
    np = _load_shim_numpy()
    src = [[1.0, 2.0], [3.0, 4.0]]
    a = np.array(src)
    src[0][0] = 99.0
    src.append([5.0, 6.0])
    assert a.tolist() == [[1.0, 2.0], [3.0, 4.0]]
    # tolist() must also return an independent copy.
    out = a.tolist()
    out[0][0] = -1.0
    assert a[0, 0] == 1.0


def test_shim_numpy_copy_is_independent():
    np = _load_shim_numpy()
    a = np.array([[1, 2], [3, 4]])
    b = a.copy()
    b[0, 0] = 99
    assert a[0, 0] == 1


def test_shim_numpy_len_and_2d_iteration():
    np = _load_shim_numpy()
    a = np.array([[1.0, 2.5], [4.0, 5.0]])
    assert len(a) == 2
    rows = list(a)
    assert rows[0].tolist() == [1.0, 2.5]
    assert rows[1].tolist() == [4.0, 5.0]
    assert len(np.asarray([1, 2, 3])) == 3


def test_shim_numpy_negative_indexing_and_slices():
    np = _load_shim_numpy()
    a = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    assert a[-1, -1] == 6.0
    assert a[:, 0].tolist() == [1.0, 4.0]
    assert a[0, :].tolist() == [1.0, 2.0, 3.0]
    v = np.asarray([0, 1, 2, 3])
    assert v[1:3].tolist() == [1, 2]
    assert v[::-1].tolist() == [3, 2, 1, 0]


def test_shim_numpy_setitem():
    np = _load_shim_numpy()
    a = np.array([[1.0, 2.0], [3.0, 4.0]])
    a[0, 1] = 9.5
    a[1] = [7.0, 8.0]
    assert a.tolist() == [[1.0, 9.5], [7.0, 8.0]]
    v = np.asarray([0, 0, 0])
    v[1] = -1
    v[0:2] = [5, 6]
    assert v.tolist() == [5, 6, 0]


def test_shim_numpy_zeros_full_and_empty():
    np = _load_shim_numpy()
    z = np.zeros((2, 3))
    assert z.shape == (2, 3)
    assert z.tolist() == [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
    assert np.zeros(3).tolist() == [0.0, 0.0, 0.0]
    f = np.full((2, 2), 7, dtype=float)
    assert f.tolist() == [[7.0, 7.0], [7.0, 7.0]]
    assert f.dtype is float
    assert np.full(2, 5).tolist() == [5, 5]
    e = np.empty((2, 2))
    assert e.shape == (2, 2)
    assert e.size == 4


def test_shim_numpy_array_dtype_conversion_and_asarray_ndarray():
    np = _load_shim_numpy()
    a = np.array([1, 2, 3], dtype=float)
    assert a.tolist() == [1.0, 2.0, 3.0]
    assert a.dtype is float
    assert np.array([1.5, 2.5], dtype=int).tolist() == [1, 2]
    orig = np.array([[1.0, 2.0]])
    assert np.asarray(orig).tolist() == [[1.0, 2.0]]


def test_shim_numpy_scalar_array():
    np = _load_shim_numpy()
    s = np.array(5)
    assert s.shape == ()
    assert s.ndim == 0
    assert s.size == 1
    assert s.tolist() == 5
    assert s[()] == 5


def test_shim_numpy_array_preserves_zero_size_shape_and_dtype():
    np = _load_shim_numpy()
    a = np.array(np.empty((0, 3), dtype=int))
    assert a.shape == (0, 3)
    assert a.dtype is int
    b = np.array(np.zeros((2, 0), dtype=int))
    assert b.shape == (2, 0)
    assert b.dtype is int


def test_shim_numpy_array_preserves_shape_under_dtype_conversion():
    np = _load_shim_numpy()
    a = np.array(np.empty((0, 3)), dtype=float)
    assert a.shape == (0, 3)
    assert a.dtype is float


def test_shim_numpy_ragged_and_out_of_bounds_raise():
    np = _load_shim_numpy()
    with pytest.raises(ValueError):
        np.array([[1], [1, 2]])
    a = np.array([1, 2])
    with pytest.raises(IndexError):
        a[5]
