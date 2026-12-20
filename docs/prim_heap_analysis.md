# Prim's algorithm with a binary heap: correctness and complexity

Author: Zayyan Ahmed (458757), CS-251 DAA, Topic T4, Group 07.
Implementation: [`src/mst/prim_heap.py`](../src/mst/prim_heap.py). Line numbers
below refer to the pseudocode in that file's docstring. The output checker is
[`src/mst/checker.py`](../src/mst/checker.py); section 4 proves the test it relies on.

## 1. Representation

| Structure | Type in the code | Size | Purpose |
|---|---|---|---|
| `adj` | list of `n` lists of `(v, w, e)` | 2m entries | neighbours of each vertex, with the input edge `e` itself |
| `key` | list of `n` numbers | n | cheapest link to v pushed so far (`INF` = none) |
| `in_tree` | list of `n` booleans | n | whether v has joined a tree |
| `heap` (H) | list used as a binary min-heap of `(w, v, e)` | ≤ 2m | candidate links, ordered by cost, then vertex |

`adj` is built from the shared edge list inside the timed call, because building it is
part of the algorithm's stated cost. Each adjacency entry carries the input tuple `e`, so
the result reports edges exactly as the input gives them without the extra matching pass
that matrix Prim needs. Self-loops are skipped (line 3). Parallel edges are kept, but only
the cheapest can pass the `w < key[v]` test first.

**Lazy deletion instead of DECREASE-KEY.** CLRS's version keeps each vertex in the queue
once and lowers its key. A binary heap needs an index from vertex to heap slot to do that.
Here, a cheaper link to v is pushed as a new entry, and the old entry stays in the heap
until it is popped and recognised as stale (line 17). Each push still costs O(log |H|),
and |H| ≤ 2m, so the bound is the same (section 3).

**The heap is plain Python.** `_push` and `_pop` are a textbook array heap (children of
slot i at 2i + 1 and 2i + 2). See section 5 for why `heapq` is not used.

## 2. Correctness

**Cut property** (CLRS Theorem 21.1, Corollary 21.2). Let A be a subset of some minimum
spanning forest F of G, and let C be the vertex set of one tree of the forest (V, A). If
(u, v) is a lightest edge with exactly one endpoint in C, then A ∪ {(u, v)} is also a
subset of some minimum spanning forest.

*Proof.* If (u, v) ∈ F we are done. Otherwise u and v are in the same component of G, so
F has a path P from u to v. P starts inside C and ends outside it, so some edge (x, y) of
P crosses the cut too. Since (u, v) is lightest across the cut, w(u, v) ≤ w(x, y). Let
F' = F − {(x, y)} ∪ {(u, v)}. Adding (u, v) to F closes exactly one cycle, P + (u, v),
and removing (x, y) breaks it. So F' is a spanning forest with the same components, and
w(F') ≤ w(F), so F' is minimum too. No edge of A crosses the cut, because C is a whole
tree of (V, A). So (x, y) ∉ A, and F' contains A ∪ {(u, v)}. ∎

**Loop invariant.** Before each iteration of the loop at line 9, let C be the vertex set
of the tree being grown and u the vertex that has just joined it:

- (I1) T is a subset of some minimum spanning forest of G, and C is the vertex set of one
  tree of (V, T); every vertex marked `in_tree` lies in C or in an earlier, finished tree.
- (I2) For every v ∉ C that has a neighbour in C − {u}, H contains an entry (key[v], v, e)
  where e is a lightest edge between C − {u} and v.

*Initialisation* (line 8): C = {s}, u = s. T is the union of minimum spanning trees of the
finished components, so (I1) holds; C − {u} is empty, so (I2) holds trivially.

*Maintenance.* Lines 10–12 scan u's neighbours. For each v outside the tree, if the edge
u–v is cheaper than key[v], it is pushed and key[v] lowered. Afterwards, for every v ∉ C
next to C, H holds an entry for a lightest edge between C and v (I2 with u's row applied).
An entry is never removed except by popping, and a pushed entry is never changed, so earlier
entries are still there.

Lines 14–17 pop entries in non-decreasing order. An entry whose vertex is already in the
tree is discarded. That is safe: its vertex is in C (earlier trees are finished and have no
edges to C), so it is not a candidate for crossing the cut. The first entry (w, v, e) with
v outside the tree is therefore the cheapest entry for any vertex outside C. By (I2), every
vertex outside C next to C has its lightest link in H, so e is a lightest edge crossing
(C, V − C). Lines 19–20 add it, and the cut property keeps (I1). v becomes the new u, and
(I2) holds for it.

*Termination of one tree.* If H runs empty (line 18), no vertex outside the tree is next to
C, so C is a whole component of G, and T restricted to C is a minimum spanning tree of it.

*Termination overall.* Every iteration of line 9 adds one vertex to the tree, and line 6
visits each start vertex once, so the algorithm stops after n vertices have joined. Then
every component has been grown, T is a minimum spanning forest of G, and it has n − 1 edges
exactly when G is connected, which is what `connected` reports (line 21). ∎

**Ties.** With equal costs several trees are minimum. The argument above never needs a
unique lightest edge, only *a* lightest one. The heap breaks ties by vertex number, so the
output is deterministic, and the tests compare totals across algorithms, not edge sets.

## 3. Time complexity: O((n + m) log n)

| Part | Lines | Work |
|---|---|---|
| Build `adj` | 1–3 | n empty lists plus one pass over E: Θ(n + m) |
| Initialise | 4–5 | Θ(n) |
| Outer loop | 6–8 | n iterations, Θ(n) |
| Neighbour scans | 10–12 | each vertex joins once, so each list is scanned once: Σ deg(v) = 2m checks |
| Pushes | 12 | at most one per adjacency entry, so ≤ 2m pushes, each O(log \|H\|) |
| Pops | 15 | each pop removes one pushed entry, so ≤ 2m pops, each O(log \|H\|) |

The heap never holds more than 2m ≤ n(n − 1) entries, so log |H| ≤ 2 log n and every heap
operation is O(log n). The total is O(n + m) + O(m log n) = O((n + m) log n), which is
O(m log n) on a connected graph because then m ≥ n − 1.

The `w < key[v]` test does not change the worst case, but it cuts the constant in practice.
An edge is pushed only if it improves v's best link. On the dense n = 1000 graph below,
only 6,931 of the 899,100 adjacency entries are pushed. So on dense graphs the
2m neighbour checks, not the heap, dominate the running time.

The `ops` counters show these terms on real inputs: `heap_pushes` ≤ 2m, `heap_pops` ≤
`heap_pushes`, and `heap_pops − stale_pops` = the number of tree edges. `stale_pops` is
the extra work that lazy deletion costs instead of DECREASE-KEY. The tests in
`tests/test_prim_heap.py` check all three relations.

Against matrix Prim (Θ(n²)): on sparse graphs (m ≈ 4n) heap Prim is O(n log n) and wins
by a wide margin. On near-complete graphs (m ≈ n²/2) it is O(n² log n) on paper, but the
pushes are few, so the two run in similar times in Python (table below).

## 4. Why the checker's optimality test is sound

`check_result` accepts a spanning forest T only if every non-tree edge (u, v, w) satisfies
w ≥ max{cost on the T-path from u to v}. **Claim:** this holds if and only if T is a
minimum spanning forest.

*Only if.* If some non-tree edge f were cheaper than an edge g on its tree path, then
T − {g} ∪ {f} would be a spanning forest lighter than T.

*If.* Let T satisfy the condition and let F be a minimum spanning forest sharing as many
edges with T as possible. Suppose T ≠ F. Both have the same number of edges, n minus the
number of components. Take a lightest edge g in T − F. F + g has a cycle containing an edge
f ∉ T. If w(f) > w(g), then F − f + g is a spanning forest lighter than F: a contradiction.
So w(f) ≤ w(g). In T, f is a non-tree edge, and its T-path is a cycle with f. That path must
contain an edge g' of T − F, because the whole cycle cannot lie in F. By the condition,
w(f) ≥ w(g') ≥ w(g), because g is the lightest edge of T − F. So w(f) = w(g), and
F − f + g is also minimum and shares one more edge with T. That contradicts the choice of
F, so T = F, and T is minimum. ∎

The test runs in O(n² + m) time: one traversal of the tree per source vertex records the
heaviest edge on each path, and then each non-tree edge is one lookup. Because it never runs
an MST algorithm, it can judge every algorithm in the project, including the reference ones.

## 5. Space complexity: O(n + m)

| Structure | Size |
|---|---|
| `adj` | 2m tuples (each edge stored once per endpoint) |
| `key`, `in_tree` | Θ(n) |
| heap H | at most 2m entries, stale ones included |
| output T | n − 1 edges |

Lazy deletion is what lets the heap grow beyond n entries. With DECREASE-KEY it would stay
at n, but the adjacency list already needs Θ(m), so the bound is the same.

## 6. Why the heap is written in Python rather than taken from `heapq`

The proposal (§7) says "pure Python for all three algorithms, for a fair comparison".
`heapq` is implemented in C, just as `sorted()` is (see `docs/kruskal_analysis.md`, §3). Using
it would give heap Prim the same hidden constant-factor advantage that `sorted()` gives
Kruskal. The heap is about 40 lines, so writing it costs little. Measured on one machine
(Python 3.11, one seed, median of 3 runs):

| graph | heap Prim, Python heap | heap Prim, `heapq` | Kruskal, `sorted()` | matrix Prim |
|---|---|---|---|---|
| sparse, n = 1000 (m = 4000) | 6 ms | 2 ms | 1 ms | 37 ms |
| sparse, n = 4000 (m = 16,000) | 31 ms | 14 ms | 7 ms | 653 ms |
| dense, n = 1000 (m ≈ 450k) | 376 ms | 362 ms | 109 ms | 316 ms |
| dense, n = 2000 (m ≈ 1.8M) | 1,566 ms | 1,576 ms | 602 ms | 1,577 ms |

`heapq` is about twice as fast on sparse graphs, where the heap does most of the work. On
dense graphs the two are equal, because there the adjacency scan dominates. The Kruskal
column was measured with the early `sorted()` version. The final Kruskal sorts in Python
(`docs/kruskal_analysis.md`, §3), so all three algorithms run only Python code inside the
timed call, apart from list and tuple built-ins that every algorithm uses equally.
