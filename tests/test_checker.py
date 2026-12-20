"""Tests for the output checker (src/mst/checker.py).

Author: Zayyan Ahmed (458757) -- CS-251 DAA semester project, Topic T4, Group 07.

A checker is only useful if it rejects wrong answers, so most tests here feed
it a deliberately broken MSTResult and expect a specific complaint.
"""

from __future__ import annotations

from mst.checker import brute_force_weight, check_result
from mst.graph import MSTResult

# Square 0-1-2-3-0 with diagonal 0-2. MST = {0-1, 0-2, 2-3}, weight 5.
SQUARE = [(0, 1, 1), (1, 2, 2), (2, 3, 3), (3, 0, 4), (0, 2, 1)]
SQUARE_MST = [(0, 1, 1), (0, 2, 1), (2, 3, 3)]


def result(edges, n=4, total=None, connected=True):
    total = sum(e[2] for e in edges) if total is None else total
    return MSTResult("test", n, list(edges), total, connected)


def test_accepts_a_correct_tree():
    assert check_result(4, SQUARE, result(SQUARE_MST)) == []


def test_accepts_a_different_tree_with_tied_costs():
    edges = [(0, 1, 1), (1, 2, 1), (0, 2, 1)]
    assert check_result(3, edges, result([(0, 1, 1), (1, 2, 1)], n=3)) == []
    assert check_result(3, edges, result([(0, 2, 1), (1, 2, 1)], n=3)) == []


def test_rejects_an_edge_not_in_the_input():
    bad = [(0, 1, 1), (0, 2, 1), (1, 3, 1)]
    assert any("not in the input" in p for p in check_result(4, SQUARE, result(bad)))


def test_rejects_an_edge_with_a_changed_cost():
    bad = [(0, 1, 1), (0, 2, 1), (2, 3, 2)]          # 2-3 really costs 3
    assert any("not in the input" in p for p in check_result(4, SQUARE, result(bad)))


def test_rejects_an_edge_used_twice():
    bad = [(0, 1, 1), (0, 1, 1), (2, 3, 3)]
    assert any("used 2 times" in p for p in check_result(4, SQUARE, result(bad)))


def test_rejects_a_cycle():
    bad = [(0, 1, 1), (1, 2, 2), (0, 2, 1)]
    assert any("cycle" in p for p in check_result(4, SQUARE, result(bad)))


def test_rejects_too_few_edges():
    bad = [(0, 1, 1), (0, 2, 1)]                      # vertex 3 never reached
    assert any("not every vertex" in p for p in check_result(4, SQUARE, result(bad)))


def test_rejects_a_wrong_total():
    problems = check_result(4, SQUARE, result(SQUARE_MST, total=6))
    assert any("total_weight" in p for p in problems)


def test_rejects_a_wrong_connected_flag():
    problems = check_result(4, SQUARE, result(SQUARE_MST, connected=False))
    assert any("connected" in p for p in problems)


def test_rejects_a_spanning_tree_that_is_not_minimum():
    heavier = [(0, 1, 1), (1, 2, 2), (2, 3, 3)]       # a spanning tree, weight 6
    problems = check_result(4, SQUARE, result(heavier))
    assert len(problems) == 1 and "not minimum" in problems[0]
    assert check_result(4, SQUARE, result(heavier), optimality=False) == []


def test_rejects_a_result_for_another_graph_size():
    assert any("result.n" in p for p in check_result(4, SQUARE, result(SQUARE_MST, n=5)))


def test_disconnected_graph_needs_a_spanning_forest():
    edges = [(0, 1, 2), (1, 2, 3), (0, 2, 1), (3, 4, 9)]
    forest = [(0, 2, 1), (0, 1, 2), (3, 4, 9)]
    assert check_result(6, edges, result(forest, n=6, connected=False)) == []
    # Dropping 3-4 leaves component {3, 4} unspanned.
    problems = check_result(6, edges, result(forest[:2], n=6, connected=False))
    assert any("not every vertex" in p for p in problems)
    # Claiming a spanning tree on a disconnected graph is wrong.
    problems = check_result(6, edges, result(forest, n=6, connected=True))
    assert any("connected" in p for p in problems)


def test_parallel_edges_and_self_loops():
    edges = [(0, 0, 0), (0, 1, 9), (0, 1, 3), (1, 2, 4), (2, 1, 2)]
    assert check_result(3, edges, result([(0, 1, 3), (2, 1, 2)], n=3)) == []
    problems = check_result(3, edges, result([(0, 1, 9), (2, 1, 2)], n=3))
    assert any("not minimum" in p for p in problems)


def test_single_vertex():
    assert check_result(1, [], result([], n=1)) == []


def test_brute_force_weight():
    assert brute_force_weight(4, SQUARE) == 5
    assert brute_force_weight(1, []) == 0
    assert brute_force_weight(3, [(0, 1, 1)]) is None
