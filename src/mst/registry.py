"""Name -> algorithm table used by run_algorithm.py and run_experiments.py.

Every algorithm must have the signature

    algorithm(n: int, edges: list[tuple[int, int, int]]) -> MSTResult

must not modify ``edges``, and must set ``MSTResult.connected`` to False (and
return a spanning forest) when the graph is disconnected.

Registered algorithms
---------------------
kruskal       src/mst/kruskal.py       Momena Akhtar
prim_heap     src/mst/prim_heap.py     Zayyan Ahmed
prim_matrix   src/mst/prim_matrix.py   Muhammad Muqtasid

The two Prim modules are looked up by file name below, so a new algorithm only
needs a module and an entry in ``_OPTIONAL``.
"""

from __future__ import annotations

import importlib
import importlib.util

from .kruskal import kruskal
from .timing import Algorithm

# Registration order = column order in output tables.
_OPTIONAL = (
    ("prim_heap", "prim_heap"),       # module, function -- Zayyan Ahmed
    ("prim_matrix", "prim_matrix"),   # module, function -- Muhammad Muqtasid
)

ALGORITHMS: dict[str, Algorithm] = {"kruskal": kruskal}

for _module, _func in _OPTIONAL:
    # find_spec only checks that the file exists; a genuine error inside a
    # teammate's module is NOT swallowed, it surfaces when it is imported.
    if importlib.util.find_spec(f"{__package__}.{_module}") is not None:
        ALGORITHMS[_func] = getattr(importlib.import_module(f"{__package__}.{_module}"), _func)


def get_algorithm(name: str) -> Algorithm:
    try:
        return ALGORITHMS[name]
    except KeyError:
        raise ValueError(f"unknown algorithm {name!r}; available: {', '.join(ALGORITHMS)}") from None
