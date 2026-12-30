# Demo and campus routes: decisions and reasons

What was decided while building the interactive demo (`demo/`, `src/demo_server.py`,
`src/build_demo.py`) and the campus routes (`src/build_routes.py`), and why. The routing
method and its results are in [`case_study.md`](case_study.md), section 8.

## Campus data

| Decision | Why |
|---|---|
| Keep the 1.3 × straight-line estimates as the main result (5,688 m) | The report, hand check and figures use them. The routed lengths are a check, in a separate file (`links_routed.csv`). |
| Try real paths again | The first attempt used a smaller OpenStreetMap extract and gave unrealistic detours. The fuller extract of 30 December 2026 gives SADA–ASAB as 99 m instead of 555 m. |
| Trace four missing stretches by eye from aerial images | They are absent from OpenStreetMap but affect the tree. `traced_paths.json` records how sure we are of each. A team member confirmed the staircase to the gym; its exact line is approximate. |
| Use path junctions only to measure distance, never as vertices | An MST must reach every vertex, so it would have to reach every junction. Making them optional is the Steiner tree problem, which is NP-hard. |
| Let cable reach a path up to 30 m further away than the nearest one | A site is one point in the middle of its building. A small allowance forces all cable through one side. The result depends on this: 5 m gives 7,367 m and 15 shared links, 30 m gives 5,560 m and 19, 50 m gives 5,262 m and 20. |
| Correct two statements in the case study | The 1.3 factor leaves the tree unchanged only if every link has the same detour, which is not true of real paths. Missing walkways were also not a good enough reason to rule out routing. |

## How the demo works

| Decision | Why |
|---|---|
| Run the Python code in `src/mst/`; no JavaScript version of the algorithms | A second version could behave differently and would not be the code the report analyses. |
| A small local server (`src/demo_server.py`) | A browser cannot run the Python code itself. The server uses only the standard library, works offline and accepts connections only from the same computer. |
| Read the campus files and run the algorithms again for each new play | The map shows the result for the data as it is now. Change a length in `links.csv`, play again, and the tree follows. |
| Keep saved steps in `demo/data.js` | They let `demo/index.html` open without the server. In that case the maps replay saved steps, and the live experiments do not run. |
| Start Prim from any site by swapping labels | `prim_matrix` always starts at vertex 0. Swapping the chosen site with 0, then swapping back, leaves the algorithm untouched. |
| No start site for Kruskal | It has none: it takes the cheapest link anywhere, so separate pieces grow and merge. |

## What the page shows

| Decision | Why |
|---|---|
| A flat map, not 3D | Site names and lengths stay readable on a projector. |
| Turn the map 31.6° and add a north arrow | The campus is a tilted square. Turned, all of it fits on screen at a larger size than with north up. |
| Orange on blue | Strong contrast on a projector, and it does not rely on telling red from green. |
| Labels and numbers, very little text | Explanations are left to the presenter. |
| "Links checked" and "links ruled out" under the side-by-side maps | They show the two algorithms working differently towards the same total. Kruskal's sorting is not included in these counts. |
| Count links without "of 20" | The total is always n − 1 = 20 for 21 sites, so it says nothing about the run. |
| Line widths in map units, not `vector-effect: non-scaling-stroke` | That setting cut playback from about 70 to 25 frames per second. |

## Sparse vs dense

| Decision | Why |
|---|---|
| Random graphs, not the campus | The campus has 21 sites, and every algorithm finishes in under 0.2 ms. Differences only show on large graphs. |
| Live runs, not the saved results | The times belong to the computer in front of the audience. |
| 500, 1,000 or 2,000 vertices | At 4,000, some dense Kruskal runs passed the 60 s limit in our experiments. |
| Run one algorithm at a time, on one fast core (Linux only) | Parallel runs would slow each other down, and laptops mix fast and slow cores. |
| Time each algorithm once per press | It keeps a run short enough to watch. The report's method (a warm-up, then the median of 7 runs) is the more reliable measurement. |
| Highlight every time within 10% of the best | Gaps that small can change from run to run. |
| Show operation counts next to times | Counts depend on the graph and the algorithm, not on the computer. |
| Draw a 40-vertex example beside each run | A graph with 449,550 edges cannot be drawn usefully. The drawing shows the kind of work being done. It is paced by earlier timings; the clock and bars are live. |

## Times differ between computers

The report was timed on an i7-8665U with Python 3.14, where matrix Prim was fastest on dense
graphs. On an i5-13420H with Python 3.12, on battery in power-saver mode, heap Prim was faster
in most dense runs. With 1,000 vertices, three live runs in a row gave:

| Dense, 1,000 vertices | Report (median) | Second laptop (three live runs) |
|---|---|---|
| Kruskal | 2,439 ms | 2,209–2,290 ms |
| Prim, heap | 631 ms | 554–585 ms |
| Prim, matrix | 480 ms | 623–654 ms |

- **Same on both:** Kruskal was clearly slowest on dense graphs and matrix Prim on sparse ones.
  Matrix Prim scanned exactly n(n − 1)/2 cells every time.
- **Different:** the order of the two Prims on dense graphs.
- **Not known:** the cause. The processor, Python version and power mode all differed, and we
  did not test them separately.
