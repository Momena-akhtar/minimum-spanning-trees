"""Checks on the live runs behind the demo's "Sparse vs dense" tab (src/demo_server.py)."""

from __future__ import annotations

import demo_server
from mst.registry import ALGORITHMS


def test_experiment_times_every_algorithm_and_totals_agree():
    events = list(demo_server.experiment(60, seed=3))
    for family in ("sparse", "dense"):
        mine = [e for e in events if e["family"] == family]
        assert [e["algorithm"] for e in mine if e["event"] == "done"] == list(ALGORITHMS)
        assert all(e["ms"] > 0 for e in mine if e["event"] == "done")
        assert mine[-1]["event"] == "checked" and mine[-1]["agree"]


def test_campus_steps_follow_the_data():
    n, edges = demo_server.campus("straight")
    before = sum(w for *_, w in demo_server.prim_steps(n, edges, 2))
    assert before == 5688
    # Making one chosen link very long must push it out of the tree.
    longer = [(u, v, 9999 if (u, v) == (0, 1) else w) for u, v, w in edges]
    for steps in (demo_server.prim_steps(n, longer, 2), [s["edge"] for s in demo_server.kruskal_steps(n, longer)]):
        assert {0, 1} not in [{u, v} for u, v, _ in steps]
