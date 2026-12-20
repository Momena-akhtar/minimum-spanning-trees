"""Correctness tests for Kruskal and its pure-Python merge sort (src/mst/kruskal.py).

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.

Order: the merge sort on its own, then small hand-checkable graphs, boundary and
adverse cases, then a brute-force cross-check. Run with:  python -m pytest tests
"""

from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import pytest

from mst.generators import FAMILIES, WEIGHT_MODES, make_graph
from mst.graph import read_graph
from mst.kruskal import kruskal, merge_sort_by_weight

INPUTS = Path(__file__).resolve().parent / "inputs"


# --------------------------------------------------------------------------- merge sort

@pytest.mark.parametrize("m", [0, 1, 2, 3, 7, 8, 9, 31, 32, 33, 100, 1000])
def test_merge_sort_matches_stable_sorted(m):
    rng = random.Random(m)
    # Tag every edge with its input position so stability is visible.
    edges = [(i, i + 1, rng.randint(1, 5)) for i in range(m)]
    got, _ = merge_sort_by_weight(edges)
    assert got == sorted(edges, key=lambda e: e[2])      # sorted() is stable


def test_merge_sort_keeps_input_order_of_ties():
    edges = [(0, 1, 2), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 5, 2)]
    got, _ = merge_sort_by_weight(edges)
    assert got == [(1, 2, 1), (3, 4, 1), (0, 1, 2), (2, 3, 2), (4, 5, 2)]


def test_merge_sort_does_not_modify_input():
    edges = [(0, 1, 3), (1, 2, 1), (2, 3, 2)]
    copy = list(edges)
    merge_sort_by_weight(edges)
    assert edges == copy


@pytest.mark.parametrize("m", [2, 10, 100, 1024, 1500])
def test_merge_sort_comparison_bound(m):
    rng = random.Random(m)
    edges = [(0, 1, w) for w in rng.sample(range(10 * m), m)]
    _, comparisons = merge_sort_by_weight(edges)
    assert m // 2 <= comparisons <= m * math.ceil(math.log2(m))


def test_merge_sort_already_sorted_and_reversed():
    up = [(0, 1, w) for w in range(64)]
    assert merge_sort_by_weight(up)[0] == up
    assert merge_sort_by_weight(up[::-1])[0] == up


# --------------------------------------------------------------------------- Kruskal

def test_clrs_figure_21_1():
    g = read_graph(INPUTS / "clrs_21_1.txt")
    r = kruskal(g.n, g.edges)
    assert r.total_weight == 37 and r.connected and len(r.edges) == g.n - 1


def test_triangle_drops_heaviest_edge():
    r = kruskal(3, [(0, 1, 4), (1, 2, 2), (0, 2, 5)])
    assert r.total_weight == 6 and sorted(r.edges) == [(0, 1, 4), (1, 2, 2)]


def test_single_vertex():
    r = kruskal(1, [])
    assert r.connected and r.edges == [] and r.ops["sort_comparisons"] == 0


def test_disconnected_graph_gives_forest():
    r = kruskal(5, [(0, 1, 1), (1, 2, 2), (3, 4, 3)])
    assert not r.connected and r.total_weight == 6 and r.components == 2


def test_ties_broken_by_input_order():
    # Square with all costs equal: the first three edges in input order win.
    edges = [(0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 0, 1)]
    assert kruskal(4, edges).edges == edges[:3]


def test_self_loops_and_parallel_edges():
    r = kruskal(3, [(0, 0, 0), (0, 1, 5), (0, 1, 2), (1, 2, 3)])
    assert r.total_weight == 5


def test_ops_counters():
    g = make_graph("dense", 60, seed=1)
    r = kruskal(g.n, g.edges)
    assert r.ops["unions"] == g.n - 1
    assert r.ops["finds"] == 2 * r.ops["edges_scanned"]
    assert r.ops["sort_comparisons"] > 0


def _brute_force_mst_weight(n, edges):
    best = None
    for subset in itertools.combinations(edges, n - 1):
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        ok = True
        for u, v, _ in subset:
            ru, rv = find(u), find(v)
            if ru == rv:
                ok = False
                break
            parent[ru] = rv
        if ok:
            w = sum(e[2] for e in subset)
            best = w if best is None else min(best, w)
    return best


@pytest.mark.parametrize("seed", range(15))
def test_against_brute_force(seed):
    g = make_graph("medium", 6, seed=seed, weights="tied")
    assert kruskal(g.n, g.edges).total_weight == _brute_force_mst_weight(g.n, g.edges)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("weights", WEIGHT_MODES)
def test_same_total_as_builtin_sort_version(family, weights):
    """The merge sort must not change any result: compare with a sorted()-based Kruskal."""
    g = make_graph(family, 80, seed=3, weights=weights)
    parent = list(range(g.n))

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    total = 0
    for u, v, w in sorted(g.edges, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            total += w
    assert kruskal(g.n, g.edges).total_weight == total
