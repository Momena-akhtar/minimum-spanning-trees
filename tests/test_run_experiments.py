"""Tests for the experiment driver (src/run_experiments.py).

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.
"""

from __future__ import annotations

import csv
import json

import plot_results
import run_experiments as rx


def _rows(path):
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def _run(tmp_path, *extra):
    out = tmp_path / "raw" / "results.csv"
    args = ["--plan", "quick", "--out", str(out), "--seeds", "1", "--repeats", "1",
            "--no-memory", "--families", "sparse", "chain", "--max-n", "100", *extra]
    return rx.main(args), out


def test_quick_run_writes_plot_ready_csv(tmp_path):
    code, out = _run(tmp_path)
    assert code == 0
    rows = _rows(out)
    assert rows
    # one row per (family, weights, n, seed, algorithm)
    keys = [(r["family"], r["weights"], r["n"], r["seed"], r["algorithm"]) for r in rows]
    assert len(keys) == len(set(keys))
    assert {"median_ns", "total_weight", "op_sort_comparisons"} <= set(rows[0])
    # the plotting script accepts it
    groups = plot_results.load(out)
    assert groups
    env = json.loads((out.parent / "results_environment.json").read_text())
    assert env["plan"] == "quick" and "cpu_model" in env and env["series"]


def test_large_series_leaves_out_prim_matrix(tmp_path):
    out = tmp_path / "r.csv"
    assert rx.main(["--plan", "quick", "--out", str(out), "--seeds", "1", "--repeats", "1",
                    "--no-memory", "--families", "sparse"]) == 0
    at_400 = {r["algorithm"] for r in _rows(out) if r["n"] == "400"}
    assert at_400 and "prim_matrix" not in at_400


def test_resume_skips_existing_rows(tmp_path):
    code, out = _run(tmp_path)
    first = _rows(out)
    code, out = _run(tmp_path, "--resume")
    assert code == 0 and _rows(out) == first


def test_timeout_skips_larger_sizes(tmp_path):
    out = tmp_path / "t.csv"
    # A limit of 0 s means every run times out, so only the smallest n is measured.
    assert rx.main(["--plan", "quick", "--out", str(out), "--seeds", "2", "--repeats", "3",
                    "--no-memory", "--families", "chain", "--time-limit", "0"]) == 0
    rows = _rows(out)
    assert {r["n"] for r in rows} == {"50"}
    assert {r["seed"] for r in rows} == {"0"}
    assert all(r["timed_out"] == "1" for r in rows)


def test_full_plan_matches_proposal():
    plan = rx.full_plan()
    large = [s for s in plan if s.group == "large"]
    assert large and all(max(s.sizes) == 20000 and "prim_matrix" in s.exclude for s in large)
    main = {(s.family, s.weights) for s in plan if s.group == "main"}
    assert main == {(f, w) for f in ("sparse", "medium", "dense") for w in ("distinct", "tied")}
    assert {s.family for s in plan if s.group == "adverse"} >= {"complete", "disconnected", "chain"}
    assert any(s.weights == "equal" for s in plan)
