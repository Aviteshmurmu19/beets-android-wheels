"""Minimal pure-Python ``numpy`` shim (original implementation).

Supports only the small interface ``beets`` (via ``lap.lapjv``) needs:
nested-list-backed 1D/2D ``ndarray`` objects with ``shape``/``ndim``/
``size``/``dtype``, integer and slice indexing, iteration, ``tolist()``,
and the ``array``/``asarray``/``empty``/``zeros``/``full`` factories.
Stdlib only; no compiled extensions.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import product
from typing import Any

__version__ = "2.99.0"

inf = float("inf")
nan = float("nan")
float64 = float
int64 = int

__all__ = [
    "__version__",
    "array",
    "asarray",
    "empty",
    "float64",
    "full",
    "inf",
    "int64",
    "nan",
    "ndarray",
    "zeros",
]

_Scalar = int | float | bool
_Data = Any  # a scalar, or nested lists of scalars

_DTYPE_NAMES: dict[str, type] = {
    "bool": bool,
    "bool_": bool,
    "float": float,
    "float32": float,
    "float64": float,
    "int": int,
    "int32": int,
    "int64": int,
    "intp": int,
}


def _is_scalar(value: Any) -> bool:
    return isinstance(value, (int, float, bool))


def _normalize_dtype(dtype: Any) -> type | None:
    """Map a dtype argument to a builtin scalar type, or ``None``."""
    if dtype is None:
        return None
    if dtype is float or dtype is int or dtype is bool:
        return dtype
    if isinstance(dtype, str):
        dtype_type = _DTYPE_NAMES.get(dtype)
        if dtype_type is None:
            raise TypeError(f"unsupported dtype {dtype!r} for shim numpy")
        return dtype_type
    if isinstance(dtype, type):
        if issubclass(dtype, bool):
            return bool
        if issubclass(dtype, float):
            return float
        if issubclass(dtype, int):
            return int
    name = getattr(dtype, "name", None)
    if isinstance(name, str) and name in _DTYPE_NAMES:
        return _DTYPE_NAMES[name]
    raise TypeError(f"unsupported dtype {dtype!r} for shim numpy")


def _convert_scalar(value: _Scalar, dtype_type: type) -> _Scalar:
    if dtype_type is bool:
        return bool(value)
    if dtype_type is float:
        return float(value)
    if dtype_type is int:
        return int(value)
    return value


def _raw_copy(node: Any) -> _Data:
    """Deep-copy *node* into nested lists/scalars, rejecting other types."""
    if isinstance(node, ndarray):
        return _raw_copy(node._data)
    if isinstance(node, (list, tuple, range)):
        return [_raw_copy(item) for item in node]
    if _is_scalar(node):
        return node
    raise TypeError(
        f"unsupported type for shim numpy array: {type(node).__name__!r}"
    )


def _flatten(data: _Data, out: list[_Scalar] | None = None) -> list[_Scalar]:
    if out is None:
        out = []
    if isinstance(data, list):
        for item in data:
            _flatten(item, out)
    else:
        out.append(data)
    return out


def _infer_dtype(data: _Data) -> type:
    leaves = _flatten(data)
    if not leaves:
        return float
    if any(isinstance(leaf, float) for leaf in leaves):
        return float
    if all(isinstance(leaf, bool) for leaf in leaves):
        return bool
    return int


def _apply_dtype(data: _Data, dtype_type: type) -> _Data:
    if isinstance(data, list):
        return [_apply_dtype(item, dtype_type) for item in data]
    return _convert_scalar(data, dtype_type)


def _shape_of(data: _Data) -> tuple[int, ...]:
    if not isinstance(data, list):
        return ()
    if not data:
        return (0,)
    child_shape = _shape_of(data[0])
    for item in data[1:]:
        if _shape_of(item) != child_shape:
            raise ValueError(
                "setting an array element with a sequence: "
                "the requested array has an inhomogeneous shape "
                "(ragged nested sequence)"
            )
    return (len(data),) + child_shape


def _convert_data(obj: Any, dtype: Any) -> tuple[_Data, tuple[int, ...], type]:
    dtype_type = _normalize_dtype(dtype)
    source_shape = obj._shape if isinstance(obj, ndarray) else None
    if dtype_type is None and isinstance(obj, ndarray):
        dtype_type = obj._dtype
    raw = _raw_copy(obj)
    if dtype_type is None:
        dtype_type = _infer_dtype(raw)
    data = _apply_dtype(raw, dtype_type)
    shape = source_shape if source_shape is not None else _shape_of(data)
    return data, shape, dtype_type


def _normalize_shape(shape: Any) -> tuple[int, ...]:
    if isinstance(shape, bool):
        raise TypeError("shape must be an int or tuple of ints")
    if isinstance(shape, int):
        dims = (shape,)
    elif isinstance(shape, (list, tuple)):
        dims = tuple(shape)
    else:
        raise TypeError("shape must be an int or tuple of ints")
    for dim in dims:
        if isinstance(dim, bool) or not isinstance(dim, int):
            raise TypeError("shape must be an int or tuple of ints")
        if dim < 0:
            raise ValueError("negative dimensions are not allowed")
    return dims


def _filled_data(shape: tuple[int, ...], value: _Scalar) -> _Data:
    if not shape:
        return value
    if len(shape) == 1:
        return [value] * shape[0]
    return [_filled_data(shape[1:], value) for _ in range(shape[0])]


def _expand_ellipsis(
    idx: tuple[Any, ...], ndim: int
) -> tuple[Any, ...]:
    if Ellipsis not in idx:
        return idx
    if idx.count(Ellipsis) > 1:
        raise IndexError("an index can only have a single ellipsis ('...')")
    pos = idx.index(Ellipsis)
    remaining = ndim - (len(idx) - 1)
    pad = (slice(None),) * max(remaining, 0)
    return idx[:pos] + pad + idx[pos + 1 :]


def _check_int_index(value: Any, dim: int, axis: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise IndexError(
            "only integers, slices (`:`) and ellipsis (`...`) "
            "are supported"
        )
    normalized = value + dim if value < 0 else value
    if normalized < 0 or normalized >= dim:
        raise IndexError(
            f"index {value} is out of bounds for axis {axis} "
            f"with size {dim}"
        )
    return normalized


def _shape_after_indexing(
    shape: tuple[int, ...], idx: tuple[Any, ...]
) -> tuple[int, ...]:
    out: list[int] = []
    for axis, ix in enumerate(idx):
        dim = shape[axis]
        if isinstance(ix, slice):
            out.append(len(range(*ix.indices(dim))))
        else:
            _check_int_index(ix, dim, axis)
    out.extend(shape[len(idx) :])
    return tuple(out)


def _extract(data: _Data, shape: tuple[int, ...], idx: tuple[Any, ...]) -> _Data:
    if not idx or not shape:
        return data
    first, rest = idx[0], idx[1:]
    if isinstance(first, slice):
        sliced = data[first]
        return [_extract(item, shape[1:], rest) for item in sliced]
    position = _check_int_index(first, shape[0], 0)
    return _extract(data[position], shape[1:], rest)


class ndarray:
    """Nested-list-backed array supporting the shim's minimal interface.

    ``dtype`` is reported as a builtin type (``float``/``int``/``bool``),
    which compares equal to this module's ``float64``/``int64`` aliases
    exactly as a real numpy dtype compares equal to ``np.float64``.
    """

    __slots__ = ("_data", "_dtype", "_shape")

    def __init__(self, obj: Any, dtype: Any = None) -> None:
        data, shape, dtype_type = _convert_data(obj, dtype)
        self._data = data
        self._shape = shape
        self._dtype = dtype_type

    @classmethod
    def _wrap(
        cls, data: _Data, shape: tuple[int, ...], dtype_type: type
    ) -> ndarray:
        obj = object.__new__(cls)
        obj._data = data
        obj._shape = shape
        obj._dtype = dtype_type
        return obj

    @property
    def shape(self) -> tuple[int, ...]:
        return self._shape

    @property
    def ndim(self) -> int:
        return len(self._shape)

    @property
    def size(self) -> int:
        result = 1
        for dim in self._shape:
            result *= dim
        return result

    @property
    def dtype(self) -> type:
        return self._dtype

    def __len__(self) -> int:
        if self.ndim == 0:
            raise TypeError("len() of unsized object")
        return self._shape[0]

    def __iter__(self) -> Iterator[Any]:
        if self.ndim == 0:
            raise TypeError("iteration over a 0-d array")
        if self.ndim == 1:
            return iter(self._data)
        return (
            ndarray._wrap(sub, self._shape[1:], self._dtype)
            for sub in self._data
        )

    def __getitem__(self, idx: Any) -> Any:
        if self.ndim == 0:
            if idx == ():
                return self._data
            raise IndexError(
                "too many indices for array: array is 0-dimensional"
            )
        idx_tuple = idx if isinstance(idx, tuple) else (idx,)
        idx_tuple = _expand_ellipsis(idx_tuple, self.ndim)
        if len(idx_tuple) > self.ndim:
            raise IndexError(
                f"too many indices for array: array is {self.ndim}"
                f"-dimensional, but {len(idx_tuple)} were indexed"
            )
        result_shape = _shape_after_indexing(self._shape, idx_tuple)
        result = _extract(self._data, self._shape, idx_tuple)
        if result_shape == ():
            return result
        return ndarray._wrap(result, result_shape, self._dtype)

    def __setitem__(self, idx: Any, value: Any) -> None:
        if self.ndim == 0:
            if idx != ():
                raise IndexError(
                    "too many indices for array: array is 0-dimensional"
                )
            idx_tuple: tuple[Any, ...] = ()
        else:
            raw = idx if isinstance(idx, tuple) else (idx,)
            idx_tuple = _expand_ellipsis(raw, self.ndim)
            if len(idx_tuple) > self.ndim:
                raise IndexError(
                    f"too many indices for array: array is {self.ndim}"
                    f"-dimensional, but {len(idx_tuple)} were indexed"
                )
            idx_tuple = idx_tuple + (slice(None),) * (
                self.ndim - len(idx_tuple)
            )
        per_axis: list[list[int]] = []
        for axis, ix in enumerate(idx_tuple):
            dim = self._shape[axis]
            if isinstance(ix, slice):
                per_axis.append(list(range(*ix.indices(dim))))
            else:
                per_axis.append([_check_int_index(ix, dim, axis)])
        coords = list(product(*per_axis)) if per_axis else [()]
        if _is_scalar(value):
            converted = [_convert_scalar(value, self._dtype)] * len(coords)
        elif isinstance(value, ndarray):
            leaves = _flatten(value._data)
            converted = _broadcast(leaves, len(coords), self._dtype)
        elif isinstance(value, (list, tuple, range)):
            leaves = _flatten(_raw_copy(value))
            converted = _broadcast(leaves, len(coords), self._dtype)
        else:
            raise TypeError(
                f"unsupported assignment type: {type(value).__name__!r}"
            )
        if self.ndim == 0:
            self._data = converted[0]
            return
        for coord, leaf in zip(coords, converted, strict=True):
            node = self._data
            for position in coord[:-1]:
                node = node[position]
            node[coord[-1]] = leaf

    def tolist(self) -> Any:
        def deep_copy(node: _Data) -> Any:
            if isinstance(node, list):
                return [deep_copy(item) for item in node]
            return node

        return deep_copy(self._data)

    def copy(self) -> ndarray:
        return ndarray._wrap(self.tolist(), self._shape, self._dtype)

    def __repr__(self) -> str:
        if 0 in self._shape and self.ndim > 1:
            return (
                f"ndarray({self._data!r}, shape={self._shape!r}, "
                f"dtype={self._dtype.__name__})"
            )
        return f"ndarray({self._data!r}, dtype={self._dtype.__name__})"


def _broadcast(
    leaves: list[_Scalar], count: int, dtype_type: type
) -> list[_Scalar]:
    if len(leaves) == 1:
        leaves = leaves * count
    elif len(leaves) != count:
        raise ValueError(
            "could not broadcast input array into the selected shape"
        )
    return [_convert_scalar(leaf, dtype_type) for leaf in leaves]


def array(obj: Any, dtype: Any = None) -> ndarray:
    """Return an ``ndarray`` deep-copying and converting *obj*."""
    data, shape, dtype_type = _convert_data(obj, dtype)
    return ndarray._wrap(data, shape, dtype_type)


def asarray(obj: Any, dtype: Any = None) -> ndarray:
    """Return *obj* as an ``ndarray`` (no copy if already suitable)."""
    dtype_type = _normalize_dtype(dtype)
    if isinstance(obj, ndarray):
        if dtype_type is None or dtype_type is obj._dtype:
            return obj
        data = _apply_dtype(obj.tolist(), dtype_type)
        return ndarray._wrap(data, obj._shape, dtype_type)
    return array(obj, dtype=dtype_type)


def _filled(shape: Any, value: _Scalar, dtype: Any) -> ndarray:
    shape_tuple = _normalize_shape(shape)
    dtype_type = _normalize_dtype(dtype)
    if dtype_type is None:
        dtype_type = float
    converted = _convert_scalar(value, dtype_type)
    return ndarray._wrap(
        _filled_data(shape_tuple, converted), shape_tuple, dtype_type
    )


def empty(shape: Any, dtype: Any = float) -> ndarray:
    """Return an array of *shape* filled with (deterministic) zeros."""
    return _filled(shape, 0, dtype)


def zeros(shape: Any, dtype: Any = float) -> ndarray:
    """Return an array of *shape* filled with zeros."""
    return _filled(shape, 0, dtype)


def full(shape: Any, fill_value: Any, dtype: Any = None) -> ndarray:
    """Return an array of *shape* filled with *fill_value*."""
    if isinstance(fill_value, ndarray):
        leaves = _flatten(fill_value._data)
        if len(leaves) != 1:
            raise TypeError("fill_value must be a scalar for shim numpy")
        fill_value = leaves[0]
    elif isinstance(fill_value, (list, tuple, range)):
        leaves = _flatten(_raw_copy(fill_value))
        if len(leaves) != 1:
            raise TypeError("fill_value must be a scalar for shim numpy")
        fill_value = leaves[0]
    if not _is_scalar(fill_value):
        raise TypeError("fill_value must be a scalar for shim numpy")
    dtype_type = _normalize_dtype(dtype)
    if dtype_type is None:
        if isinstance(fill_value, bool):
            dtype_type = bool
        elif isinstance(fill_value, float):
            dtype_type = float
        else:
            dtype_type = int
    return _filled(shape, fill_value, dtype_type)
