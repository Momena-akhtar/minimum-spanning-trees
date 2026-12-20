#!/usr/bin/env python3
"""Run the controlled experiments and write one raw CSV row per measurement.

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.

What is measured (proposal sections 6 and 9)
--------------------------------------------
Every registered algorithm (src/mst/registry.py) is run on the same seeded
graphs from src/mst/generators.py. One CSV row is written per
(family, weights, n, seed, algorithm), in the format documented at the top of
src/plot_results.py, so the results feed straight into the plotting script.

The full plan (``--plan full``, the default):

    main       sparse, medium, dense  x  distinct, tied   n = 100 ... 4000   all algorithms
    large      sparse                 x  distinct, tied   n = 8000 ... 20000 all but prim_matrix
               (the n x n matrix needs about 8n^2 bytes: 3.2 GB at n = 20,000)
    adverse    complete  distinct                         n = 500 ... 4000   all algorithms
               disconnected, chain  distinct              n = 100 ... 4000   all algorithms
               sparse, dense  equal                       n = 100 ... 4000   all algorithms

5 seeds per setting, 7 timed runs per graph (median reported) and one separate
peak-memory run, all done by mst.timing.measure.

Stopping limit
--------------
The 60 s limit is checked AFTER each run, not during it: a pure-Python call
cannot be interrupted safely, so a run that goes over is allowed to finish,
its time is kept as a lower bound and the row is flagged timed_out=1. The
remaining repeats of that graph are skipped, and so are all larger n of the
same (family, weights, algorithm) series, for every seed.

Checks done while running (outside the timed runs)
---------------------------------------------------
Every result is checked by src/mst/checker.py: the edges come from the input,
contain no cycle and span every component, and the total and ``connected``
flag are right. For n <= CHECK_OPTIMALITY_MAX_N the checker also proves the
tree is minimum with the cycle property (O(n^2 + m), too slow beyond that).
In addition, all algorithms must report the same total weight and ``connected``
flag on each graph. Any failure is printed and counted, and the program exits
with status 1 at the end, so a wrong result cannot go unnoticed.

Output
------
    <out>                         raw results CSV (default data/raw/results.csv)
    <out stem>_environment.json   timing.environment_info() plus the plan and options

Rows are flushed as soon as they are measured. With --resume, rows already in
the CSV are kept and their settings are skipped, so an interrupted run can be
continued.

Usage
-----
    python3 src/run_experiments.py                      # full plan, several hours
    python3 src/run_experiments.py --plan quick         # smoke test, under a minute
    python3 src/run_experiments.py --resume             # continue an interrupted run
    python3 src/plot_results.py --input data/raw/results.csv --out-dir results
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from mst.checker import check_result
from mst.generators import make_graph
from mst.registry import ALGORITHMS
from mst.timing import (DEFAULT_REPEATS, DEFAULT_TIME_LIMIT_S, environment_info, format_ns,
                        measure)

BASE_COLUMNS = ["family", "weights", "n", "m", "seed", "algorithm", "runs", "median_ns",
                "min_ns", "max_ns", "peak_memory_bytes", "timed_out", "total_weight",
                "connected"]

MAIN_SIZES = (100, 250, 500, 1000, 2000, 4000)
LARGE_SIZES = (8000, 12000, 16000, 20000)
COMPLETE_SIZES = (500, 1000, 2000, 4000)
CHECK_OPTIMALITY_MAX_N = 2000   # same cut-off as run_algorithm.py


@dataclass(frozen=True)
class Series:
    """One experiment series: a family and weight mode, run over increasing n."""
    family: str
    weights: str
    sizes: tuple[int, ...]
    exclude: tuple[str, ...] = ()      # algorithms left out of this series
    group: str = "main"                # label only, saved in the environment file


def full_plan() -> list[Series]:
    plan: list[Series] = []
    for family in ("sparse", "medium", "dense"):
        for weights in ("distinct", "tied"):
            plan.append(Series(family, weights, MAIN_SIZES))
    for weights in ("distinct", "tied"):
        plan.append(Series("sparse", weights, LARGE_SIZES, exclude=("prim_matrix",), group="large"))
    plan.append(Series("complete", "distinct", COMPLETE_SIZES, group="adverse"))
    plan.append(Series("disconnected", "distinct", MAIN_SIZES, group="adverse"))
    plan.append(Series("chain", "distinct", MAIN_SIZES, group="adverse"))
    plan.append(Series("sparse", "equal", MAIN_SIZES, group="adverse"))
    plan.append(Series("dense", "equal", MAIN_SIZES, group="adverse"))
    return plan


def quick_plan() -> list[Series]:
    """Every family and weight mode at small sizes: checks the pipeline end to end."""
    small = (50, 100, 200)
    plan = [Series(f, w, small) for f in ("sparse", "medium", "dense") for w in ("distinct", "tied")]
    plan.append(Series("sparse", "distinct", (400,), exclude=("prim_matrix",), group="large"))
    plan += [Series("complete", "distinct", small, group="adverse"),
             Series("disconnected", "distinct", small, group="adverse"),
             Series("chain", "distinct", small, group="adverse"),
             Series("sparse", "equal", small, group="adverse"),
             Series("dense", "equal", small, group="adverse")]
    return plan


PLANS = {"full": full_plan, "quick": quick_plan}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="run_experiments", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", choices=PLANS, default="full", help="experiment plan (default full)")
    p.add_argument("--out", type=Path, default=Path("data/raw/results.csv"),
                   help="raw results CSV (default data/raw/results.csv)")
    p.add_argument("--seeds", type=int, default=5, help="seeds per setting (default 5)")
    p.add_argument("--repeats", type=int, default=DEFAULT_REPEATS,
                   help=f"timed runs per graph (default {DEFAULT_REPEATS})")
    p.add_argument("--time-limit", type=float, default=DEFAULT_TIME_LIMIT_S,
                   help=f"seconds; see 'Stopping limit' above (default {DEFAULT_TIME_LIMIT_S:g})")
    p.add_argument("--algorithms", nargs="+", choices=list(ALGORITHMS), default=list(ALGORITHMS),
                   help="restrict to these algorithms (default: all registered)")
    p.add_argument("--families", nargs="+", help="restrict to these families")
    p.add_argument("--max-n", type=int, help="skip sizes above this n")
    p.add_argument("--no-memory", action="store_true", help="skip the peak-memory run")
    p.add_argument("--resume", action="store_true",
                   help="keep the existing CSV and skip settings it already contains")
    args = p.parse_args(argv)
    if args.seeds < 1 or args.repeats < 1:
        p.error("--seeds and --repeats must be at least 1")
    return args


def op_columns(algorithms: list[str]) -> list[str]:
    """op_<name> columns for every counter any selected algorithm reports.

    Found by running each algorithm once on a tiny graph, so a new algorithm's
    counters are picked up without editing this file.
    """
    g = make_graph("sparse", 8, seed=0)
    names: list[str] = []
    for name in algorithms:
        for key in ALGORITHMS[name](g.n, g.edges).ops:
            if key not in names:
                names.append(key)
    return [f"op_{k}" for k in names]


def load_existing(path: Path) -> tuple[set[tuple[str, str, int, int, str]], set[tuple[str, str, str]], int]:
    """Settings already measured, series that already timed out, and the largest n of each."""
    done: set[tuple[str, str, int, int, str]] = set()
    timed_out: set[tuple[str, str, str]] = set()
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["family"], row["weights"], int(row["n"]), int(row["seed"]), row["algorithm"])
            done.add(key)
            if row.get("timed_out", "").strip().lower() in ("1", "true"):
                timed_out.add((row["family"], row["weights"], row["algorithm"]))
    return done, timed_out, len(done)


def make_row(series: Series, seed: int, meas) -> dict[str, object]:
    r = meas.result
    return dict(family=series.family, weights=series.weights, n=meas.n, m=meas.m, seed=seed,
                algorithm=meas.algorithm, runs=len(meas.run_times_ns), median_ns=meas.median_ns,
                min_ns=meas.min_ns, max_ns=meas.max_ns,
                peak_memory_bytes="" if meas.peak_memory_bytes is None else meas.peak_memory_bytes,
                timed_out=int(meas.timed_out), total_weight=r.total_weight,
                connected=int(r.connected), **{f"op_{k}": v for k, v in r.ops.items()})


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    plan = PLANS[args.plan]()
    if args.families:
        plan = [s for s in plan if s.family in args.families]
    algorithms = [a for a in ALGORITHMS if a in args.algorithms]   # registry order

    columns = BASE_COLUMNS + op_columns(algorithms)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    done: set = set()
    stopped: set[tuple[str, str, str]] = set()     # (family, weights, algorithm) past the limit
    if args.resume and args.out.exists():
        done, stopped, count = load_existing(args.out)
        print(f"resuming: {count} rows already in {args.out}")
        with args.out.open(newline="") as fh:
            existing_cols = next(csv.reader(fh), [])
        if existing_cols != columns:
            print(f"error: {args.out} has different columns; cannot resume", file=sys.stderr)
            return 2
        fh_out = args.out.open("a", newline="")
        writer = csv.DictWriter(fh_out, fieldnames=columns)
    else:
        fh_out = args.out.open("w", newline="")
        writer = csv.DictWriter(fh_out, fieldnames=columns)
        writer.writeheader()

    env = environment_info()
    env["plan"] = args.plan
    env["options"] = {"seeds": args.seeds, "repeats": args.repeats,
                      "time_limit_s": args.time_limit, "measure_memory": not args.no_memory,
                      "algorithms": algorithms, "max_n": args.max_n}
    env["series"] = [dict(group=s.group, family=s.family, weights=s.weights, sizes=list(s.sizes),
                          exclude=list(s.exclude)) for s in plan]
    env_path = args.out.with_name(args.out.stem + "_environment.json")
    env_path.write_text(json.dumps(env, indent=2) + "\n")
    print(f"environment: {env['cpu_model']}, Python {env['python_version']}, {env['os']}")
    print(f"writing {args.out} and {env_path}")

    failures = 0
    rows = 0
    started = time.perf_counter()
    try:
        for series in plan:
            algos = [a for a in algorithms if a not in series.exclude]
            for n in series.sizes:
                if args.max_n is not None and n > args.max_n:
                    continue
                for seed in range(args.seeds):
                    todo = [a for a in algos
                            if (series.family, series.weights, a) not in stopped
                            and (series.family, series.weights, n, seed, a) not in done]
                    if not todo:
                        continue
                    graph = make_graph(series.family, n, seed=seed, weights=series.weights)
                    results: dict[str, tuple[int, bool]] = {}
                    for name in todo:
                        meas = measure(ALGORITHMS[name], graph.n, graph.edges, name=name,
                                       repeats=args.repeats, measure_memory=not args.no_memory,
                                       time_limit_s=args.time_limit)
                        writer.writerow(make_row(series, seed, meas))
                        fh_out.flush()
                        rows += 1
                        results[name] = (meas.result.total_weight, meas.result.connected)
                        problems = check_result(graph.n, graph.edges, meas.result,
                                                optimality=n <= CHECK_OPTIMALITY_MAX_N)
                        if problems:
                            failures += 1
                            print(f"ERROR: checker rejected {name} on {graph.name}: {problems[:3]}",
                                  file=sys.stderr, flush=True)
                        flag = "  TIMED OUT: larger n skipped" if meas.timed_out else ""
                        print(f"{series.family:>12} {series.weights:>8} n={n:<6} seed={seed} "
                              f"{name:<12} {format_ns(meas.median_ns):>12}{flag}", flush=True)
                        if meas.timed_out:
                            stopped.add((series.family, series.weights, name))
                    if len(set(results.values())) > 1:
                        failures += 1
                        print(f"ERROR: algorithms disagree on {graph.name}: {results}",
                              file=sys.stderr, flush=True)
    except KeyboardInterrupt:
        print("\ninterrupted: rows so far are saved; continue with --resume", file=sys.stderr)
        return 130
    finally:
        fh_out.close()

    elapsed = time.perf_counter() - started
    print(f"done: {rows} rows in {elapsed / 60:.1f} min")
    if failures:
        print(f"ERROR: {failures} failed check(s); see the messages above", file=sys.stderr)
        return 1
    print(f"next: python3 src/plot_results.py --input {args.out} --out-dir results")
    return 0


if __name__ == "__main__":
    sys.exit(main())
