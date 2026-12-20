# Kruskal's algorithm with a disjoint-set forest: correctness and complexity

Author: Momena Akhtar (455897), CS-251 DAA, Topic T4, Group 07.
Implementation: [`src/mst/kruskal.py`](../src/mst/kruskal.py) and
[`src/mst/disjoint_set.py`](../src/mst/disjoint_set.py). Line numbers below refer to the
pseudocode in `kruskal.py`'s docstring.

## 1. Representation

| Structure | Type in the code | Size | Purpose |
|---|---|---|---|
| `order` (L) | list of edge tuples | m | the input edges sorted by non-decreasing weight |
| merge scratch buffer | list of edge tuples | m | the second buffer the merge sort writes into |
| `parent` | list of `n` ints | n | disjoint-set forest: parent pointer, roots point to themselves |
| `rank` | list of `n` ints | n | upper bound on the height of each root's tree (union by rank) |
| `tree` (T) | list of edge tuples | ≤ n − 1 | the edges chosen so far |

The edges are sorted by a **bottom-up merge sort written in Python** (`merge_sort_by_weight`),
not by the built-in `sorted()`. The proposal (§7) requires pure Python for all three
algorithms, and `sorted()` is CPython's Timsort, written in C. Kruskal's sort is its
dominant step, so the built-in would give it a large constant-factor advantage the Prim
variants don't get. Section 3 shows the effect on the measurements.

The merge sort is **stable**: on equal weights it takes the edge from the left run first,
so equal-weight edges stay in input order. That makes Kruskal's output deterministic on
the `tied` and `equal` weight modes.

## 2. Correctness

**Cut property** (CLRS Theorem 21.1, Corollary 21.2). Let A be a subset of some minimum
spanning forest F of G, and let C be the vertex set of one tree of the forest (V, A). If
(u, v) is a lightest edge with exactly one endpoint in C, then A ∪ {(u, v)} is also a
subset of some minimum spanning forest. (The swap argument is in
[`prim_matrix_analysis.md`](prim_matrix_analysis.md), §2. Both algorithms rely on the same
lemma.)

**Loop invariant** (lines 5–10). Each time line 5 is reached:

1. T is a subset of some minimum spanning forest of G.
2. The disjoint sets are exactly the vertex sets of the trees of the forest (V, T).
3. Every edge of L before the current position either is in T or has both endpoints in
   the same set.

*Initialisation.* T = ∅ is a subset of every minimum spanning forest. Line 3 puts every
vertex in its own set, which is exactly the trees of (V, ∅). No edge has been passed yet.

*Maintenance.* Let (u, v, w) be the current edge, with ru = FIND(u) and rv = FIND(v).

- **ru = rv.** By part 2, u and v are already in the same tree of (V, T), so adding the
  edge would make a cycle. It is skipped, and part 3 holds for it.
- **ru ≠ rv.** Let C be the set of u. The edge crosses the cut (C, V − C). Suppose a
  lighter edge (x, y) crossed that cut. It would come earlier in L, so by part 3 it is in
  T or has both endpoints in one set. It can't be in T, because no edge of T leaves C (C
  is a whole tree of (V, T)). And x and y can't be in the same set, because exactly one of
  them is in C. That is a contradiction, so (u, v) is a lightest edge crossing the cut.
  The cut property keeps part 1 true after line 9 adds it to T. LINK in line 8 merges the
  two sets exactly as the edge merges the two trees, so part 2 holds. Part 3 holds for the
  new edge because it is now in T.

*Termination.* The loop ends either because L is used up or because |T| = n − 1 (line 10).

- If L is used up, part 3 says every edge of G joins two vertices in the same set. So the
  trees of (V, T) are exactly the components of G, and T has n − c edges for c
  components. A minimum spanning forest F also has n − c edges, and by part 1 T ⊆ F. So
  T = F.
- If |T| = n − 1, then T is a spanning tree that lies in a minimum spanning forest. A
  spanning tree can't grow without making a cycle, so T is that forest: a minimum spanning
  tree. Breaking early is safe, because every edge left in L would join two vertices of
  the one remaining set.

`connected` is reported as |T| = n − 1. That holds iff c = 1. For n = 1, line 1 returns
the empty tree, which is correct, since a single vertex is its own spanning tree.

**Ties.** When several edges have the same weight, any order among them gives *a* minimum
spanning tree, because the argument above only used "no edge earlier in L is lighter".
Stability only fixes *which* MST is returned, so the result is the same on every run.

**Self-loops and parallel edges.** A self-loop always has FIND(u) = FIND(v) and is
skipped. Of two parallel edges, the lighter one comes first. The second then joins two
vertices already in the same set and is skipped. So the algorithm is correct on
multigraphs too.

## 3. Time complexity: O(m log m) = O(m log n)

| Part of the code | Work | Bound |
|---|---|---|
| `list(edges)` copy in the merge sort | m references | Θ(m) |
| merge passes (line 2) | ⌈log₂ m⌉ passes, each moves all m edges once | Θ(m log m) |
| `DisjointSet(n)` (line 3) | two lists of length n | Θ(n) |
| main loop (lines 5–10) | ≤ m iterations: 2 FINDs, ≤ 1 LINK, O(1) other work | O(m α(n)) |

**The merge sort.** Pass k merges pairs of runs of width 2^(k−1). Every edge is copied
into the other buffer exactly once per pass, and each comparison places one edge. So a
pass makes at most m comparisons and Θ(m) moves. There are ⌈log₂ m⌉ passes, so the sort
makes at most m⌈log₂ m⌉ comparisons and runs in Θ(m log m) time on every input. Unlike
Timsort, it doesn't speed up on already-sorted input. That is acceptable here, because
the generators shuffle the edges. `ops["sort_comparisons"]` reports the exact count, and
`tests/test_kruskal.py` checks it against the m⌈log₂ m⌉ bound.

**The disjoint-set operations.** With union by rank and path compression, any sequence of
s MAKE-SET, FIND and LINK operations on n elements costs O(s α(n)) (CLRS Theorem 19.14),
and α(n) ≤ 4 for every n that fits in memory. The loop makes at most 2m FINDs and n − 1
LINKs, so it costs O(m α(n)). `ops["find_steps"]` (parent pointers followed) shows how
flat the trees stay in practice.

**Total.** Θ(m log m) + Θ(n) + O(m α(n)) = **O(m log m)**. A simple graph has
m ≤ n(n − 1)/2 < n², so log m < 2 log n, and the bound can also be written **O(m log n)**.
The sort costs Θ(m log m) on every input, but the main loop often stops early: on random
dense graphs it finds the (n − 1)-th tree edge long before the end of L. So the sort
dominates even more clearly on dense graphs.

**Effect of the pure-Python sort.** Measured on one seed, median of 3 runs, together with
matrix Prim (Θ(n²)):

| graph | m | Kruskal, built-in `sorted()` | Kruskal, Python merge sort | matrix Prim |
|---|---|---|---|---|
| sparse, n = 1000 | 4,000 | 2 ms | 9 ms | 64 ms |
| dense, n = 1000 | 449,550 | 139 ms | 2,842 ms | 555 ms |
| dense, n = 2000 | 1,799,100 | 707 ms | 14,431 ms | 2,605 ms |

(The `sorted()` column was measured with the earlier version of `kruskal.py` on another
team member's machine; the other two were measured on one machine for this document. Run `src/run_experiments.py` for the full, seeded results.)

With the C sort, Kruskal won on every graph, which contradicts the asymptotic comparison
for a reason that has nothing to do with the algorithms. With the Python sort, Kruskal
wins on sparse graphs (Θ(n log n) against Θ(n²)) and matrix Prim wins on dense graphs
(Θ(n² log n) against Θ(n²)), which is what the bounds predict.

## 4. Space complexity: Θ(n + m)

- The merge sort: two buffers of m references each (the copy of the input and the scratch
  buffer), so **Θ(m)** extra. The input list itself is not modified and not counted. A
  merge sort can't sort in place in O(1) extra space without losing either stability or
  the O(m log m) bound, so this is the expected cost. (Timsort needed up to m/2 scratch
  slots plus the sorted copy.)
- The disjoint-set forest: `parent` and `rank`, Θ(n).
- The output T: at most n − 1 edge tuples, which are shared with the input rather than
  copied, so Θ(n) references.

Total: **Θ(n + m)** auxiliary space. On a sparse graph that is Θ(n), far below matrix
Prim's Θ(n²). On a dense graph both are Θ(n²) and close in size: Kruskal holds 2m ≈ 0.9n²
references (two buffers, m ≈ 0.45n² in the `dense` family), and matrix Prim holds n². On
a complete graph, Kruskal's 2m = n(n − 1) is about the same as matrix Prim's n².
`peak_memory_bytes` in the experiment results measures this directly
(`mst.timing.peak_memory`).

## 5. Measurement notes

- Building the sorted list is part of the timed call. It is part of Kruskal's stated
  bound, just as building the matrix is part of matrix Prim's.
- The 60 s limit (`mst.timing`, proposal §9) is checked **after** each run, not during
  it. A pure-Python call can't be interrupted safely, so a run that goes over is allowed
  to finish. Its time is recorded as a lower bound, and the result is flagged
  `timed_out`. The remaining repeats are skipped, and `run_experiments.py` skips the
  larger sizes of that series. The report should describe the limit this way.
