# Minimum Spanning Trees

A Python project for finding a minimum-cost way to connect the vertices of a
weighted, undirected graph. The current implementation provides Kruskal's
algorithm, using a disjoint-set (union-find) structure. It also includes graph
generators and tools for measuring runtime and memory use.

## Project structure

- `src/mst/graph.py` defines the graph format and shared result type.
- `src/mst/disjoint_set.py` implements the union-find data structure.
- `src/mst/kruskal.py` implements Kruskal's algorithm.
- `src/mst/generators.py` creates repeatable sample graphs.
- `src/mst/timing.py` measures algorithm runtime and memory.
- `src/mst/registry.py` lists the algorithms available to the command-line tool.
- `src/generate_graphs.py` writes generated graphs to files.
- `src/run_algorithm.py` runs an algorithm on a graph file.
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
