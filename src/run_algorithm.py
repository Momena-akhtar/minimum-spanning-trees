#!/usr/bin/env python3
"""Run one MST algorithm (or all of them) on a graph file and report the result.

Standard command-line form required by the project brief:

    ./run_algorithm --algorithm <name> --input <file>
    python3 src/run_algorithm.py --algorithm kruskal --input tests/inputs/clrs_21_1.txt

The report identifies the algorithm, input size, result summary, median
execution time and peak memory. Use --algorithm all to run every registered
algorithm on the same input and confirm that they agree on the total weight.
Every result is then checked by src/mst/checker.py (structure always; the
cycle-property optimality test too when n <= CHECK_OPTIMALITY_MAX_N), outside
the timed runs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mst.checker import check_result
from mst.graph import GraphFormatError, MSTResult, read_graph
from mst.registry import ALGORITHMS, get_algorithm
from mst.timing import (DEFAULT_REPEATS, DEFAULT_TIME_LIMIT_S, Measurement, format_bytes,
                        format_ns, measure)

CHECK_OPTIMALITY_MAX_N = 2000   # the optimality test is O(n^2): skip it on larger inputs


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="run_algorithm", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--algorithm", required=True, choices=[*ALGORITHMS, "all"],
                   help="algorithm to run, or 'all'")
    p.add_argument("--input", required=True, type=Path, help="graph file (see src/mst/graph.py)")
    p.add_argument("--repeats", type=int, default=DEFAULT_REPEATS,
                   help=f"timed runs; the median is reported (default {DEFAULT_REPEATS})")
    p.add_argument("--time-limit", type=float, default=DEFAULT_TIME_LIMIT_S,
                   help=f"stop repeating after a run longer than this many seconds (default {DEFAULT_TIME_LIMIT_S:g})")
    p.add_argument("--no-memory", action="store_true", help="skip the peak-memory measurement run")
    p.add_argument("--show-edges", action="store_true", help="print the chosen edges")
    p.add_argument("--output", type=Path,
                   help="write the chosen edges to this file (one 'u v w' per line)")
    return p.parse_args(argv)


def describe(result: MSTResult) -> str:
    if result.connected:
        return f"spanning tree with {len(result.edges)} edges"
    return (f"GRAPH IS DISCONNECTED ({result.components} components): no spanning tree exists; "
            f"minimum spanning forest has {len(result.edges)} edges")


def report(path: Path, meas: Measurement, show_edges: bool) -> None:
    r = meas.result
    runs = len(meas.run_times_ns)
    print(f"Algorithm      : {meas.algorithm}")
    print(f"Input          : {path}")
    print(f"Vertices (n)   : {meas.n}")
    print(f"Edges (m)      : {meas.m}")
    print(f"Result         : {describe(r)}")
    print(f"Total weight   : {r.total_weight}")
    print(f"Median time    : {format_ns(meas.median_ns)}  over {runs} run(s) "
          f"[min {format_ns(meas.min_ns)}, max {format_ns(meas.max_ns)}]")
    if meas.timed_out:
        print("                 (stopped early: a run exceeded the time limit)")
    if meas.peak_memory_bytes is not None:
        print(f"Peak memory    : {format_bytes(meas.peak_memory_bytes)}  (tracemalloc, separate run)")
    if r.ops:
        print("Operations     : " + ", ".join(f"{k}={v}" for k, v in r.ops.items()))
    if show_edges:
        print("Edges chosen   :")
        for u, v, w in r.edges:
            print(f"    {u} - {v}  (cost {w})")


def write_edges(path: Path, result: MSTResult) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        fh.write(f"# algorithm={result.algorithm} n={result.n} connected={result.connected} "
                 f"total_weight={result.total_weight}\n")
        fh.writelines(f"{u} {v} {w}\n" for u, v, w in result.edges)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        graph = read_graph(args.input)            # loading is NOT timed
    except (OSError, GraphFormatError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    names = list(ALGORITHMS) if args.algorithm == "all" else [args.algorithm]
    totals: dict[str, int] = {}
    failed = False
    for i, name in enumerate(names):
        if i:
            print()
        meas = measure(get_algorithm(name), graph.n, graph.edges, name=name,
                       repeats=args.repeats, measure_memory=not args.no_memory,
                       time_limit_s=args.time_limit)
        report(args.input, meas, args.show_edges)
        optimality = graph.n <= CHECK_OPTIMALITY_MAX_N
        problems = check_result(graph.n, graph.edges, meas.result, optimality=optimality)
        if problems:
            failed = True
            print("Checker        : FAILED")
            for p in problems[:10]:
                print(f"    {p}")
        else:
            print("Checker        : OK (" + ("structure and optimality" if optimality
                                             else f"structure only; optimality skipped for n > {CHECK_OPTIMALITY_MAX_N}") + ")")
        totals[name] = meas.result.total_weight
        if args.output:
            out = args.output if len(names) == 1 else args.output.with_stem(f"{args.output.stem}_{name}")
            write_edges(out, meas.result)
            print(f"Edges written  : {out}")

    if len(names) > 1:
        print()
        if len(set(totals.values())) == 1:
            print(f"Cross-check    : all {len(names)} algorithms agree, total weight {next(iter(totals.values()))}")
        else:
            print(f"Cross-check    : MISMATCH {totals}")
            return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
