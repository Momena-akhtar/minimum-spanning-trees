"""Reference tests: every registered algorithm against independent answers.

Author: Zayyan Ahmed (458757) -- CS-251 DAA semester project, Topic T4, Group 07.

Proposal section 5: "Graphs with up to 8 vertices are checked against every
spanning tree, and larger ones against NetworkX. All three algorithms must give
the same total (edge sets may differ on ties)." Every result also has to pass
the output checker, including its cycle-property optimality test.

The tests run over ``registry.ALGORITHMS``, so an algorithm added later is
covered without editing this file.
"""

from __future__ import annotations

import random

import pytest

from mst.checker import brute_force_weight, check_result
from mst.generators import FAMILIES, WEIGHT_MODES, make_graph
from mst.registry import ALGORITHMS

ALGOS = list(ALGORITHMS.items())
IDS = list(ALGORITHMS)


def random_small_graph(seed):
    """A random graph on 2..8 vertices with at most 14 edges, possibly disconnected."""
    rng = random.Random(seed)
    n = rng.randint(2, 8)
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    rng.shuffle(pairs)
    m = rng.randint(max(0, n - 2), min(len(pairs), 14))
    edges = [(u, v, rng.randint(0, 6)) for u, v in pairs[:m]]
    return n, edges


@pytest.mark.parametrize("name,algo", ALGOS, ids=IDS)
@pytest.mark.parametrize("seed", range(60))
def test_against_every_spanning_tree(name, algo, seed):
    n, edges = random_small_graph(seed)
    r = algo(n, edges)
    assert check_result(n, edges, r) == []
    expected = brute_force_weight(n, edges)
    if expected is None:
        assert not r.connected
    else:
        assert r.connected and r.total_weight == expected


@pytest.mark.parametrize("name,algo", ALGOS, ids=IDS)
@pytest.mark.parametrize("family", ["sparse", "medium", "dense", "disconnected"])
@pytest.mark.parametrize("weights", ["distinct", "tied"])
def test_against_networkx(name, algo, family, weights):
    nx = pytest.importorskip("networkx")
    for seed in range(2):
        g = make_graph(family, 150, seed, weights)
        G = nx.Graph()
        G.add_nodes_from(range(g.n))
        G.add_weighted_edges_from(g.edges)
        ref = sum(d["weight"] for _, _, d in nx.minimum_spanning_edges(G, data=True))
        r = algo(g.n, g.edges)
        assert r.total_weight == ref
        assert r.connected == nx.is_connected(G)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("weights", WEIGHT_MODES)
def test_all_algorithms_agree_and_pass_the_checker(family, weights):
    for seed in range(2):
        g = make_graph(family, 100, seed, weights)
        results = {name: algo(g.n, g.edges) for name, algo in ALGOS}
        for name, r in results.items():
            assert check_result(g.n, g.edges, r) == [], name
        assert len({r.total_weight for r in results.values()}) == 1
        assert len({r.connected for r in results.values()}) == 1
