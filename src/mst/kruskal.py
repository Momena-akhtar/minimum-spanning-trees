"""Kruskal's minimum spanning tree algorithm with a disjoint-set forest.

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.
Reference: CLRS 4th ed., Section 21.2 ("The algorithms of Kruskal and Prim").

Pseudocode (matches the implementation below line by line)
-----------------------------------------------------------
    KRUSKAL(n, E)
    1  if n == 1: return (empty tree, weight 0)
    2  L = MERGE-SORT(E) by non-decreasing weight         # Theta(m log m), stable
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

Why a hand-written sort (proposal section 7: pure Python for all algorithms)
----------------------------------------------------------------------------
The built-in ``sorted()`` is CPython's Timsort, written in C. It is Kruskal's
dominant step, so using it would give Kruskal a constant-factor advantage that
matrix Prim and heap Prim do not get, and would hide the dense-graph result the
bounds predict. ``merge_sort_by_weight`` below is a bottom-up merge sort written
in Python: every comparison and every merge decision runs in the interpreter.
Only the final copy of a run's leftover tail uses list slicing, which moves
references without comparing anything and does not change the bound.

Complexity of THIS implementation (n vertices, m edges)
-------------------------------------------------------
Time : O(m log m) = O(m log n)   (log m <= 2 log n because m <= n^2)
       - merge_sort_by_weight       ceil(log2 m) merge passes of Theta(m) each,
                                    at most m*ceil(log2 m) comparisons; dominates
       - DisjointSet(n)             O(n)
       - main loop                  <= m iterations, 2 finds + <= 1 link each,
                                    O(m alpha(n)) in total
Space: Theta(n + m)
       - the two merge buffers      2m references (the sorted copy plus one
                                    scratch list of the same length)
       - parent and rank lists      Theta(n)
       - output list T              n - 1 edges
"""

from __future__ import annotations

from .disjoint_set import DisjointSet
from .graph import Edge, MSTResult

NAME = "kruskal"


def merge_sort_by_weight(edges: list[Edge]) -> tuple[list[Edge], int]:
    """Return (edges sorted by non-decreasing weight, number of weight comparisons).

    Bottom-up (iterative) merge sort: runs of width 1, 2, 4, ... are merged
    pairwise from one buffer into the other until a single run remains. No
    recursion, so there is no recursion-depth limit for large m.

    Stable: when two weights are equal the edge from the LEFT run is taken
    first, so equal-weight edges keep their input order and Kruskal's output is
    deterministic. ``edges`` itself is not modified.
    """
    src = list(edges)                    # Theta(m) copy: the input must stay untouched
    m = len(src)
    if m < 2:
        return src, 0
    dst: list[Edge] = [None] * m         # type: ignore[list-item]  # scratch buffer
    comparisons = 0
    width = 1
    while width < m:                     # ceil(log2 m) passes
        lo = 0
        while lo < m:                    # merge src[lo:mid] and src[mid:hi] into dst
            mid = lo + width
            if mid >= m:                 # lone run at the end: nothing to merge with
                dst[lo:m] = src[lo:m]
                break
            hi = mid + width
            if hi > m:
                hi = m
            i, j, k = lo, mid, lo
            wi = src[i][2]
            wj = src[j][2]
            while True:
                comparisons += 1
                if wj < wi:              # strictly smaller: right first (keeps stability)
                    dst[k] = src[j]
                    k += 1
                    j += 1
                    if j == hi:
                        dst[k:hi] = src[i:mid]
                        break
                    wj = src[j][2]
                else:
                    dst[k] = src[i]
                    k += 1
                    i += 1
                    if i == mid:
                        dst[k:hi] = src[j:hi]
                        break
                    wi = src[i][2]
            lo = hi
        src, dst = dst, src
        width *= 2
    return src, comparisons


def kruskal(n: int, edges: list[Edge]) -> MSTResult:
    """Return a minimum spanning tree (or forest, if disconnected) of the graph.

    Parameters
    ----------
    n      number of vertices, labelled 0 .. n-1 (n >= 1)
    edges  list of (u, v, w) tuples; not modified. Parallel edges and
           self-loops are tolerated: a self-loop always has FIND(u) == FIND(v)
           and is rejected, and of two parallel edges the lighter is seen first.

    Ties between equal weights are broken by the position of the edge in the
    input list (the merge sort is stable), so the output is deterministic.
    """
    target = n - 1                                     # edges in a spanning tree
    if target <= 0:                                    # line 1: single vertex
        return MSTResult(NAME, n, [], 0, True, {"sort_comparisons": 0, "edges_scanned": 0,
                                                 "finds": 0, "find_steps": 0, "unions": 0})

    order, comparisons = merge_sort_by_weight(edges)   # line 2: Theta(m log m)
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
        "sort_comparisons": comparisons,   # weight comparisons made by the merge sort
        "edges_scanned": scanned,          # loop iterations actually executed
        "finds": 2 * scanned,              # FIND calls
        "find_steps": ds.find_steps,       # parent pointers followed inside FIND
        "unions": len(tree),               # successful LINKs
    }
    return MSTResult(NAME, n, tree, total, len(tree) == target, ops)
