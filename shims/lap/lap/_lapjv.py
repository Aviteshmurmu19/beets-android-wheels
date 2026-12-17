"""Pure-Python linear-assignment solver for the ``lap`` shim.

Original minimal implementation of the Hungarian shortest-augmenting-path
method (row/column potentials, ``O(n**3)`` on a square matrix).  Rectangular
problems are embedded in a square matrix with a large sentinel cost on every
dummy edge, so exactly ``min(n_rows, n_cols)`` real assignments stay
optimal while dummy matches are reported back as ``-1``.  Standard library
only; the cost matrix is duck-typed (nested sequences, or any object with a
``tolist()`` method such as the shim/real ``numpy`` arrays ``beets`` passes).
"""

from __future__ import annotations

import math
from typing import Any, Literal, overload

__all__ = ["lapjv"]

# Sentinel cost for dummy/forbidden edges in the padded square problem.  It
# dominates any cost ``beets`` produces (matching distances are small), which
# is what forces exactly ``min(n_rows, n_cols)`` real-real assignments.
_BIG_COST = 1e9

_Matrix = list[list[float]]


def _to_float_matrix(cost: Any) -> tuple[_Matrix, tuple[int, int]]:
    """Normalise *cost* to a rectangular float matrix plus its shape.

    The shape is reported alongside because ``tolist()`` cannot represent a
    trailing zero dimension (a ``(0, 3)`` array tolists to ``[]``); when the
    object exposes a consistent ``shape`` (shim/real ``numpy``), it wins for
    that dimension.
    """
    shape_hint = getattr(cost, "shape", None)
    raw = cost.tolist() if callable(getattr(cost, "tolist", None)) else cost
    if isinstance(raw, (str, bytes)):
        raise TypeError("cost must be a 2-dimensional sequence of numbers")
    try:
        rows = iter(raw)
    except TypeError as exc:
        raise TypeError(
            "cost must be a 2-dimensional sequence of numbers"
        ) from exc
    matrix: _Matrix = []
    n_cols: int | None = None
    for row in rows:
        if isinstance(row, (str, bytes)):
            raise TypeError("cost must be a 2-dimensional sequence of numbers")
        if callable(getattr(row, "tolist", None)):
            row = row.tolist()
        try:
            values = list(row)
        except TypeError as exc:
            raise TypeError(
                "cost must be a 2-dimensional sequence of numbers"
            ) from exc
        if n_cols is None:
            n_cols = len(values)
        elif len(values) != n_cols:
            raise ValueError("cost matrix is ragged: rows have different lengths")
        try:
            matrix.append([float(value) for value in values])
        except (TypeError, ValueError) as exc:
            raise TypeError("cost entries must be real numbers") from exc
    n_rows = len(matrix)
    n_cols = len(matrix[0]) if matrix else 0
    if isinstance(shape_hint, tuple) and len(shape_hint) == 2:
        hint_rows, hint_cols = shape_hint
        if (
            isinstance(hint_rows, int)
            and not isinstance(hint_rows, bool)
            and isinstance(hint_cols, int)
            and not isinstance(hint_cols, bool)
            and hint_rows == n_rows
            and hint_cols >= 0
            and (n_rows == 0 or hint_cols == n_cols)
        ):
            n_cols = hint_cols
    return matrix, (n_rows, n_cols)


def _solve_square(cost: _Matrix) -> list[int]:
    """Return ``col_of_row`` for a square *cost* matrix (Hungarian method)."""
    n = len(cost)
    if n == 0:
        return []
    # The potentials update below assumes non-negative entries.  Shifting
    # every entry by the same constant adds ``n * shift`` to every perfect
    # matching, so the optimum assignment is unchanged.
    smallest = min(min(row) for row in cost)
    if smallest < 0.0:
        shift = -smallest
        cost = [[value + shift for value in row] for row in cost]

    row_potential = [0.0] * (n + 1)
    col_potential = [0.0] * (n + 1)
    # match_row_for_col[j] is the row (1-indexed) matched to column j, or 0.
    match_row_for_col = [0] * (n + 1)
    predecessor = [0] * (n + 1)

    for row in range(1, n + 1):
        match_row_for_col[0] = row
        head = 0
        slack = [math.inf] * (n + 1)
        in_tree = [False] * (n + 1)
        while True:
            in_tree[head] = True
            current_row = match_row_for_col[head]
            costs_row = cost[current_row - 1]
            row_pot = row_potential[current_row]
            delta = math.inf
            next_col = -1
            for col in range(1, n + 1):
                if in_tree[col]:
                    continue
                reduced = costs_row[col - 1] - row_pot - col_potential[col]
                if reduced < slack[col]:
                    slack[col] = reduced
                    predecessor[col] = head
                if slack[col] < delta:
                    delta = slack[col]
                    next_col = col
            for col in range(n + 1):
                if in_tree[col]:
                    row_potential[match_row_for_col[col]] += delta
                    col_potential[col] -= delta
                else:
                    slack[col] -= delta
            head = next_col
            if match_row_for_col[head] == 0:
                break
        while head:
            previous = predecessor[head]
            match_row_for_col[head] = match_row_for_col[previous]
            head = previous

    col_of_row = [-1] * n
    for col in range(1, n + 1):
        matched_row = match_row_for_col[col]
        if matched_row:
            col_of_row[matched_row - 1] = col - 1
    return col_of_row


def _padded_square(matrix: _Matrix, n_rows: int, n_cols: int) -> _Matrix:
    size = max(n_rows, n_cols)
    square = [[_BIG_COST] * size for _ in range(size)]
    for i in range(n_rows):
        square[i][:n_cols] = matrix[i]
    return square


def _extended_square(
    matrix: _Matrix, n_rows: int, n_cols: int, cost_limit: float
) -> _Matrix:
    """Build the ``(n_rows + n_cols)`` squared expansion for a finite limit.

    Leaving a row (or column) unmatched costs ``cost_limit / 2`` via its own
    dummy partner; dummy-dummy matches are free and every other dummy edge is
    forbidden (sentinel cost).
    """
    size = n_rows + n_cols
    half_limit = cost_limit / 2.0
    square = [[_BIG_COST] * size for _ in range(size)]
    for i in range(n_rows):
        square[i][:n_cols] = matrix[i]
        square[i][n_cols + i] = half_limit
    for j in range(n_cols):
        square[n_rows + j][j] = half_limit
    for i in range(n_rows, size):
        for j in range(n_cols, size):
            square[i][j] = 0.0
    return square


@overload
def lapjv(
    cost: Any,
    extend_cost: bool = False,
    cost_limit: float = math.inf,
    return_cost: Literal[True] = True,
) -> tuple[float, list[int], list[int]]: ...


@overload
def lapjv(
    cost: Any,
    extend_cost: bool = False,
    cost_limit: float = math.inf,
    return_cost: Literal[False] = False,
) -> tuple[list[int], list[int]]: ...


def lapjv(
    cost: Any,
    extend_cost: bool = False,
    cost_limit: float = math.inf,
    return_cost: bool = True,
) -> tuple[float, list[int], list[int]] | tuple[list[int], list[int]]:
    """Solve the linear assignment problem for *cost*.

    Returns ``(total_cost, x, y)`` (or ``(x, y)`` when *return_cost* is
    false), where ``x[i]`` is the column assigned to row ``i`` and ``y[j]``
    the row assigned to column ``j``; unassigned rows/columns are ``-1``.
    The total is summed strictly over real assigned pairs.
    """
    matrix, (n_rows, n_cols) = _to_float_matrix(cost)

    if cost_limit == math.inf and not extend_cost and n_rows != n_cols:
        raise ValueError(
            "cost matrix must be square when extend_cost=False and "
            f"cost_limit is infinite, got shape {n_rows}x{n_cols}"
        )

    x = [-1] * n_rows
    y = [-1] * n_cols
    total = 0.0
    if n_rows and n_cols:
        if math.isfinite(cost_limit):
            square = _extended_square(matrix, n_rows, n_cols, cost_limit)
        else:
            square = _padded_square(matrix, n_rows, n_cols)
        col_of_row = _solve_square(square)
        for i in range(n_rows):
            j = col_of_row[i]
            if 0 <= j < n_cols:
                x[i] = j
                y[j] = i
        total = math.fsum(
            matrix[i][x[i]] for i in range(n_rows) if x[i] != -1
        )

    if return_cost:
        return (total, x, y)
    return (x, y)
