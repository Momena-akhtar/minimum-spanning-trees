"""Checks on the steps replayed by the demo page (src/build_demo.py)."""

from __future__ import annotations

import json

import build_demo


def test_every_start_grows_one_tree_to_the_same_links():
    data = build_demo.build()
    for lengths, total in (("straight", 5688), ("routed", 5560)):
        run = data[lengths]
        kruskal = {tuple(s["edge"]) for s in run["kruskal"]}
        assert sum(w for _, _, w in kruskal) == total
        for start, steps in enumerate(run["prim"]):
            joined = {start}
            for u, v, _ in steps:
                assert u in joined and v not in joined
                joined.add(v)
            assert len(joined) == 21
            assert {(min(u, v), max(u, v), w) for u, v, w in steps} == kruskal


def test_example_trees_agree():
    for example in build_demo.density().values():
        totals = {sum(w for _, _, w in tree) for tree in example["trees"].values()}
        assert len(totals) == 1 and all(len(t) == example["n"] - 1 for t in example["trees"].values())


def test_data_file_is_up_to_date():
    text = build_demo.OUT.read_text(encoding="utf-8")
    saved = json.loads(text[text.index("{"):].rstrip().rstrip(";"))
    assert saved == json.loads(json.dumps(build_demo.build()))
