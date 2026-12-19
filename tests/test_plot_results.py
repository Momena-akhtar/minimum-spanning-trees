"""Smoke tests for the results tables and figures (src/plot_results.py).

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.

A tiny raw-results file is produced from real measurements of small graphs,
in the column format plot_results.py documents, and every output is checked.
"""

from __future__ import annotations

import csv

import pytest

import plot_results
from mst.generators import make_graph
from mst.registry import ALGORITHMS
from mst.timing import measure


def _raw_results(path):
    plan = [(f, w, n) for f in ("sparse", "dense") for w in ("distinct", "tied") for n in (20, 40)]
    plan += [("chain", "distinct", 40), ("dense", "equal", 40)]
    rows = []
    for family, weights, n in plan:
        for seed in range(2):
            g = make_graph(family, n, seed, weights)
            for name, algo in ALGORITHMS.items():
                m = measure(algo, g.n, g.edges, name=name, repeats=1, warmup=False)
                rows.append(dict(family=family, weights=weights, n=m.n, m=m.m, seed=seed, algorithm=name,
                                 runs=len(m.run_times_ns), median_ns=m.median_ns, min_ns=m.min_ns,
                                 max_ns=m.max_ns, peak_memory_bytes=m.peak_memory_bytes,
                                 timed_out=m.timed_out, total_weight=m.result.total_weight,
                                 connected=m.result.connected,
                                 **{f"op_{k}": v for k, v in m.result.ops.items()}))
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def test_tables_and_figures_are_written(tmp_path):
    pytest.importorskip("matplotlib")
    raw = tmp_path / "results.csv"
    _raw_results(raw)
    out = tmp_path / "out"
    assert plot_results.main(["--input", str(raw), "--out-dir", str(out)]) == 0

    for name in ("summary.csv", "summary.md", "fastest.md"):
        assert (out / name).stat().st_size > 0
    for fig in ("time_vs_n_distinct", "time_vs_n_tied", "time_by_family", "normalised_time",
                "memory_vs_n", "ties_effect", "adverse_cases", "op_cells_scanned"):
        assert (out / "figures" / f"{fig}.png").stat().st_size > 0

    with (out / "summary.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    assert rows and all(r["totals_agree"] == "True" for r in rows)


def test_missing_column_is_reported(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("family,n\nsparse,10\n")
    with pytest.raises(SystemExit):
        plot_results.main(["--input", str(bad), "--out-dir", str(tmp_path / "o"), "--no-figures"])
