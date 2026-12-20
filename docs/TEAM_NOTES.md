# Team notes: items to fix outside the matrix Prim / case study / results part

From: Muhammad Muqtasid (branch `muqtasid/prim-matrix-case-study`)
For: Momena Akhtar (Kruskal, generator, timing code); one item for Zayyan Ahmed.

> **Status (Momena):** items 1–3 are done on `momena/pure-python-kruskal-experiments`:
> Kruskal now uses a Python merge sort (`ops["sort_comparisons"]` added),
> `src/run_experiments.py` exists, `docs/kruskal_analysis.md` is written, `data/` and
> `results/` are no longer ignored, and `timing.py` reads the CPU model and RAM on Windows
> and macOS. Item 4 (heap Prim, `heapq`) is still open for Zayyan.

These came up while integrating matrix Prim, the case study and the plotting script with
`master`. None of them is changed on this branch: each one is your call. Line numbers
refer to `master` at commit 474a96d.

## 1. Kruskal should not use the built-in `sorted()` (proposal §7: pure Python)

**What:** [`src/mst/kruskal.py`](../src/mst/kruskal.py), line 71 (`order = sorted(edges, key=_weight)`).

**Why it matters:** the proposal says "pure Python for all three algorithms, for a fair
comparison". `sorted()` is CPython's Timsort, written in C, and it is Kruskal's dominant
O(m log m) step. That gives Kruskal a constant-factor advantage the other algorithms don't
have, and it reverses the expected dense-graph result. Measured on this machine (one seed,
median of 3 runs):

| graph | Kruskal, `sorted()` | Kruskal, plain-Python merge sort | matrix Prim |
|---|---|---|---|
| sparse, n = 1000 (m = 4000) | 2 ms | 10 ms | 52 ms |
| dense, n = 1000 (m ≈ 450k) | 139 ms | 1,778 ms | 388 ms |
| dense, n = 2000 (m ≈ 1.8M) | 707 ms | 8,373 ms | 1,757 ms |

With `sorted()`, Kruskal wins everywhere and the crossover predicted by the bounds never
appears. With a plain-Python sort, matrix Prim wins on dense graphs and Kruskal on sparse
ones, as the analysis predicts. Without the change we would have to explain in the
presentation why our "pure Python" comparison isn't pure Python.

**Suggested change:** sort the edges by weight with a sort written in Python inside the
project (for example a merge sort, which keeps O(m log m) time and stability, so ties stay
deterministic). Then update Kruskal's docstring:
- the sort line, and the space bound (merge sort needs Θ(m) extra space);
- the `ops` counters, if you want to report sort comparisons (that would also give a clean
  operation-count comparison against matrix Prim's `cells_scanned`).

Nothing else needs to change. `registry.py`, `run_algorithm.py` and the tests on this
branch call `kruskal(n, edges)` and only check the totals and tree validity.

## 2. `run_experiments.py` is referenced but missing

**What:** `src/mst/registry.py` line 1 and `src/mst/timing.py` line 30 refer to
`run_experiments.py`, which does not exist yet.

**Why it matters:** the results, figures and Part E interpretation all depend on it.
`src/plot_results.py` on this branch is ready to read its output.

**What the plotting script expects:** one CSV row per (family, weights, n, seed,
algorithm), with the columns documented at the top of
[`src/plot_results.py`](../src/plot_results.py). The docstring there shows how to build a
row from a `timing.Measurement`. From the proposal (§6, §9), the experiment plan is:
- families `sparse`, `medium`, `dense` with `distinct` and `tied` weights, n = 100 … 4000;
- `sparse` up to n = 20,000 without `prim_matrix`, whose matrix needs about 8n² bytes
  (3.2 GB at n = 20,000);
- adverse cases `complete` (largest n), `disconnected`, `chain`, and `equal` weights;
- 5 seeds per setting, 7 timed runs each (`timing.measure` defaults to 7), and the 60 s
  limit, skipping larger sizes of a series once a run times out;
- `timing.environment_info()` saved next to the CSV, for the reproducibility section.

Suggested output path: `data/raw/results.csv`. Then run
`python src/plot_results.py --input data/raw/results.csv --out-dir results`.

## 3. Small items

- **`docs/kruskal_analysis.md` is missing.** `kruskal.py` line 25 refers to it. (Matrix
  Prim's equivalent is `docs/prim_matrix_analysis.md` on this branch, if you want to match
  its layout.)
- **`results/` and `data/` are gitignored.** The brief (§6, §8) requires raw results and
  figures in the submission package. Either un-ignore them before the final run, or make
  sure they are copied into the zip.
- **Environment capture on Windows.** `timing.py` `_cpu_model()` (line 175) reads `/proc/cpuinfo`, so
  on Windows it falls back to `platform.processor()`, which gives a family string, not the
  model name. `_total_ram_gib()` (line 186) uses `os.sysconf`, which doesn't exist on Windows, so RAM
  is recorded as `None`. This only matters if the final experiments run on Windows.
- **The 60 s limit is checked after each run, not during it.** The proposal says "60-second
  limit per run". The code finishes a run that goes over and then skips the remaining
  repeats. That's fine, but the report should describe it the way the code works.
- **Files this branch adds that you might also create:**
  - `tests/inputs/clrs_21_1.txt` (the graph `run_algorithm.py` line 7 refers to; MST
    weight 37);
  - `tests/conftest.py` (puts `src/` on the import path for pytest).

  Reuse them rather than adding duplicates.

## 4. For Zayyan (heap Prim)

- **Interface:** create `src/mst/prim_heap.py` with `prim_heap(n, edges) -> MSTResult`;
  `registry.py` picks it up automatically. Return a spanning forest with
  `connected=False` for a disconnected graph, and report edges as given in the input. The
  tests in `tests/test_prim_matrix.py` show the cases worth covering.
- **Open question for the team:** `heapq` is also implemented in C, which raises the same
  "pure Python" question as item 1. The proposal lists `heapq` under tools, so keeping it
  is defensible. But if Kruskal moves to a Python sort, either write a small binary heap
  in Python too, or state in the report that `heapq` is the one C component and why.
