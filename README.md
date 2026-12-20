# Minimum Spanning Trees

A Python project for finding a minimum-cost way to connect the vertices of a
weighted, undirected graph. The current implementation provides Kruskal's
algorithm, using a disjoint-set (union-find) structure. It also includes graph
generators and tools for measuring runtime and memory use.

## Project structure

- `src/mst/graph.py` defines the graph format and shared result type.
- `src/mst/disjoint_set.py` implements the union-find data structure.
- `src/mst/kruskal.py` implements Kruskal's algorithm, with a merge sort written in
  Python so all algorithms are compared in pure Python. Correctness and complexity:
  `docs/kruskal_analysis.md`.
- `src/mst/generators.py` creates repeatable sample graphs.
- `src/mst/timing.py` measures algorithm runtime and memory.
- `src/mst/registry.py` lists the algorithms available to the command-line tool.
- `src/generate_graphs.py` writes generated graphs to files.
- `src/run_algorithm.py` runs an algorithm on a graph file.
- `src/run_experiments.py` runs the controlled experiments and writes the raw results.
- `run_algorithm` is a small shell wrapper for the command-line tool.

## Run it

The project uses Python 3 and its standard library; no extra packages are
needed. From the project folder, generate a sample graph and run Kruskal:

```bash
python3 src/generate_graphs.py --family sparse --n 10 --seed 1 --out /tmp/mst-demo.txt
python3 src/run_algorithm.py --algorithm kruskal --input /tmp/mst-demo.txt
```

The output reports whether the graph is connected, the minimum spanning tree
or forest weight, timing, memory, and operation counts. To display the chosen
edges, add `--show-edges`. The `run_algorithm` shell wrapper can also be run
with `bash run_algorithm --algorithm kruskal --input /tmp/mst-demo.txt`.

## Graph input format

Graph files are plain text. The first non-comment line contains the vertex and
edge counts (`n m`); each following edge line contains two vertex labels and
a non-negative integer weight (`u v w`). Vertex labels are numbered from `0`
to `n - 1`. Blank lines and lines beginning with `#` are ignored.

Graph generation supports sparse, medium, dense, complete, chain, and
disconnected families, with distinct, tied, or equal edge weights. See
`python3 src/generate_graphs.py --help` and
`python3 src/run_algorithm.py --help` for all command-line options.

## Prim with an adjacency matrix, case study, and results (Muhammad Muqtasid)

- `src/mst/prim_matrix.py`: Prim's algorithm on an n × n cost matrix, Θ(n²) time and
  space. Registered automatically as `prim_matrix`, so
  `python3 src/run_algorithm.py --algorithm all --input <file>` compares it with Kruskal.
  Correctness and complexity: `docs/prim_matrix_analysis.md`.
- `src/case_study.py`: the NUST H-12 campus fibre-network case study (21 sites, positions
  from OpenStreetMap). It writes a report, the chosen links and a map to
  `case_study/output/`. Data and validation, including a 7-site hand check:
  `docs/case_study.md`.

  ```bash
  python3 src/case_study.py
  python3 src/case_study.py --subset 0,1,5,8,9,15,19 --tag 7site
  ```
- `src/plot_results.py`: turns a raw experiment CSV into summary tables and figures in
  `results/`. The column format is documented at the top of the file.
- Tests: `python3 -m pytest tests` (needs `pytest`; the plotting test also needs
  `matplotlib`, and one cross-check uses `networkx` if installed).

## Prim with a binary heap, output checker, and reference tests (Zayyan Ahmed)

- `src/mst/prim_heap.py`: Prim's algorithm on an adjacency list with a binary min-heap
  and lazy deletion, O(m log n) time and O(n + m) space. The heap is written in Python,
  not taken from `heapq`, to keep the comparison pure Python. Registered automatically as
  `prim_heap`. Correctness, complexity and the `heapq` decision:
  `docs/prim_heap_analysis.md`.
- `src/mst/checker.py`: checks any result without running an MST algorithm. It checks
  that the edges come from the input, contain no cycle and span every component, that
  the total and `connected` flag are right, and that the result is minimum (cycle
  property). `run_algorithm` runs it after every algorithm and prints `Checker : OK`.
- `tests/test_reference.py`: runs every registered algorithm against brute force over all
  spanning trees (up to 8 vertices), against NetworkX, and through the checker.

## Experiments

`src/run_experiments.py` runs every registered algorithm on seeded generated graphs and
writes one CSV row per (family, weights, n, seed, algorithm) to `data/raw/results.csv`,
with the machine and interpreter details in `data/raw/results_environment.json`. The plan
follows proposal §6 and §9: sparse, medium and dense graphs with distinct and tied costs
for n = 100 to 4000, sparse graphs up to n = 20,000 without matrix Prim, and the adverse
cases (complete, disconnected, chain, and equal costs). It uses 5 seeds, 7 timed runs per
graph and a 60 s limit. The limit is checked after each run, and once a run goes over it,
the larger sizes of that series are skipped.

```bash
python3 src/run_experiments.py --plan quick --out data/quick/results.csv   # smoke test, ~30 s
python3 src/run_experiments.py                                            # full plan, several hours
python3 src/run_experiments.py --resume                                   # continue after an interruption
python3 src/plot_results.py --input data/raw/results.csv --out-dir results
```

`data/raw/` and `results/` are committed, because the submission must include the raw
results and figures. `data/quick/` is ignored.
