"""Minimal pure-Python ``lap`` shim (original implementation).

Exposes ``lapjv``, the linear-assignment solver ``beets`` calls with
``extend_cost=True``.  Stdlib only; no compiled extensions.
"""

from ._lapjv import lapjv

__version__ = "0.99.0"

__all__ = ["__version__", "lapjv"]
