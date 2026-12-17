"""Kruskal's minimum spanning tree algorithm with a disjoint-set forest.

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.
Reference: CLRS 4th ed., Section 21.2 ("The algorithms of Kruskal and Prim").

Pseudocode (matches the implementation below line by line)
-----------------------------------------------------------
    KRUSKAL(n, E)
    1  if n == 1: return (empty tree, weight 0)
    2  L = E sorted by non-decreasing weight            # O(m log m)
    3  for each vertex v: MAKE-SET(v)                    # O(n)
    4  T = empty;  total = 0
    5  for each edge (u, v, w) in L, in order:           # at most m iterations
    6      ru = FIND(u);  rv = FIND(v)                   # amortised O(alpha(n)) each
    7      if ru != rv:                                  # u, v in different trees
    8          LINK(ru, rv)                              # union by rank, O(1)
    9          T = T + {(u, v, w)};  total = total + w
    10         if |T| == n - 1: break                    # tree complete, stop early
    11 return T, total, connected = (|T| == n - 1)

Loop invariant (lines 5-10): before each iteration, T is a subset of some
minimum spanning forest of G, and the disjoint sets are exactly the vertex sets
of the connected components of the forest (V, T). Each accepted edge is a
lightest edge crossing the cut (component of u, rest of V), so the cut property
keeps the invariant true. See docs/kruskal_analysis.md for the full argument.

Complexity of THIS implementation (n vertices, m edges)
-------------------------------------------------------
Time : O(m log m) = O(m log n)   (log m <= 2 log n because m <= n^2)
       - sorted(...)                Timsort, O(m log m) comparisons, dominates
       - DisjointSet(n)             O(n)
       - main loop                  <= m iterations, 2 finds + <= 1 link each,
                                    O(m alpha(n)) in total
Space: O(n + m)
       - sorted copy of the edges   Theta(m) references (Timsort also needs up
                                    to m/2 temporary slots)
       - parent and rank lists      Theta(n)
       - output list T              n - 1 edges
"""

from __future__ import annotations

from operator import itemgetter

from .disjoint_set import DisjointSet
from .graph import Edge, MSTResult

NAME = "kruskal"

_weight = itemgetter(2)


def kruskal(n: int, edges: list[Edge]) -> MSTResult:
    """Return a minimum spanning tree (or forest, if disconnected) of the graph.

    Parameters
    ----------
    n      number of vertices, labelled 0 .. n-1 (n >= 1)
    edges  list of (u, v, w) tuples; not modified. Parallel edges and
           self-loops are tolerated: a self-loop always has FIND(u) == FIND(v)
           and is rejected, and of two parallel edges the lighter is seen first.

    Ties between equal weights are broken by the position of the edge in the
    input list (Python's sort is stable), so the output is deterministic.
    """
    target = n - 1                                     # edges in a spanning tree
    if target <= 0:                                    # line 1: single vertex
        return MSTResult(NAME, n, [], 0, True, {"edges_scanned": 0, "finds": 0,
                                                 "find_steps": 0, "unions": 0})

    order = sorted(edges, key=_weight)                 # line 2: O(m log m)
    ds = DisjointSet(n)                                # line 3: n x MAKE-SET
    find, link = ds.find, ds.link                      # bind once (avoids attribute lookups)

    tree: list[Edge] = []                              # line 4
    total = 0
    scanned = 0

    for edge in order:                                 # line 5
        scanned += 1
        u, v, w = edge
        ru = find(u)                                   # line 6
        rv = find(v)
        if ru != rv:                                   # line 7: no cycle is created
            link(ru, rv)                               # line 8
            tree.append(edge)                          # line 9
            total += w
            if len(tree) == target:                    # line 10: early exit
                break

    ops = {
        "edges_scanned": scanned,          # loop iterations actually executed
        "finds": 2 * scanned,              # FIND calls
        "find_steps": ds.find_steps,       # parent pointers followed inside FIND
        "unions": len(tree),               # successful LINKs
    }
    return MSTResult(NAME, n, tree, total, len(tree) == target, ops)
