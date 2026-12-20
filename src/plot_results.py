#!/usr/bin/env python3
"""Turn raw experiment results into summary tables and figures.

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.

Input: raw results CSV, one row per (family, weights, n, seed, algorithm)
-----------------------------------------------------------------------
Required columns
    family             generator family: sparse, medium, dense, complete, chain, disconnected
    weights            distinct, tied or equal
    n, m               vertices and edges of the graph
    seed               generator seed
    algorithm          kruskal, prim_heap or prim_matrix
    median_ns          median run time of that graph in nanoseconds (timing.Measurement.median_ns)
Optional columns (used when present)
    min_ns, max_ns, runs, peak_memory_bytes, timed_out (0/1 or True/False),
    total_weight, connected, and any number of operation counters named op_<name>
    (e.g. op_cells_scanned, op_key_updates, op_find_steps)

The experiment driver writes this file. Each row corresponds to one
mst.timing.Measurement, so a driver can produce it with:

    row = dict(family=..., weights=..., n=meas.n, m=meas.m, seed=..., algorithm=meas.algorithm,
               runs=len(meas.run_times_ns), median_ns=meas.median_ns, min_ns=meas.min_ns,
               max_ns=meas.max_ns, peak_memory_bytes=meas.peak_memory_bytes,
               timed_out=meas.timed_out, total_weight=meas.result.total_weight,
               connected=meas.result.connected,
               **{f"op_{k}": v for k, v in meas.result.ops.items()})

Aggregation
-----------
Rows are grouped by (family, weights, n, algorithm). Across the seeds of a group the
figures use the MEDIAN of the per-graph medians, and the error band shows the
fastest and slowest seed. Rows flagged timed_out are kept in the tables but left
out of the curves, because their time is a lower bound, not a measurement.

Output (default: results/)
--------------------------
    summary.csv / summary.md        one row per group: time, memory, agreement of totals
    fastest.md                      fastest algorithm for every (family, weights, n)
    figures/time_vs_n_<weights>.png       time against n, one panel per density family
    figures/time_by_family.png            per algorithm, how much the density changes its time
    figures/normalised_time.png           time divided by the established bound
    figures/memory_vs_n.png               peak memory against n
    figures/ties_effect.png               distinct vs heavily tied costs
    figures/adverse_cases.png             complete / chain / disconnected / equal-cost graphs
    figures/op_<name>.png                 one per operation counter present

Usage
-----
    python src/plot_results.py --input data/raw/results.csv --out-dir results
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

DENSITY_FAMILIES = ("sparse", "medium", "dense")
ADVERSE_FAMILIES = ("complete", "chain", "disconnected")
ALGO_ORDER = ("kruskal", "prim_heap", "prim_matrix")
ALGO_LABEL = {"kruskal": "Kruskal (disjoint sets)", "prim_heap": "Prim (binary heap)",
              "prim_matrix": "Prim (adjacency matrix)"}
ALGO_STYLE = {"kruskal": dict(color="#1f77b4", marker="o"),
              "prim_heap": dict(color="#2ca02c", marker="s"),
              "prim_matrix": dict(color="#d62728", marker="^")}
FAMILY_LABEL = {"sparse": "sparse (m ≈ 4n)", "medium": "medium (m ≈ n√n)",
                "dense": "near-complete (m ≈ 0.9·n(n−1)/2)", "complete": "complete",
                "chain": "chain (m = n − 1)", "disconnected": "disconnected"}


# --------------------------------------------------------------------------- loading

@dataclass
class Group:
    """All seeds of one (family, weights, n, algorithm) setting."""
    family: str
    weights: str
    n: int
    algorithm: str
    m: list[int] = field(default_factory=list)
    times: list[float] = field(default_factory=list)          # per-seed medians, ns (not timed out)
    memory: list[float] = field(default_factory=list)
    totals: list[int] = field(default_factory=list)
    timed_out: int = 0
    seeds: int = 0
    ops: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))

    @property
    def median_ns(self) -> float | None:
        return statistics.median(self.times) if self.times else None

    @property
    def mean_m(self) -> float:
        return statistics.mean(self.m)


def _truthy(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes")


def load(path: Path) -> dict[tuple[str, str, int, str], Group]:
    groups: dict[tuple[str, str, int, str], Group] = {}
    with path.open(newline="") as fh:
        reader = csv.DictReader(fh)
        required = {"family", "weights", "n", "m", "seed", "algorithm", "median_ns"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"error: {path} lacks column(s) {sorted(missing)}")
        for row in reader:
            key = (row["family"], row["weights"], int(row["n"]), row["algorithm"])
            g = groups.setdefault(key, Group(*key))
            g.seeds += 1
            g.m.append(int(row["m"]))
            if row.get("total_weight", "") != "":
                g.totals.append(int(float(row["total_weight"])))
            if row.get("timed_out") and _truthy(row["timed_out"]):
                g.timed_out += 1
                continue
            g.times.append(float(row["median_ns"]))
            if row.get("peak_memory_bytes", "") not in ("", "None"):
                g.memory.append(float(row["peak_memory_bytes"]))
            for col, val in row.items():
                if col.startswith("op_") and val not in ("", None):
                    g.ops[col[3:]].append(float(val))
    return groups


def algorithms_in(groups) -> list[str]:
    present = {k[3] for k in groups}
    return [a for a in ALGO_ORDER if a in present] + sorted(present - set(ALGO_ORDER))


def series(groups, family, weights, algorithm, value="time"):
    """Sorted (n, median, low, high) points for one curve."""
    pts = []
    for (f, w, n, a), g in groups.items():
        if (f, w, a) != (family, weights, algorithm):
            continue
        vals = g.times if value == "time" else g.memory if value == "memory" else g.ops.get(value, [])
        if vals:
            pts.append((n, statistics.median(vals), min(vals), max(vals)))
    return sorted(pts)


# --------------------------------------------------------------------------- tables

def write_tables(groups, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    keys = sorted(groups, key=lambda k: (k[0], k[1], k[2], ALGO_ORDER.index(k[3]) if k[3] in ALGO_ORDER else 9))

    # Do the algorithms agree on every graph setting? (compare the totals per seed position)
    agree: dict[tuple[str, str, int], bool] = {}
    by_setting = defaultdict(list)
    for k in keys:
        by_setting[k[:3]].append(groups[k].totals)
    for setting, lists in by_setting.items():
        lists = [t for t in lists if t]
        agree[setting] = all(t == lists[0] for t in lists) if lists else True

    with (out_dir / "summary.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "weights", "n", "mean_m", "algorithm", "seeds", "timed_out",
                    "median_ms", "fastest_seed_ms", "slowest_seed_ms", "median_peak_mib", "totals_agree"])
        for k in keys:
            g = groups[k]
            med = g.median_ns
            w.writerow([g.family, g.weights, g.n, round(g.mean_m), g.algorithm, g.seeds, g.timed_out,
                        f"{med / 1e6:.4f}" if med is not None else "",
                        f"{min(g.times) / 1e6:.4f}" if g.times else "",
                        f"{max(g.times) / 1e6:.4f}" if g.times else "",
                        f"{statistics.median(g.memory) / 2**20:.3f}" if g.memory else "",
                        agree[k[:3]]])

    lines = ["| family | weights | n | m | algorithm | median time (ms) | peak memory (MiB) | seeds (timed out) | totals agree |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        g = groups[k]
        time_ms = f"{g.median_ns / 1e6:.3f}" if g.times else "—"
        mem_mib = f"{statistics.median(g.memory) / 2**20:.2f}" if g.memory else "—"
        lines.append(f"| {g.family} | {g.weights} | {g.n} | {round(g.mean_m)} | {g.algorithm} | "
                     f"{time_ms} | {mem_mib} | {g.seeds} ({g.timed_out}) | "
                     f"{'yes' if agree[k[:3]] else '**NO**'} |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Fastest algorithm per setting: the answer to "which algorithm under which conditions".
    rows = ["| family | weights | n | m | fastest | runner-up (slower by) |", "|---|---|---|---|---|---|"]
    for setting in sorted(by_setting):
        timed = sorted((groups[(*setting, a)].median_ns, a) for a in algorithms_in(groups)
                       if (*setting, a) in groups and groups[(*setting, a)].median_ns is not None)
        if not timed:
            continue
        m = round(groups[(*setting, timed[0][1])].mean_m)
        second = f"{timed[1][1]} (×{timed[1][0] / timed[0][0]:.2f})" if len(timed) > 1 else "—"
        rows.append(f"| {setting[0]} | {setting[1]} | {setting[2]} | {m} | **{timed[0][1]}** | {second} |")
    (out_dir / "fastest.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- figures

def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 150, "axes.grid": True, "grid.alpha": 0.3,
                         "font.size": 9, "legend.fontsize": 8})
    return plt


def _log_x(ax):
    """Log-scaled n axis with plain-number tick labels (100, 200, 1000, ...)."""
    from matplotlib.ticker import LogLocator, NullFormatter, ScalarFormatter
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())


def _curve(ax, pts, label, scale=1.0, **style):
    if not pts:
        return
    xs = [p[0] for p in pts]
    ax.plot(xs, [p[1] / scale for p in pts], label=label, lw=1.6, ms=4, **style)
    if len(pts) > 1:
        ax.fill_between(xs, [p[2] / scale for p in pts], [p[3] / scale for p in pts],
                        color=style.get("color"), alpha=0.15, lw=0)


def _save(fig, path: Path, made: list[Path]) -> None:
    fig.tight_layout()
    fig.savefig(path)
    made.append(path)


def figure_time_vs_n(plt, groups, algos, weights, path, made):
    fams = [f for f in DENSITY_FAMILIES if any(k[0] == f and k[1] == weights for k in groups)]
    if not fams:
        return
    fig, axes = plt.subplots(1, len(fams), figsize=(4.2 * len(fams), 3.6), squeeze=False)
    for ax, fam in zip(axes[0], fams):
        for a in algos:
            _curve(ax, series(groups, fam, weights, a), ALGO_LABEL.get(a, a), scale=1e6, **ALGO_STYLE.get(a, {}))
        _log_x(ax)
        ax.set_yscale("log")
        ax.set_title(FAMILY_LABEL[fam])
        ax.set_xlabel("vertices n (log scale)")
        ax.set_ylabel("median run time (ms, log scale)")
        ax.legend()
    fig.suptitle(f"Run time against graph size, {weights} edge costs\n"
                 f"(median over seeds; band = fastest to slowest seed)")
    _save(fig, path, made)


def figure_time_by_family(plt, groups, algos, path, made):
    fig, axes = plt.subplots(1, len(algos), figsize=(4.2 * len(algos), 3.6), squeeze=False, sharey=True)
    colours = {"sparse": "#17becf", "medium": "#bcbd22", "dense": "#8c564b"}
    for ax, a in zip(axes[0], algos):
        for fam in DENSITY_FAMILIES:
            _curve(ax, series(groups, fam, "distinct", a), FAMILY_LABEL[fam], scale=1e6,
                   color=colours[fam], marker="o")
        _log_x(ax)
        ax.set_yscale("log")
        ax.set_title(ALGO_LABEL.get(a, a))
        ax.set_xlabel("vertices n (log scale)")
        ax.set_ylabel("median run time (ms, log scale)")
        ax.legend()
    fig.suptitle("Effect of edge density on each algorithm (distinct costs)\n"
                 "matrix Prim's scan does not depend on m; the others' cost grows with m")
    _save(fig, path, made)


def _bound(algorithm: str, n: int, m: float) -> float:
    """The established worst-case bound of each algorithm, without constants."""
    if algorithm == "prim_matrix":
        return n * n
    if algorithm == "kruskal":
        return m * math.log2(max(m, 2))
    return m * math.log2(max(n, 2))           # prim_heap: O(m log n)


def figure_normalised(plt, groups, algos, path, made):
    fams = [f for f in DENSITY_FAMILIES if any(k[0] == f and k[1] == "distinct" for k in groups)]
    if not fams:
        return
    fig, axes = plt.subplots(1, len(algos), figsize=(4.2 * len(algos), 3.6), squeeze=False)
    colours = {"sparse": "#17becf", "medium": "#bcbd22", "dense": "#8c564b"}
    for ax, a in zip(axes[0], algos):
        for fam in fams:
            pts = []
            for (f, w, n, alg), g in groups.items():
                if (f, w, alg) == (fam, "distinct", a) and g.times:
                    pts.append((n, g.median_ns / _bound(a, n, g.mean_m)))
            pts.sort()
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=4,
                        color=colours[fam], label=FAMILY_LABEL[fam])
        bound = {"prim_matrix": "n²", "kruskal": "m log m", "prim_heap": "m log n"}.get(a, "bound")
        _log_x(ax)
        ax.set_title(f"{ALGO_LABEL.get(a, a)}: time / ({bound})")
        ax.set_xlabel("vertices n (log scale)")
        ax.set_ylabel(f"ns per unit of {bound}")
        ax.set_ylim(bottom=0)
        ax.legend()
    fig.suptitle("Run time divided by the established bound\n"
                 "(a roughly flat line is consistent with the bound; it is not a proof of it)")
    _save(fig, path, made)


def figure_memory(plt, groups, algos, path, made):
    fams = [f for f in DENSITY_FAMILIES if any(k[0] == f and groups[k].memory for k in groups)]
    if not fams:
        return
    fig, axes = plt.subplots(1, len(fams), figsize=(4.2 * len(fams), 3.6), squeeze=False)
    for ax, fam in zip(axes[0], fams):
        for a in algos:
            _curve(ax, series(groups, fam, "distinct", a, "memory"), ALGO_LABEL.get(a, a),
                   scale=2**20, **ALGO_STYLE.get(a, {}))
        _log_x(ax)
        ax.set_yscale("log")
        ax.set_title(FAMILY_LABEL[fam])
        ax.set_xlabel("vertices n (log scale)")
        ax.set_ylabel("peak extra memory (MiB, log scale)")
        ax.legend()
    fig.suptitle("Peak memory allocated during the call (tracemalloc; input graph not counted)")
    _save(fig, path, made)


def figure_ties(plt, groups, algos, path, made):
    fams = [f for f in DENSITY_FAMILIES
            if any(k[0] == f and k[1] == "tied" for k in groups) and any(k[0] == f and k[1] == "distinct" for k in groups)]
    if not fams:
        return
    fig, axes = plt.subplots(1, len(fams), figsize=(4.2 * len(fams), 3.6), squeeze=False)
    for ax, fam in zip(axes[0], fams):
        for a in algos:
            st = ALGO_STYLE.get(a, {})
            _curve(ax, series(groups, fam, "distinct", a), f"{a}, distinct", scale=1e6, ls="-", **st)
            _curve(ax, series(groups, fam, "tied", a), f"{a}, tied (1–5)", scale=1e6, ls="--", **st)
        _log_x(ax)
        ax.set_yscale("log")
        ax.set_title(FAMILY_LABEL[fam])
        ax.set_xlabel("vertices n (log scale)")
        ax.set_ylabel("median run time (ms, log scale)")
        ax.legend(ncol=1)
    fig.suptitle("Distinct costs (solid) against heavily tied costs (dashed)")
    _save(fig, path, made)


def figure_adverse(plt, groups, algos, path, made):
    # Settings: each adverse family with distinct costs, plus all-equal costs on any family.
    settings = [(f, "distinct") for f in ADVERSE_FAMILIES] + \
               sorted({(k[0], "equal") for k in groups if k[1] == "equal"})
    settings = [s for s in settings if any(k[:2] == s for k in groups)]
    if not settings:
        return
    labels, values = [], defaultdict(list)
    for fam, w in settings:
        ns = [k[2] for k in groups if k[:2] == (fam, w)]
        n = max(n for n in ns if all((fam, w, n, a) in groups and groups[(fam, w, n, a)].times for a in algos)) \
            if any(all((fam, w, n, a) in groups and groups[(fam, w, n, a)].times for a in algos) for n in ns) else max(ns)
        labels.append(f"{fam}\n{w} costs\nn = {n}")
        for a in algos:
            g = groups.get((fam, w, n, a))
            values[a].append(g.median_ns / 1e6 if g and g.times else float("nan"))
    fig, ax = plt.subplots(figsize=(max(5, 1.9 * len(settings)), 3.8))
    width = 0.8 / len(algos)
    for i, a in enumerate(algos):
        xs = [j + (i - (len(algos) - 1) / 2) * width for j in range(len(settings))]
        ax.bar(xs, values[a], width, label=ALGO_LABEL.get(a, a), color=ALGO_STYLE.get(a, {}).get("color"))
    ax.set_xticks(range(len(settings)))
    ax.set_xticklabels(labels)
    ax.set_yscale("log")
    ax.set_ylabel("median run time (ms, log scale)")
    ax.set_title("Adverse cases at the largest size every algorithm finished")
    ax.legend()
    _save(fig, path, made)


def figure_ops(plt, groups, algos, path_dir, made):
    names = sorted({op for g in groups.values() for op in g.ops})
    for op in names:
        fams = [f for f in DENSITY_FAMILIES if any(k[0] == f and op in groups[k].ops for k in groups)]
        if not fams:
            continue
        fig, axes = plt.subplots(1, len(fams), figsize=(4.2 * len(fams), 3.6), squeeze=False)
        for ax, fam in zip(axes[0], fams):
            for a in algos:
                _curve(ax, series(groups, fam, "distinct", a, op), ALGO_LABEL.get(a, a), **ALGO_STYLE.get(a, {}))
            _log_x(ax)
            ax.set_yscale("log")
            ax.set_title(FAMILY_LABEL[fam])
            ax.set_xlabel("vertices n (log scale)")
            ax.set_ylabel(f"{op} (count, log scale)")
            ax.legend()
        fig.suptitle(f"Operation count '{op}' against graph size (distinct costs)")
        _save(fig, path_dir / f"op_{op}.png", made)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", type=Path, default=Path("data/raw/results.csv"), help="raw results CSV")
    p.add_argument("--out-dir", type=Path, default=Path("results"), help="where tables and figures go")
    p.add_argument("--no-figures", action="store_true", help="write the tables only")
    args = p.parse_args(argv)

    groups = load(args.input)
    if not groups:
        raise SystemExit(f"error: {args.input} has no data rows")
    write_tables(groups, args.out_dir)
    made = [args.out_dir / "summary.csv", args.out_dir / "summary.md", args.out_dir / "fastest.md"]

    if not args.no_figures:
        plt = _plt()
        fig_dir = args.out_dir / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        algos = algorithms_in(groups)
        for weights in ("distinct", "tied"):
            figure_time_vs_n(plt, groups, algos, weights, fig_dir / f"time_vs_n_{weights}.png", made)
        figure_time_by_family(plt, groups, algos, fig_dir / "time_by_family.png", made)
        figure_normalised(plt, groups, algos, fig_dir / "normalised_time.png", made)
        figure_memory(plt, groups, algos, fig_dir / "memory_vs_n.png", made)
        figure_ties(plt, groups, algos, fig_dir / "ties_effect.png", made)
        figure_adverse(plt, groups, algos, fig_dir / "adverse_cases.png", made)
        figure_ops(plt, groups, algos, fig_dir, made)
        plt.close("all")

    for path in made:
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
