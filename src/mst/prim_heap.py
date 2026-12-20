"""Prim's minimum spanning tree algorithm with an adjacency list and a binary heap.

Author: Zayyan Ahmed (458757) -- CS-251 DAA semester project, Topic T4, Group 07.
Reference: CLRS 4th ed., Section 21.2 ("The algorithms of Kruskal and Prim").

Idea
----
Grow one tree from a start vertex. Every edge leaving the tree is a candidate,
kept in a min-heap ordered by cost. The cheapest candidate whose far end is not
yet in the tree joins next. Instead of DECREASE-KEY, this version pushes a new
heap entry whenever a cheaper link to v is found and skips entries that have
gone stale (their vertex already joined) when they are popped: "lazy deletion".
key[v] remembers the cheapest link pushed so far, so an edge that is no
cheaper is never pushed.

The heap is written in plain Python (``_push`` / ``_pop`` below) rather than
taken from ``heapq``, which is implemented in C. The proposal (section 7) asks
for pure Python in all three algorithms so that their running times compare
like with like.

Pseudocode (matches the implementation below line by line)
-----------------------------------------------------------
    PRIM-HEAP(n, E)
    1  adj = n empty lists
    2  for each edge e = (u, v, w) in E:                    # O(m)
    3      if u != v: append (v, w, e) to adj[u] and (u, w, e) to adj[v]
    4  for each vertex v: key[v] = INF; in_tree[v] = FALSE
    5  T = empty;  total = 0;  H = empty min-heap
    6  for each vertex s = 0 .. n-1:                        # one pass per component
    7      if in_tree[s]: continue
    8      in_tree[s] = TRUE;  u = s                        # s roots a new tree
    9      loop:
    10         for each (v, w, e) in adj[u]:                # scan u's neighbours once
    11             if not in_tree[v] and w < key[v]:
    12                 key[v] = w;  PUSH(H, (w, v, e))      # O(log |H|)
    13         u = NIL
    14         while H is not empty:
    15             (w, v, e) = POP-MIN(H)                   # O(log |H|)
    16             if not in_tree[v]: u = v; break
    17             (else: stale entry, v already joined, skip it)
    18         if u == NIL: break                           # heap empty: component done
    19         in_tree[u] = TRUE
    20         T = T + {e};  total = total + w
    21 return T, total, connected = (|T| == n - 1)

Line 6 restarts the search at the first vertex not yet reached, so on a
disconnected graph the result is a minimum spanning forest, one tree per
component, as the shared problem model requires.

Loop invariant (line 9): let C be the vertex set of the tree being grown.
  (a) T is a subset of some minimum spanning forest of G, and C is the vertex
      set of one tree of (V, T);
  (b) for every vertex v outside C that has a neighbour in C, H holds an entry
      (key[v], v, e) where e is a lightest edge between C and v.
After lines 10-12 apply u's neighbours, the non-stale minimum of H is a
lightest edge crossing the cut (C, V - C). Adding it keeps (a) true by the cut
property. See docs/prim_heap_analysis.md for the full argument.

Complexity of THIS implementation (n vertices, m edges)
-------------------------------------------------------
Time : O((n + m) log n), which is O(m log n) on a connected graph (m >= n - 1)
       - build adj (lines 1-3)      O(n + m)
       - neighbour scans (10-12)    each vertex joins once, so each adjacency
                                    list is scanned once: 2m checks in total
       - pushes (line 12)           at most one per adjacency entry, <= 2m
       - pops (line 15)             at most one per push, <= 2m
       - each PUSH / POP            O(log |H|) with |H| <= 2m <= n^2, so
                                    log |H| <= 2 log n + 1 = O(log n)
Space: O(n + m)
       - adj                        2m entries
       - key, in_tree               Theta(n)
       - heap H                     <= 2m entries (stale ones included)
       - output list T              n - 1 edges
"""

from __future__ import annotations

from math import inf

from .graph import Edge, MSTResult

NAME = "prim_heap"

INF = inf   # "no link yet": compares greater than every integer cost

# A heap entry is (w, v, e): the cost of linking v to the tree through input edge e.
# Tuples compare by cost first, then vertex, which makes the order deterministic.
HeapEntry = tuple[int, int, Edge]


def prim_heap(n: int, edges: list[Edge]) -> MSTResult:
    """Return a minimum spanning tree (or forest, if disconnected) of the graph.

    Parameters
    ----------
    n      number of vertices, labelled 0 .. n-1 (n >= 1)
    edges  list of (u, v, w) tuples; not modified. Self-loops are ignored
           (line 3). Parallel edges are kept in adj, and only the cheapest
           one can pass the w < key[v] test first.

    Each tree is grown from its smallest vertex. Ties between equal costs go
    to the smaller vertex number (the heap compares (w, v, e) tuples), so the
    output is deterministic. Edges are reported exactly as given in the input.
    """
    # Lines 1-3: adjacency list. Each entry carries the input edge itself, so
    # the result needs no extra pass to report edges as the input gives them.
    adj: list[list[tuple[int, int, Edge]]] = [[] for _ in range(n)]
    for e in edges:
        u, v, w = e
        if u != v:
            adj[u].append((v, w, e))
            adj[v].append((u, w, e))

    # Lines 4-5.
    key = [INF] * n
    in_tree = [False] * n
    tree: list[Edge] = []
    total = 0
    heap: list[HeapEntry] = []

    # Operation counters reported by the experiments.
    pushes = 0                          # line 12: at most 2m
    pops = 0                            # line 15: at most pushes
    stale = 0                           # line 17: popped entries whose vertex had joined
    components = 0                      # trees started at line 8

    for s in range(n):                                 # line 6
        if in_tree[s]:                                 # line 7
            continue
        in_tree[s] = True                              # line 8
        components += 1
        u = s
        while True:                                    # line 9
            for v, w, e in adj[u]:                     # line 10
                if not in_tree[v] and w < key[v]:      # line 11
                    key[v] = w                         # line 12
                    _push(heap, (w, v, e))
                    pushes += 1
            u = -1                                     # line 13: -1 plays the role of NIL
            while heap:                                # line 14
                w, v, e = _pop(heap)                   # line 15
                pops += 1
                if not in_tree[v]:                     # line 16
                    u = v
                    break
                stale += 1                             # line 17
            if u == -1:                                # line 18
                break
            in_tree[u] = True                          # line 19
            tree.append(e)                             # line 20
            total += w

    ops = {
        "heap_pushes": pushes,            # <= 2m: one per useful adjacency entry
        "heap_pops": pops,                # <= heap_pushes
        "stale_pops": stale,              # cost of lazy deletion instead of DECREASE-KEY
        "components": components,         # 1 iff the graph is connected
    }
    return MSTResult(NAME, n, tree, total, len(tree) == n - 1, ops)


# --------------------------------------------------------------------------- binary heap
#
# A min-heap stored in a Python list: the children of slot i are slots 2i+1 and
# 2i+2, and every entry is <= both of its children. Both operations move one
# entry along a single root-to-leaf path, so they take O(log |H|) comparisons.

def _push(heap: list[HeapEntry], item: HeapEntry) -> None:
    """Insert ``item``: put it in the next free leaf, then sift it up."""
    heap.append(item)
    i = len(heap) - 1
    while i > 0:
        parent = (i - 1) >> 1
        if item < heap[parent]:
            heap[i] = heap[parent]                     # move the larger parent down
            i = parent
        else:
            break
    heap[i] = item


def _pop(heap: list[HeapEntry]) -> HeapEntry:
    """Remove and return the smallest entry. The heap must not be empty."""
    last = heap.pop()
    if not heap:
        return last
    top = heap[0]
    size = len(heap)
    i = 0
    while True:                                        # sift ``last`` down from the root
        child = 2 * i + 1
        if child >= size:
            break
        right = child + 1
        if right < size and heap[right] < heap[child]:
            child = right                              # the smaller child
        if heap[child] < last:
            heap[i] = heap[child]                      # move the smaller child up
            i = child
        else:
            break
    heap[i] = last
    return top
