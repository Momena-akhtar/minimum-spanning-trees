# Prim's algorithm with an adjacency matrix: correctness and complexity

Author: Muhammad Muqtasid (455646), CS-251 DAA, Topic T4, Group 07.
Implementation: [`src/mst/prim_matrix.py`](../src/mst/prim_matrix.py). Line numbers
below refer to the pseudocode in that file's docstring.

## 1. Representation

| Structure | Type in the code | Size | Purpose |
|---|---|---|---|
| `W` | list of `n` lists of `n` entries | n² | `W[u][v]` = cheapest cost of an edge u–v, or `INF` |
| `key` | list of `n` numbers | n | cheapest known cost of joining v to the current tree |
| `parent` | list of `n` ints | n | tree endpoint of that cheapest edge (`-1` = NIL) |
| `remaining` (R) | list of vertex numbers | ≤ n − 1 | vertices not yet in the tree |

The matrix is built from the shared edge-list input inside the timed call, because
building it is part of the algorithm's stated cost. A self-loop is never stored, and of
several parallel edges only the cheapest is kept, so `W` describes a simple graph with the
same minimum spanning trees as the input.

R is a plain list. A vertex is removed by overwriting its slot with the last element and
popping (line 12). That is O(1) because the position of the vertex is already known from
the scan. So the main loop needs no `in_tree` array, and each pass visits only the
vertices that can still change.

## 2. Correctness

**Cut property** (CLRS Theorem 21.1, Corollary 21.2). Let A be a subset of some
minimum spanning forest F of G, and let C be the vertex set of a tree in the forest
(V, A). If (u, v) is a lightest edge with exactly one endpoint in C, then A ∪ {(u, v)}
is also a subset of some minimum spanning forest.

*Why:* if (u, v) ∈ F we are done. Otherwise, u and v are in the same tree of F (they are
joined by an edge of G, so they are in the same component), so F contains a path from u
to v. That path leaves C somewhere, through an edge (x, y) that also crosses the cut. Since
(u, v) is lightest across the cut, w(u, v) ≤ w(x, y). Swapping (x, y) for (u, v) gives
F' = F − {(x, y)} ∪ {(u, v)}: the swap removes the only cycle that (u, v) created, so F'
is still a spanning forest with the same components, and w(F') ≤ w(F). So F' is also
minimum, and it contains A ∪ {(u, v)}, because no edge of A crosses the cut, so
(x, y) ∉ A.

**Loop invariant.** Let S = V − R be the vertices taken so far, u the vertex taken most
recently, and C ⊆ S the vertices of the tree containing u (the component being grown).
Each time the test in line 7 is reached:

1. T is a subset of some minimum spanning forest of G. The trees of (S, T) are the
   finished components of G restricted to S, plus C.
2. For every v ∈ R: `key[v]` = min { W[x][v] : x ∈ C − {u} } (INF if empty), and
   `parent[v]` is a vertex x attaining it. In words, the keys are correct for C, except
   that u's own matrix row has not been applied yet.

*Initialisation.* Before the first test, u = 0, S = C = {0}, T = ∅, and every key is INF.
C − {u} is empty, so part 2 holds, and part 1 is trivial.

*Maintenance.* Suppose R is not empty.

- **Line 10 fixes the keys.** It compares every v ∈ R with the new candidate W[u][v] and
  keeps the smaller, so after the pass `key[v]` = min { W[x][v] : x ∈ C }, the cheapest
  edge from the current tree to v.
- **Line 11 picks the next vertex.** It keeps the v ∈ R with the smallest key seen so far,
  so at the end of the pass `best` has the minimum key in R.
- **Case key[best] < INF.** Then (parent[best], best) is a lightest edge between C and R.
  No edge joins C to a vertex of S − C, because those vertices lie in components that are
  already finished. So this is a lightest edge crossing the cut (C, V − C), and by the cut
  property T ∪ {(parent[best], best)} still lies in some minimum spanning forest. Lines
  12–14 move best from R to S, make it the new u, and add the edge. C grows by u, and the
  keys are correct for C except for u's own row, so both parts hold.
- **Case key[best] = INF.** No vertex in R has an edge into C, so C is a whole component
  of G and is finished. Line 15 adds no edge, and best becomes u, the root of a new tree:
  the new C is {u}. Every key in R is INF, which is the correct value for C − {u} = ∅. Both
  parts hold.

*Termination.* Each pass moves exactly one vertex from R to S, so the loop stops after
n − 1 passes with S = V. By part 1, T is a subset of some minimum spanning forest F, and
(V, T) has one tree per component of G, the same number as F has. A spanning forest of a
graph with c components has n − c edges, so |T| = |F| and T = F. If G is connected,
c = 1, so T is a minimum spanning tree with n − 1 edges and `connected` is true.
Otherwise |T| < n − 1, and the algorithm correctly reports a disconnected graph. (If
n = 1, the loop never runs and the single vertex is its own spanning tree.)

**Total weight.** Line 14 adds best_key = w(parent[u], u) for each edge it adds to T, so
`total` = w(T). INF is never added, because line 13 tests for it.

## 3. Time complexity: Θ(n²)

| Part of the code | Work | Bound |
|---|---|---|
| `W = [[INF] * n for _ in range(n)]` (line 1) | n lists of n references | Θ(n²) |
| loop over `edges` (lines 2–3) | O(1) matrix access per edge | Θ(m) |
| `key`, `parent`, `remaining` (lines 4–5) | lists of length ≤ n | Θ(n) |
| outer loop (line 7) | exactly n − 1 passes | sum of the passes below |
| pass k: lines 8–11 | visits the n − k vertices still in R, O(1) each | Θ(n − k) |
| pass k: lines 12–15 | swap-and-pop removal, one append | Θ(1) |
| `_match_input_edges` | one pass over the edges, dictionary lookups of expected O(1) | O(m) |

The passes cost (n − 1) + (n − 2) + … + 1 = n(n − 1)/2 vertex visits. Total:
Θ(n²) + Θ(m) + Θ(n²) + O(m) = **Θ(n²)**, because a simple graph has m ≤ n(n − 1)/2.

The bound is tight on every input. How many vertices each pass visits depends only on n,
not on how many edges exist. So `ops["cells_scanned"]` is exactly n(n − 1)/2 for every
graph on n vertices, sparse or complete (checked in `tests/test_prim_matrix.py`). The
number of key updates in line 10 is at most m: an update needs a finite W[u][v], and each
matrix entry is read only once, while u is the newly added vertex and v is still in R.

**Why a single pass per step.** The textbook version scans `key` to find the minimum and
then, in a second loop, scans u's row to update the keys, visiting all n vertices both
times. That is 2n² visits. Merging the two loops and visiting only R does the same work
in n(n − 1)/2 visits. It is the same Θ(n²) bound with a constant about four times
smaller, which matters for interpreted Python loops.

**Comparison.** Kruskal is O(m log m) and heap Prim is O(m log n). On a dense graph
(m = Θ(n²)) both become Θ(n² log n), which is a log n factor worse than this version. On a
sparse graph (m = Θ(n)) both become Θ(n log n), which is much better than Θ(n²). So
asymptotically, matrix Prim should win only on dense graphs.

Constant factors decide whether that shows up at the sizes we can run. The proposal
therefore requires all three algorithms in pure Python. An early version of
Kruskal sorted with the built-in `sorted()`, which runs in C. With that sort, Kruskal was
faster on every graph we tried, including dense ones: 707 ms against 1,757 ms for matrix
Prim on a dense graph with n = 2000. The final Kruskal sorts with a merge sort written in
Python, which reverses the dense result (8,373 ms against 1,757 ms) while Kruskal still
wins on sparse graphs, which is what the bounds predict. See `docs/kruskal_analysis.md`,
§3.

Two smaller effects remain in any version:
- Kruskal stops as soon as it has n − 1 edges, which on random dense graphs happens long
  before the last sorted edge.
- Matrix Prim has to read all m input edges to build `W`, so its time on a dense graph is
  a constant factor above its time on a sparse graph with the same n, even though both are
  Θ(n²).

## 4. Space complexity: Θ(n²)

- `W`: n² entries. In CPython each entry is an 8-byte reference to a shared int object
  (or to the single INF float), so the matrix alone takes about 8n² bytes: 128 MB at
  n = 4000 and 3.2 GB at n = 20,000. This is why matrix Prim is left out of the
  n = 20,000 sparse runs.
- `key`, `parent`, `remaining`, and the `wanted` dictionary in `_match_input_edges`:
  Θ(n).
- Output: n − 1 edge tuples, Θ(n).

Total: **Θ(n²)** auxiliary space, independent of m.
