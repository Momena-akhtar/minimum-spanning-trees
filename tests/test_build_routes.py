"""Checks on the link lengths measured along campus paths (src/build_routes.py)."""

from __future__ import annotations

import math

import build_routes
import case_study as cs


def test_routes_join_their_sites_and_match_their_lengths():
    sites, edges = cs.load(cs.DATA_DIR, None)
    rows, routes = build_routes.build()
    assert [r[:2] for r in rows] == [e[:2] for e in edges]
    for u, v, length, *_ in rows:
        line = routes[f"{u}-{v}"]
        assert line[0] == [sites[u].x, sites[u].y] and line[-1] == [sites[v].x, sites[v].y]
        assert abs(sum(map(math.dist, line, line[1:])) - length) < 3      # rounding only
        assert length >= math.dist(line[0], line[-1]) - 1
