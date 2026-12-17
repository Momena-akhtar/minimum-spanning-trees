"""Seeded graph generators for the correctness tests and the controlled experiments.

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.

Every generated graph is simple (no self-loops, no parallel edges), uses
vertices 0..n-1 and is fully determined by (family, n, weights, seed): the same
arguments always give the same edge list, on any machine, because only
Python's ``random.Random`` (Mersenne Twister, seeded with a string) is used.

Families (input characteristic that is varied)
----------------------------------------------
sparse     connected, m = min(4n, n(n-1)/2)                   (proposal: m ~ 4n)
medium     connected, m = min(floor(n * sqrt(n)), n(n-1)/2)   (proposal: m ~ n sqrt n)
dense      connected, m = max(n-1, round(0.9 * n(n-1)/2))     near-complete
complete   every pair joined, m = n(n-1)/2                    adverse case: maximum m
chain      the path 0 - 1 - ... - (n-1), m = n - 1            adverse case: long chain
disconnected
           two vertex-disjoint sparse random graphs, m ~ 4n   adverse case: no spanning tree

Weight modes (second input characteristic)
------------------------------------------
distinct   a random permutation of 1..m, so every cost is different (unique MST)
tied       each cost drawn uniformly from 1..5, so there are heavy ties (many MSTs)
equal      every cost is 1                                    adverse case: all equal

How a connected random graph is built
-------------------------------------
1. A random spanning tree: shuffle the vertices into perm[0..n-1] and join each
   perm[i] (i >= 1) to a uniformly random earlier vertex perm[j], j < i.
   This guarantees connectivity without a separate check.
2. Extra edges up to m, chosen uniformly among the remaining vertex pairs:
   - if m <= half of all pairs: rejection-sample random pairs, skipping
     duplicates (each try succeeds with probability >= 1/2);
   - otherwise (dense): rejection-sample the pairs to LEAVE OUT, then emit
     every pair that is neither in the tree nor left out. This keeps the
     near-complete family O(n^2) instead of degrading as the graph fills up.
3. The final edge list is shuffled so that the tree edges are not listed
   first (the input order must not favour any algorithm).
"""

from __future__ import annotations

import math
import random

from .graph import Edge, Graph

FAMILIES = ("sparse", "medium", "dense", "complete", "chain", "disconnected")
WEIGHT_MODES = ("distinct", "tied", "equal")
TIED_MAX_WEIGHT = 5      # "heavily tied": only 5 different costs
DENSE_FRACTION = 0.9     # "near-complete": 90% of all possible pairs
SPARSE_DEGREE = 4        # sparse graphs have m ~ 4n


def max_edges(n: int) -> int:
    """Number of edges of the complete graph on n vertices."""
    return n * (n - 1) // 2


def edge_count(family: str, n: int) -> int:
    """Number of edges m that ``make_graph(family, n, ...)`` produces."""
    full = max_edges(n)
    if family == "sparse":
        m = SPARSE_DEGREE * n
    elif family == "medium":
        m = math.floor(n * math.sqrt(n))
    elif family == "dense":
        m = round(DENSE_FRACTION * full)
    elif family == "complete":
        return full
    elif family == "chain":
        return n - 1
    elif family == "disconnected":
        a, b = _split(n)
        return edge_count("sparse", a) + edge_count("sparse", b)
    else:
        raise ValueError(f"unknown family {family!r}; choose from {FAMILIES}")
    return max(n - 1, min(m, full))


def make_graph(family: str, n: int, seed: int = 0, weights: str = "distinct") -> Graph:
    """Generate one graph of the given family. This is the entry point used everywhere."""
    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}; choose from {FAMILIES}")
    if weights not in WEIGHT_MODES:
        raise ValueError(f"unknown weight mode {weights!r}; choose from {WEIGHT_MODES}")
    if n < 1 or (family == "disconnected" and n < 2):
        raise ValueError(f"n={n} is too small for family {family!r}")

    # String seeds are hashed deterministically by random.Random (independent
    # of PYTHONHASHSEED), and including every parameter keeps different
    # families with the same numeric seed statistically independent.
    rng = random.Random(f"{family}|{weights}|{n}|{seed}")

    if family == "chain":
        pairs = [(i, i + 1) for i in range(n - 1)]
    elif family == "disconnected":
        pairs = _disconnected_pairs(n, rng)
    else:
        pairs = random_connected_pairs(n, edge_count(family, n), rng)

    edges = assign_weights(pairs, weights, rng)
    return Graph(n=n, edges=edges, name=f"{family}_{weights}_n{n}_s{seed}")


def random_spanning_tree_pairs(n: int, rng: random.Random) -> list[tuple[int, int]]:
    """n - 1 vertex pairs forming a random spanning tree on 0..n-1."""
    perm = list(range(n))
    rng.shuffle(perm)
    return [(perm[i], perm[rng.randrange(i)]) for i in range(1, n)]


def random_connected_pairs(n: int, m: int, rng: random.Random) -> list[tuple[int, int]]:
    """m distinct vertex pairs on 0..n-1 that form a connected simple graph."""
    full = max_edges(n)
    if not (n - 1 <= m <= full):
        raise ValueError(f"a connected simple graph on n={n} vertices needs {n - 1} <= m <= {full}")

    pairs = random_spanning_tree_pairs(n, rng)
    used = {_pair_key(u, v, n) for u, v in pairs}

    if m <= full // 2:
        # Sparse/medium: draw random pairs until m distinct edges exist.
        while len(pairs) < m:
            u, v = rng.randrange(n), rng.randrange(n)
            if u == v:
                continue
            key = _pair_key(u, v, n)
            if key not in used:
                used.add(key)
                pairs.append((u, v))
    else:
        # Dense: choose the (few) non-tree pairs to omit, keep all the others.
        omitted: set[int] = set()
        while len(omitted) < full - m:
            u, v = rng.randrange(n), rng.randrange(n)
            if u == v:
                continue
            key = _pair_key(u, v, n)
            if key not in used:
                omitted.add(key)
        used |= omitted
        pairs.extend((u, v) for u in range(n) for v in range(u + 1, n)
                     if u * n + v not in used)

    rng.shuffle(pairs)
    return pairs


def assign_weights(pairs: list[tuple[int, int]], mode: str, rng: random.Random) -> list[Edge]:
    """Attach integer costs to the vertex pairs according to the weight mode."""
    m = len(pairs)
    if mode == "distinct":
        ws = list(range(1, m + 1))
        rng.shuffle(ws)
    elif mode == "tied":
        ws = rng.choices(range(1, TIED_MAX_WEIGHT + 1), k=m)
    elif mode == "equal":
        ws = [1] * m
    else:
        raise ValueError(f"unknown weight mode {mode!r}; choose from {WEIGHT_MODES}")
    return [(u, v, w) for (u, v), w in zip(pairs, ws)]


def _pair_key(u: int, v: int, n: int) -> int:
    """Unique integer for the unordered pair {u, v} (so (u, v) and (v, u) collide)."""
    return u * n + v if u < v else v * n + u


def _split(n: int) -> tuple[int, int]:
    """Sizes of the two components of a 'disconnected' graph."""
    return n // 2, n - n // 2


def _disconnected_pairs(n: int, rng: random.Random) -> list[tuple[int, int]]:
    """Two vertex-disjoint connected sparse graphs on a random split of 0..n-1."""
    perm = list(range(n))
    rng.shuffle(perm)
    a, b = _split(n)
    pairs: list[tuple[int, int]] = []
    for offset, size in ((0, a), (a, b)):
        local = random_connected_pairs(size, edge_count("sparse", size), rng)
        pairs.extend((perm[offset + u], perm[offset + v]) for u, v in local)
    rng.shuffle(pairs)
    return pairs
