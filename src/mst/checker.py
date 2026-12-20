"""Output checker: decides whether an MSTResult is a correct answer for its input.

Author: Zayyan Ahmed (458757) -- CS-251 DAA semester project, Topic T4, Group 07.

The checker does not run an MST algorithm, so it can judge any of them,
including the ones it is compared with. ``check_result`` returns a list of
problems; an empty list means the result is correct.

What is checked (proposal section 5)
------------------------------------
Structure, O(n + m) with a disjoint-set forest:
  1. ``result.n`` is the input's n, and every chosen edge is an input edge
     (an input edge listed k times may be chosen at most k times);
  2. the chosen edges contain no cycle;
  3. they span every component: both ends of every input edge end up in the
     same tree, so the forest has exactly as many trees as G has components
     (n - 1 edges and all vertices reached when G is connected);
  4. ``result.total_weight`` equals the sum of the chosen costs, and
     ``result.connected`` is true exactly when G is connected.
Optimality, O(n^2 + m) time and O(n + m) space (``optimality=True``):
  5. cycle-property certificate: for every input edge (u, v, w) that was not
     chosen, w >= the largest cost on the tree path from u to v.

Why test 5 proves minimality: a spanning forest T is minimum if and only if no
non-tree edge is cheaper than some tree edge on the cycle it closes. If some
non-tree edge were cheaper, swapping it in would give a lighter forest. For the
converse, see docs/prim_heap_analysis.md, section 4. Ties are allowed (>=):
with equal costs several different trees can all be minimum.
"""

from __future__ import annotations

import itertools
from collections import Counter

from .graph import Edge, MSTResult


def check_result(n: int, edges: list[Edge], result: MSTResult, optimality: bool = True) -> list[str]:
    """Return every problem found with ``result`` as an answer for (n, edges)."""
    problems: list[str] = []
    tree = result.edges

    # 1. Right graph, and every chosen edge is an input edge.
    if result.n != n:
        problems.append(f"result.n = {result.n}, but the input has n = {n}")
        return problems
    available = Counter(edges)
    used = Counter(tree)
    for e, k in used.items():
        if k > available[e]:
            problems.append(f"edge {e} is not in the input" if available[e] == 0
                            else f"edge {e} is used {k} times but appears {available[e]} times")
    if problems:
        return problems

    # 2. No cycle: join the tree edges one at a time.
    t_parent = list(range(n))
    for u, v, _ in tree:
        ru, rv = _find(t_parent, u), _find(t_parent, v)
        if ru == rv:
            problems.append(f"edge ({u}, {v}) closes a cycle")
        else:
            t_parent[ru] = rv

    # 3. Spanning: no input edge may join two different trees of the forest.
    g_parent = list(range(n))
    for u, v, _ in edges:
        ru, rv = _find(g_parent, u), _find(g_parent, v)
        if ru != rv:
            g_parent[ru] = rv
    g_components = sum(1 for x in range(n) if _find(g_parent, x) == x)
    t_components = sum(1 for x in range(n) if _find(t_parent, x) == x)
    if not problems and t_components != g_components:
        problems.append(f"the edges form {t_components} trees, but the graph has "
                        f"{g_components} component(s): not every vertex is reached")

    # 4. Reported total and connectivity flag.
    actual = sum(w for _, _, w in tree)
    if result.total_weight != actual:
        problems.append(f"total_weight = {result.total_weight}, but the chosen costs sum to {actual}")
    if result.connected != (g_components == 1):
        problems.append(f"connected = {result.connected}, but the graph has {g_components} component(s)")

    # 5. Optimality, only meaningful once the structure is right.
    if optimality and not problems:
        problems.extend(_cycle_property_violations(n, edges, tree))
    return problems


def _find(parent: list[int], x: int) -> int:
    """Root of x's set, with path halving."""
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def _cycle_property_violations(n: int, edges: list[Edge], tree: list[Edge]) -> list[str]:
    """Non-tree edges cheaper than the costliest edge on their tree path.

    For each source u, one traversal of u's tree computes heaviest[x], the
    largest cost on the tree path from u to x. That is O(n) per source and
    O(n^2) in total, and each non-tree edge is then checked in O(1).
    """
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in tree:
        adj[u].append((v, w))
        adj[v].append((u, w))

    remaining = Counter(tree)            # non-tree edges = input minus tree (as a multiset)
    queries: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for e in edges:
        if remaining[e]:
            remaining[e] -= 1
            continue
        u, v, w = e
        if u != v:                       # a self-loop closes a cycle of length 1: nothing to check
            queries[u].append((v, w))

    problems = []
    heaviest = [-1] * n
    for u in range(n):
        if not queries[u]:
            continue
        heaviest[u] = 0
        seen = [u]
        stack = [u]
        while stack:
            x = stack.pop()
            for y, w in adj[x]:
                if heaviest[y] < 0 and y != u:
                    heaviest[y] = max(heaviest[x], w)
                    seen.append(y)
                    stack.append(y)
        for v, w in queries[u]:
            if w < heaviest[v]:
                problems.append(f"not minimum: edge ({u}, {v}, {w}) is cheaper than a tree "
                                f"edge of cost {heaviest[v]} on the path it closes")
        for x in seen:
            heaviest[x] = -1
    return problems


def brute_force_weight(n: int, edges: list[Edge]) -> int | None:
    """Minimum total over every spanning tree, by trying every (n - 1)-edge subset.

    Returns None if the graph has no spanning tree. Exponential: for the small
    reference tests only (n <= 8 and a few dozen edges at most).
    """
    if n == 1:
        return 0
    best = None
    for subset in itertools.combinations(edges, n - 1):
        parent = list(range(n))
        for u, v, _ in subset:
            ru, rv = _find(parent, u), _find(parent, v)
            if ru == rv:
                break                    # a cycle, so n - 1 edges cannot span
            parent[ru] = rv
        else:
            w = sum(e[2] for e in subset)
            best = w if best is None else min(best, w)
    return best
