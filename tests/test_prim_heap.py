"""Correctness tests for Prim with a binary heap (src/mst/prim_heap.py).

Author: Zayyan Ahmed (458757) -- CS-251 DAA semester project, Topic T4, Group 07.

Order: small hand-checkable graphs, then boundary and adverse cases, then the
heap itself. Cross-checks against brute force, NetworkX and the other
algorithms are in test_reference.py, which covers every registered algorithm.
Run with:  python -m pytest tests
"""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from mst.checker import check_result
from mst.generators import make_graph
from mst.graph import read_graph
from mst.prim_heap import _pop, _push, prim_heap

INPUTS = Path(__file__).resolve().parent / "inputs"


def assert_valid(n, edges, r):
    assert check_result(n, edges, r) == []


# --------------------------------------------------------------------------- hand-checkable

def test_clrs_figure_21_1():
    g = read_graph(INPUTS / "clrs_21_1.txt")
    r = prim_heap(g.n, g.edges)
    assert r.connected and r.total_weight == 37 and len(r.edges) == 8
    assert_valid(g.n, g.edges, r)


def test_triangle_drops_heaviest_edge():
    edges = [(0, 1, 4), (1, 2, 2), (0, 2, 5)]
    r = prim_heap(3, edges)
    assert r.total_weight == 6
    assert sorted(r.edges) == [(0, 1, 4), (1, 2, 2)]


def test_square_with_diagonal():
    # 0-1-2-3-0 square, costs 1,2,3,4, diagonal 0-2 cost 1: MST = {0-1, 0-2, 2-3}
    edges = [(0, 1, 1), (1, 2, 2), (2, 3, 3), (3, 0, 4), (0, 2, 1)]
    r = prim_heap(4, edges)
    assert r.total_weight == 5
    assert sorted(r.edges) == [(0, 1, 1), (0, 2, 1), (2, 3, 3)]


def test_join_order_follows_cheapest_crossing_edge():
    # From 0: candidates 0-1 (5), 0-2 (1). 2 joins, adding 2-3 (2) and 2-1 (3).
    # Then 3 joins via cost 2, then 1 via 2-1 (3), never via 0-1 (5).
    edges = [(0, 1, 5), (0, 2, 1), (2, 3, 2), (2, 1, 3)]
    r = prim_heap(4, edges)
    assert r.edges == [(0, 2, 1), (2, 3, 2), (2, 1, 3)]


# --------------------------------------------------------------------------- boundary cases

def test_single_vertex():
    r = prim_heap(1, [])
    assert r.connected and r.edges == [] and r.total_weight == 0


def test_two_vertices_one_edge():
    r = prim_heap(2, [(1, 0, 7)])
    assert r.connected and r.edges == [(1, 0, 7)] and r.total_weight == 7


def test_zero_cost_edges_are_allowed():
    r = prim_heap(3, [(0, 1, 0), (1, 2, 0), (0, 2, 3)])
    assert r.connected and r.total_weight == 0


def test_edges_reported_as_given_in_input():
    edges = [(2, 0, 1), (1, 2, 5)]
    r = prim_heap(3, edges)
    assert set(r.edges) == {(2, 0, 1), (1, 2, 5)}


def test_input_list_not_modified():
    edges = [(0, 1, 3), (1, 2, 1), (0, 2, 2)]
    copy = list(edges)
    prim_heap(3, edges)
    assert edges == copy


# --------------------------------------------------------------------------- adverse cases

def test_disconnected_graph_gives_minimum_spanning_forest():
    # components {0,1,2} and {3,4}; vertex 5 isolated
    edges = [(0, 1, 2), (1, 2, 3), (0, 2, 1), (3, 4, 9)]
    r = prim_heap(6, edges)
    assert not r.connected
    assert r.components == 3 and r.ops["components"] == 3
    assert r.total_weight == 1 + 2 + 9
    assert_valid(6, edges, r)


def test_no_edges_at_all():
    r = prim_heap(4, [])
    assert not r.connected and r.edges == [] and r.components == 4


def test_self_loops_and_parallel_edges():
    edges = [(0, 0, 0), (0, 1, 9), (0, 1, 3), (1, 1, 1), (1, 2, 4), (2, 1, 2)]
    r = prim_heap(3, edges)
    assert r.connected and r.total_weight == 3 + 2
    assert sorted(r.edges) == [(0, 1, 3), (2, 1, 2)]


def test_all_costs_equal():
    g = make_graph("complete", 30, seed=1, weights="equal")
    r = prim_heap(g.n, g.edges)
    assert r.connected and r.total_weight == 29
    assert_valid(g.n, g.edges, r)


def test_long_chain():
    g = make_graph("chain", 300, seed=1)
    r = prim_heap(g.n, g.edges)
    assert r.connected and sorted(r.edges) == sorted(g.edges)


def test_deterministic():
    g = make_graph("medium", 200, seed=4, weights="tied")
    assert prim_heap(g.n, g.edges).edges == prim_heap(g.n, g.edges).edges


# --------------------------------------------------------------------------- operation counts

@pytest.mark.parametrize("family", ["sparse", "dense", "complete", "disconnected"])
def test_heap_counts_respect_bounds(family):
    # pushes <= 2m (one per adjacency entry), and every pop either adds a tree
    # edge or discards a stale entry.
    g = make_graph(family, 120, seed=2, weights="tied")
    r = prim_heap(g.n, g.edges)
    ops = r.ops
    assert ops["heap_pushes"] <= 2 * g.m
    assert ops["heap_pops"] <= ops["heap_pushes"]
    assert ops["heap_pops"] - ops["stale_pops"] == len(r.edges)


def test_chain_needs_no_stale_entries():
    # Along a path every vertex has exactly one way in, so nothing goes stale.
    g = make_graph("chain", 100, seed=0)
    assert prim_heap(g.n, g.edges).ops["stale_pops"] == 0


# --------------------------------------------------------------------------- the heap itself

@pytest.mark.parametrize("seed", range(5))
def test_heap_pops_in_sorted_order(seed):
    rng = random.Random(seed)
    items = [(rng.randint(0, 20), i, (0, 0, 0)) for i in range(300)]
    heap = []
    for it in items:
        _push(heap, it)
    out = [_pop(heap) for _ in range(len(items))]
    assert out == sorted(items) and heap == []


def test_heap_interleaved_push_pop():
    rng = random.Random(9)
    heap, ref = [], []
    for step in range(2000):
        if ref and rng.random() < 0.45:
            ref.sort()
            assert _pop(heap) == ref.pop(0)
        else:
            it = (rng.randint(0, 50), step, (0, 0, 0))
            _push(heap, it)
            ref.append(it)
