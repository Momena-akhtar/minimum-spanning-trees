"""Prim's minimum spanning tree algorithm on an adjacency (cost) matrix.

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.
Reference: CLRS 4th ed., Section 21.2 ("The algorithms of Kruskal and Prim");
the array-based O(V^2) variant is the one CLRS mentions for dense graphs.

Idea
----
Grow one tree from a start vertex. key[v] holds the cost of the cheapest edge
joining v to the tree built so far, and parent[v] the tree endpoint of that
edge. No priority queue is used: the "queue" is the array key[], scanned in
full at every step. Each step does ONE pass over the vertices that are not yet
in the tree. For each such v it first lowers key[v] using the matrix row of
the vertex u that has just joined, then checks whether v is now the cheapest
candidate. The cheapest one joins next.

Pseudocode (matches the implementation below line by line)
-----------------------------------------------------------
    PRIM-MATRIX(n, E)
    1  W = n x n matrix filled with INF                    # Theta(n^2)
    2  for each edge (u, v, w) in E:                        # O(m)
    3      if u != v and w < W[u][v]:  W[u][v] = W[v][u] = w
    4  for each vertex v: key[v] = INF; parent[v] = NIL
    5  R = [1, 2, ..., n-1]                                 # vertices not yet in the tree
    6  u = 0;  T = empty;  total = 0                        # vertex 0 is the first root
    7  while R is not empty:                                # u has just joined the tree
    8      best = NIL
    9      for each v in R:                                 # one O(|R|) pass
    10         if W[u][v] < key[v]:  key[v] = W[u][v];  parent[v] = u
    11         if best == NIL or key[v] < key[best]:  best = v
    12     u = best;  remove u from R                       # O(1): swap with last, pop
    13     if key[u] != INF:                                # u is joined by edge (parent[u], u)
    14         T = T + {(parent[u], u, key[u])};  total = total + key[u]
    15     (else: no tree vertex reaches u, so u starts a new component)
    16 return T, total, connected = (|T| == n - 1)

(Line 15 only happens on a disconnected graph. There the result is a minimum
spanning forest, one tree per component, as the shared problem model requires.)

Loop invariant (line 7): let S = V - R be the vertices already taken, and C
the tree that contains u (the component currently being grown). Before each test
of line 7:
  (a) T is a subset of some minimum spanning forest of G and spans S;
  (b) for every v in R, key[v] = min{ W[x][v] : x in C, x != u } (INF if empty),
      i.e. key[] is correct except that u's own row has not been applied yet.
Line 10 applies u's row, so after the pass key[v] = cheapest edge from C to v.
Line 11 then picks a lightest edge crossing the cut (C, V - C). By the cut
property, adding it in line 14 keeps (a) true. If that edge does not exist (key
INF), C is a whole finished component and u starts a new one. Either way (b)
holds for the new u. See docs/prim_matrix_analysis.md for the full argument.

Complexity of THIS implementation (n vertices, m edges)
-------------------------------------------------------
Time : Theta(n^2), whatever m is
       - build W (lines 1-3)        n lists of n cells, then one pass over E:
                                    Theta(n^2 + m) = Theta(n^2) since m <= n^2
       - main loop (lines 7-15)     n - 1 passes; the k-th pass visits the
                                    n - k vertices still in R, each in O(1):
                                    (n-1) + (n-2) + ... + 1 = n(n-1)/2 = Theta(n^2)
       - edge recovery              one O(m) pass (see _match_input_edges)
Space: Theta(n^2)
       - W                          n * n cells (each a reference to an int)
       - key, parent, R             Theta(n)
       - output list T              n - 1 edges
Because the bound does not depend on m, this version beats the heap-based Prim
(O(m log n)) on dense graphs, where m ~ n^2, and loses on sparse ones. The
n^2 matrix is also why it is not run on the sparse n = 20,000 graphs: 4 * 10^8
cells would not fit in memory.
"""

from __future__ import annotations

from math import inf

from .graph import Edge, MSTResult

NAME = "prim_matrix"

INF = inf   # "no edge": compares greater than every integer cost


def prim_matrix(n: int, edges: list[Edge]) -> MSTResult:
    """Return a minimum spanning tree (or forest, if disconnected) of the graph.

    Parameters
    ----------
    n      number of vertices, labelled 0 .. n-1 (n >= 1)
    edges  list of (u, v, w) tuples; not modified. Self-loops are ignored and
           of several parallel edges only the cheapest is kept (line 3).

    The search starts at vertex 0. Ties between equal keys go to the vertex
    met first in R. R's order is fixed by the swap-with-last removals, so the
    output is deterministic.
    """
    # Lines 1-3: the cost matrix. W[u][v] == W[v][u] == cheapest cost of an
    # edge between u and v, or INF if there is none.
    W = [[INF] * n for _ in range(n)]
    for a, b, w in edges:
        if a != b and w < W[a][b]:
            W[a][b] = w
            W[b][a] = w

    # Lines 4-6.
    key = [INF] * n
    parent = [-1] * n                   # -1 plays the role of NIL
    remaining = list(range(1, n))       # R
    u = 0
    tree: list[Edge] = []
    total = 0

    # Operation counters reported by the experiments.
    cells_scanned = 0                   # vertices visited in line 9 (= n(n-1)/2 always)
    key_updates = 0                     # successful line-10 updates (the "decrease-key" count)
    components = 1                      # trees started (vertex 0, plus each line-15 restart)

    while remaining:                                   # line 7
        row = W[u]
        best_i = 0                                     # line 8: position of best in R
        best_key = INF
        for i, v in enumerate(remaining):              # line 9
            w = row[v]
            if w < key[v]:                             # line 10
                key[v] = w
                parent[v] = u
                key_updates += 1
            if key[v] < best_key:                      # line 11 (first minimum wins)
                best_key = key[v]
                best_i = i
        cells_scanned += len(remaining)

        u = remaining[best_i]                          # line 12: take u out of R in O(1)
        remaining[best_i] = remaining[-1]
        remaining.pop()

        if best_key != INF:                            # line 13
            tree.append((parent[u], u, best_key))      # line 14
            total += best_key
        else:                                          # line 15: new component
            components += 1

    ops = {
        "cells_scanned": cells_scanned,   # n(n-1)/2 on every input: the Theta(n^2) term
        "key_updates": key_updates,       # at most m (each matrix cell is read at most once)
        "components": components,         # 1 iff the graph is connected
    }
    tree = _match_input_edges(tree, edges)
    return MSTResult(NAME, n, tree, total, len(tree) == n - 1, ops)


def _match_input_edges(tree: list[Edge], edges: list[Edge]) -> list[Edge]:
    """Report each chosen edge exactly as it appears in the input list.

    The main loop records an edge as (parent, child, cost), which may be the
    reverse of how the input lists it. The shared MSTResult contract asks for
    the input's own (u, v, w) tuples, so one O(m) pass looks each chosen pair up.
    For parallel edges, the first input edge with the chosen (cheapest) cost is used.
    """
    wanted = {(min(u, v), max(u, v)): (i, w) for i, (u, v, w) in enumerate(tree)}
    matched = list(tree)
    for edge in edges:
        u, v, w = edge
        pair = (min(u, v), max(u, v))
        hit = wanted.get(pair)
        if hit is not None and hit[1] == w:
            matched[hit[0]] = edge
            del wanted[pair]
            if not wanted:
                break
    return matched
