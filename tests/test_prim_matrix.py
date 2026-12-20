"""Correctness tests for Prim with an adjacency matrix (src/mst/prim_matrix.py).

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.

Order: small hand-checkable graphs first, then boundary and adverse cases,
then automatic cross-checks against brute force, Kruskal and NetworkX.
Run with:  python -m pytest tests
"""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from mst.generators import FAMILIES, WEIGHT_MODES, make_graph
from mst.graph import read_graph
from mst.kruskal import kruskal
from mst.prim_matrix import prim_matrix

INPUTS = Path(__file__).resolve().parent / "inputs"


# --------------------------------------------------------------------------- helpers

def is_spanning_forest(n, edges, tree):
    """True iff ``tree`` uses only input edges and contains no cycle."""
    input_set = set(edges)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in tree:
        if e not in input_set:
            return False
        ru, rv = find(e[0]), find(e[1])
        if ru == rv:
            return False                      # would close a cycle
        parent[ru] = rv
    return True


def brute_force_mst_weight(n, edges):
    """Cheapest total over every (n-1)-edge subset that is a spanning tree."""
    best = None
    for subset in itertools.combinations(edges, n - 1):
        if is_spanning_forest(n, edges, list(subset)):
            w = sum(e[2] for e in subset)
            best = w if best is None else min(best, w)
    return best


# --------------------------------------------------------------------------- hand-checkable

def test_clrs_figure_21_1():
    g = read_graph(INPUTS / "clrs_21_1.txt")
    r = prim_matrix(g.n, g.edges)
    assert r.connected and r.total_weight == 37 and len(r.edges) == 8
    assert is_spanning_forest(g.n, g.edges, r.edges)


def test_triangle_drops_heaviest_edge():
    edges = [(0, 1, 4), (1, 2, 2), (0, 2, 5)]
    r = prim_matrix(3, edges)
    assert r.total_weight == 6
    assert sorted(r.edges) == [(0, 1, 4), (1, 2, 2)]


def test_square_with_diagonal():
    # 0-1-2-3-0 square, costs 1,2,3,4, diagonal 0-2 cost 1: MST = {0-1, 0-2, 2-3}
    edges = [(0, 1, 1), (1, 2, 2), (2, 3, 3), (3, 0, 4), (0, 2, 1)]
    r = prim_matrix(4, edges)
    assert r.total_weight == 5
    assert sorted(r.edges) == [(0, 1, 1), (0, 2, 1), (2, 3, 3)]


# --------------------------------------------------------------------------- boundary cases

def test_single_vertex():
    r = prim_matrix(1, [])
    assert r.connected and r.edges == [] and r.total_weight == 0


def test_two_vertices_one_edge():
    r = prim_matrix(2, [(1, 0, 7)])
    assert r.connected and r.edges == [(1, 0, 7)] and r.total_weight == 7


def test_zero_cost_edges_are_allowed():
    r = prim_matrix(3, [(0, 1, 0), (1, 2, 0), (0, 2, 3)])
    assert r.connected and r.total_weight == 0


def test_edges_reported_as_given_in_input():
    # The input lists the edge as (2, 0, 1); the algorithm discovers it from 0.
    edges = [(2, 0, 1), (1, 2, 5)]
    r = prim_matrix(3, edges)
    assert set(r.edges) == {(2, 0, 1), (1, 2, 5)}


def test_input_list_not_modified():
    edges = [(0, 1, 3), (1, 2, 1), (0, 2, 2)]
    copy = list(edges)
    prim_matrix(3, edges)
    assert edges == copy


# --------------------------------------------------------------------------- adverse cases

def test_disconnected_graph_gives_minimum_spanning_forest():
    # components {0,1,2} and {3,4}; vertex 5 isolated
    edges = [(0, 1, 2), (1, 2, 3), (0, 2, 1), (3, 4, 9)]
    r = prim_matrix(6, edges)
    assert not r.connected
    assert r.components == 3 and r.ops["components"] == 3
    assert r.total_weight == 1 + 2 + 9
    assert is_spanning_forest(6, edges, r.edges)


def test_no_edges_at_all():
    r = prim_matrix(4, [])
    assert not r.connected and r.edges == [] and r.components == 4


def test_self_loops_and_parallel_edges():
    edges = [(0, 0, 0), (0, 1, 9), (0, 1, 3), (1, 1, 1), (1, 2, 4), (2, 1, 2)]
    r = prim_matrix(3, edges)
    assert r.connected and r.total_weight == 3 + 2
    assert sorted(r.edges) == [(0, 1, 3), (2, 1, 2)]


def test_all_costs_equal():
    g = make_graph("complete", 30, seed=1, weights="equal")
    r = prim_matrix(g.n, g.edges)
    assert r.connected and r.total_weight == 29


def test_long_chain():
    g = make_graph("chain", 300, seed=1)
    r = prim_matrix(g.n, g.edges)
    assert r.connected and sorted(r.edges) == sorted(g.edges)


def test_scan_count_is_exactly_n_choose_2():
    # The Theta(n^2) bound does not depend on m: the same count for sparse and complete.
    for family in ("chain", "sparse", "complete"):
        g = make_graph(family, 50, seed=3)
        assert prim_matrix(g.n, g.edges).ops["cells_scanned"] == 50 * 49 // 2


# --------------------------------------------------------------------------- automatic cross-checks

@pytest.mark.parametrize("seed", range(40))
def test_against_brute_force_small_graphs(seed):
    import random
    rng = random.Random(seed)
    n = rng.randint(2, 7)
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    rng.shuffle(pairs)
    chosen = pairs[: rng.randint(n - 1, len(pairs))]
    edges = [(u, v, rng.randint(1, 6)) for u, v in chosen]
    r = prim_matrix(n, edges)
    expected = brute_force_mst_weight(n, edges)
    if expected is None:                       # random edge set was disconnected
        assert not r.connected
    else:
        assert r.connected and r.total_weight == expected


@pytest.mark.parametrize("family", [f for f in FAMILIES])
@pytest.mark.parametrize("weights", WEIGHT_MODES)
def test_agrees_with_kruskal(family, weights):
    for seed in range(3):
        g = make_graph(family, 120, seed, weights)
        a, b = prim_matrix(g.n, g.edges), kruskal(g.n, g.edges)
        assert a.total_weight == b.total_weight
        assert a.connected == b.connected
        assert len(a.edges) == len(b.edges)
        assert is_spanning_forest(g.n, g.edges, a.edges)


@pytest.mark.parametrize("family", ["sparse", "medium", "dense"])
def test_agrees_with_networkx(family):
    nx = pytest.importorskip("networkx")
    for seed in range(3):
        g = make_graph(family, 150, seed, "tied")
        G = nx.Graph()
        G.add_nodes_from(range(g.n))
        G.add_weighted_edges_from(g.edges)
        ref = sum(d["weight"] for _, _, d in nx.minimum_spanning_edges(G, data=True))
        assert prim_matrix(g.n, g.edges).total_weight == ref
