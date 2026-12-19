"""Checks on the H-12 fibre case study (src/case_study.py, case_study/h12/).

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.
"""

from __future__ import annotations

import case_study as cs
from mst.registry import ALGORITHMS

SEVEN_SITES = [0, 1, 5, 8, 9, 15, 19]   # SEECS, NBS, S3H, Library, Main Office, Sports Complex, Girls Hostels
HAND_TOTAL_7 = 1343                      # computed by hand in docs/case_study.md, section 6


def test_seven_site_total_matches_hand_calculation():
    sites, edges = cs.load(cs.DATA_DIR, SEVEN_SITES)
    assert len(sites) == 7 and len(edges) == 16
    for name, algo in ALGORITHMS.items():
        r = algo(len(sites), edges)
        assert r.total_weight == HAND_TOTAL_7, name
        assert cs.validate(len(sites), edges, r) == [], name


def test_full_campus_every_algorithm_gives_a_valid_equal_tree():
    sites, edges = cs.load(cs.DATA_DIR, None)
    assert len(sites) == 21
    totals = set()
    for name, algo in ALGORITHMS.items():
        r = algo(len(sites), edges)
        assert r.connected, name
        assert cs.validate(len(sites), edges, r) == [], name
        totals.add(r.total_weight)
    assert len(totals) == 1


def test_mst_is_never_longer_than_star_baseline():
    sites, edges = cs.load(cs.DATA_DIR, None)
    hub = next(s.id for s in sites if s.name.startswith(cs.HUB_NAME))
    star = sum(d for d in cs.star_baseline(len(sites), edges, hub) if d > 0)
    mst = ALGORITHMS["kruskal"](len(sites), edges).total_weight
    assert mst <= star


def test_validate_catches_a_broken_tree():
    sites, edges = cs.load(cs.DATA_DIR, SEVEN_SITES)
    r = ALGORITHMS["kruskal"](len(sites), edges)
    r.edges = r.edges[:-1]                     # drop one link: a site is cut off
    r.total_weight = sum(e[2] for e in r.edges)
    problems = cs.validate(len(sites), edges, r)
    assert any("not every site" in p for p in problems)
