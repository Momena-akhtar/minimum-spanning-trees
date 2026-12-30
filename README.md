# Minimum Spanning Trees: Kruskal, heap Prim and matrix Prim

CS-251 Design and Analysis of Algorithms, semester project, **Topic T4: Minimum spanning
trees**. Group 07, BSCS-13A. Submitted to Dr. Adnan Rashid.

**Central question:** which MST algorithm suits which input, and why? We implement the
three prescribed algorithms in pure Python, so that the comparison is fair. We prove them
correct, tie their bounds to the code, and compare them on controlled sparse, medium,
near-complete and adverse graphs. We also apply them to a fibre network for the NUST
H-12 campus.

## Team and contributions

| Member | Implementation | Analysis and evidence |
|---|---|---|
| Momena Akhtar (455897) | Kruskal with disjoint sets (`src/mst/kruskal.py`, `disjoint_set.py`), graph model and generators (`graph.py`, `generators.py`), timing harness (`timing.py`), experiment driver (`src/run_experiments.py`), command-line tool | `docs/kruskal_analysis.md`, `tests/test_kruskal.py`, `tests/test_run_experiments.py` |
| Zayyan Ahmed (458757) | Prim with a binary heap (`src/mst/prim_heap.py`), output checker (`src/mst/checker.py`) | `docs/prim_heap_analysis.md`, correctness proofs, reference tests (`tests/test_reference.py`, `test_prim_heap.py`, `test_checker.py`) |
| Muhammad Muqtasid (455646) | Prim with an adjacency matrix (`src/mst/prim_matrix.py`), case study (`src/case_study.py`, `src/build_case_links.py`), results plotting (`src/plot_results.py`) | `docs/prim_matrix_analysis.md`, `docs/case_study.md`, `tests/test_prim_matrix.py`, `test_case_study.py`, `test_plot_results.py` |

## Problem

**Input:** an undirected graph with n vertices (0 … n − 1) and m edges, each with a
non-negative integer cost. **Output:** n − 1 edges that connect every vertex at the
least total cost, and that total. If the graph is disconnected, this is reported, and the
minimum spanning forest is returned instead. Parallel edges and self-loops are accepted.
The full model is in `src/mst/graph.py`.

## Algorithms

| Algorithm | Representation | Time | Space | Analysis |
|---|---|---|---|---|
| Kruskal | edge list, sorted by a merge sort written in Python; disjoint sets with union by rank and path compression | O(m log m) | Θ(n + m) | `docs/kruskal_analysis.md` |
| Prim, binary heap | adjacency list; binary min-heap written in Python, with lazy deletion | O(m log n) | O(n + m) | `docs/prim_heap_analysis.md` |
| Prim, matrix | n × n cost matrix; one scan of the remaining vertices per step | Θ(n²) | Θ(n²) | `docs/prim_matrix_analysis.md` |

No algorithm uses C-implemented helpers for its main work: Kruskal does not use
`sorted()`, and heap Prim does not use `heapq`. Each analysis document gives pseudocode,
a cut-property proof with a loop invariant, and time and space bounds tied to the code. It
also explains this pure-Python choice with measurements.

## Requirements

- Python 3.11 or later (tested with 3.11 and 3.14).
- The algorithms and the command-line tools need only the standard library. Tests,
  figures and the NetworkX cross-check need the packages in `requirements.txt`:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running the algorithms

The command-line form the brief asks for:

```bash
./run_algorithm --algorithm kruskal --input tests/inputs/clrs_21_1.txt
./run_algorithm --algorithm all --input tests/inputs/clrs_21_1.txt
```

On Windows, use `python src/run_algorithm.py ...` with the same arguments. The output
reports:
- the algorithm, n and m, and whether the graph is connected;
- the total weight;
- the median time over 7 runs, and peak memory from a separate `tracemalloc` run;
- operation counts;
- the checker's verdict.

`--algorithm all` also confirms that every algorithm gets the same total. Other options:
`--show-edges`, `--output <file>`, `--repeats`, `--time-limit` and `--no-memory`.

To generate your own inputs:

```bash
python3 src/generate_graphs.py --family dense --weights tied --n 500 --seed 1 --out /tmp/dense.txt
```

**Input format.** Plain text. The first line is `n m`, followed by m lines of `u v w`.
Blank lines and lines starting with `#` are ignored. `tests/inputs/clrs_21_1.txt` is the
example graph from CLRS Figure 21.1, with MST weight 37.

## Correctness evidence

```bash
python3 -m pytest tests
```

- **Hand-checkable cases** for every algorithm: CLRS Figure 21.1, a triangle, a square,
  a single vertex, zero costs, self-loops and parallel edges.
- **Boundary and adverse cases:** disconnected graphs, graphs with no edges, all costs
  equal, a long chain, complete graphs, and input lists that must stay unmodified.
- **Reference checks** (`tests/test_reference.py`): every registered algorithm against
  brute force over all spanning trees (up to 8 vertices), against NetworkX, and through
  the checker.
- **Output checker** (`src/mst/checker.py`): checks that the edges come from the input,
  contain no cycle and span every component, and that the total and `connected` flag are
  right. It also proves the tree is minimum with the cycle property, without running an
  MST algorithm. `run_algorithm` and `run_experiments` run it on every result, outside the
  timed runs.

## Experiments (reproducing the results)

```bash
python3 src/run_experiments.py                                   # full plan, several hours
python3 src/plot_results.py --input data/raw/results.csv --out-dir results
```

**Plan** (proposal §6 and §9), defined in `src/run_experiments.py`:

| Series | Families | Costs | n | Algorithms |
|---|---|---|---|---|
| main | sparse (m ≈ 4n), medium (m ≈ n√n), near-complete (m ≈ 0.9 · n(n−1)/2) | distinct, heavily tied (1–5) | 100, 250, 500, 1000, 2000, 4000 | all |
| large sparse | sparse | distinct, tied | 8000 … 20,000 | Kruskal and heap Prim; matrix Prim's matrix would need about 3.2 GB at n = 20,000 |
| adverse | complete; disconnected; chain; sparse and dense with all costs equal | as listed | 100 … 4000 | all |

**Controls:**
- Every algorithm gets the same graph object. Graphs come from seeds 0–4: the same
  (family, weights, n, seed) always gives the same graph, on any machine.
- Each graph gets one untimed warm-up run, then 7 timed runs with `time.perf_counter_ns`,
  and the median is reported.
- The garbage collector is disabled during each timed run.
- Peak memory is measured in a separate run under `tracemalloc`.
- Generating and loading graphs is never timed. Building each algorithm's own
  representation is timed, because it is part of its bound.

**Stopping limit:** 60 s, checked **after** each run. A pure-Python call can't be
interrupted safely, so a run that goes over is allowed to finish and is flagged
`timed_out`. Its time is kept as a lower bound. The remaining repeats are skipped, and so
are all larger n of that series.

**Outputs:**
- `data/raw/results.csv`: one row per (family, weights, n, seed, algorithm), with times,
  memory, totals and operation counts.
- `data/raw/results_environment.json`: machine, OS, CPU, RAM, Python version, timer
  details and the exact plan.
- `results/`: summary tables (`summary.md`, `fastest.md`) and figures, one per
  observation, all with labelled axes and units.

An interrupted run continues with `--resume`. The smoke test
`python3 src/run_experiments.py --plan quick --out data/quick/results.csv` runs the whole
pipeline in about 30 s. `data/quick/` is gitignored.

## Case study: fibre network for the NUST H-12 campus

21 campus sites are placed at real OpenStreetMap positions, with 58 candidate cable links
along nearby paths. All three algorithms find the same minimum: **5,688 m of cable**,
against 13,330 m to wire every site straight to the SEECS server room. A 7-site version
solved by hand (1,343 m) matches the program.

```bash
python3 src/case_study.py
python3 src/case_study.py --subset 0,1,5,8,9,15,19 --tag 7site
```

Data is in `case_study/h12/`. The report, chosen links and map are in
`case_study/output/`. Modelling, assumptions, validation and interpretation are in
`docs/case_study.md`. Link lengths are estimated as 1.3 × the straight-line distance, a stated
assumption and limitation explained in `docs/case_study.md` §2. To use surveyed lengths,
edit `length_m` in `case_study/h12/links.csv` and rerun.

## Interactive demo

```bash
python3 src/demo_server.py
```

This opens the demo in your browser. It works offline and needs only Python. Click a site to
watch Prim grow the network from it, switch to Kruskal, or play both side by side. Each
play runs the code in `src/mst/` on the current case-study files. **Sparse vs dense** makes new random graphs and times
the real algorithms on them while you watch. (Without the server, `demo/index.html` still
opens on its own: the maps replay saved steps, and that tab cannot run.) After changing the case-study data, rebuild
them with `python3 src/build_demo.py`.

**Real paths** replaces the estimated lengths with routes along OpenStreetMap roads and
footpaths, plus walkways traced from aerial images (`case_study/h12/traced_paths.json`).
Rebuild those with `python3 src/build_routes.py`. The report's results use the estimates.

The reasons behind the demo and the route measurements are in `docs/demo_decisions.md`.

## Repository layout

```
run_algorithm            wrapper: ./run_algorithm --algorithm <name> --input <file>
src/mst/                 graph model, generators, the three algorithms, disjoint sets,
                         checker, timing harness, algorithm registry
src/run_algorithm.py     run one or all algorithms on a graph file
src/run_experiments.py   the controlled experiment suite -> data/raw/
src/plot_results.py      raw results -> results/ (tables and figures)
src/generate_graphs.py   write seeded graphs to files
src/case_study.py        H-12 case study -> case_study/output/
src/build_routes.py      link lengths along real campus paths -> case_study/h12/links_routed.csv
src/demo_server.py       opens the demo and runs its live experiments
src/build_demo.py        recorded algorithm steps -> demo/data.js
tests/                   pytest suite and sample inputs (tests/inputs/)
docs/                    per-algorithm analysis and the case-study write-up
demo/                    interactive map demo (open index.html)
case_study/              case-study input data and validated output
data/raw/                raw experiment results and environment details (written by run_experiments)
results/                 generated tables and figures (written by plot_results)
report/                  final PDF report (added for submission)
```

## References

T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to Algorithms*,
4th ed., MIT Press, 2022: Chapter 19 (disjoint sets) and Chapter 21 (minimum spanning
trees). Map data © OpenStreetMap contributors (ODbL).
