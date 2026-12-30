#!/usr/bin/env python3
"""Measure the 58 candidate links along real campus roads and paths.

An alternative to the 1.3 x straight-line estimate in links.csv, which this script never
changes. The path network is only used to MEASURE each link: junctions do not become
vertices, so the problem is still a minimum spanning tree over the 21 sites.

Reads   campus_network.json   roads and footpaths (OpenStreetMap)
        traced_paths.json     walkways missing from OpenStreetMap, traced from aerial images
Writes  links_routed.csv      u, v, length_m, estimate_m, u_name, v_name
        link_routes.json      "u-v" -> the points each route passes through

Assumption: a site is one point at the middle of its building, so cable may reach it from
any path point up to ACCESS_M further away than the nearest one. Results depend on this.

Usage
-----
    python src/build_routes.py
"""

from __future__ import annotations

import csv
import heapq
import json
import math

import case_study as cs

ACCESS_M = 30.0
SPACING_M = 10.0        # long segments are split this finely, so cable can leave them part-way


def build_network(sites: list[cs.Site]) -> tuple[list, list[dict]]:
    """Return (points, adjacency). Points 0..n-1 are the sites themselves."""
    net = json.loads((cs.DATA_DIR / "campus_network.json").read_text(encoding="utf-8"))
    traced = json.loads((cs.DATA_DIR / "traced_paths.json").read_text(encoding="utf-8"))["paths"]
    n = len(sites)
    points = [(s.x, s.y) for s in sites] + [tuple(p) for p in net["nodes"]]
    adj: list[dict] = [{} for _ in points]

    def join(a: int, b: int) -> None:
        adj[a][b] = adj[b][a] = math.dist(points[a], points[b])

    def new_point(p) -> int:
        points.append(tuple(p))
        adj.append({})
        return len(points) - 1

    def nearest(p, limit: int) -> int:
        return min((i for i in range(n, limit) if adj[i]), key=lambda i: math.dist(points[i], p))

    def add_line(ids: list[int]) -> None:
        for a, b in zip(ids, ids[1:]):
            (x1, y1), (x2, y2) = points[a], points[b]
            pieces = max(1, int(math.dist(points[a], points[b]) // SPACING_M))
            for j in range(1, pieces):
                t = j / pieces
                mid = new_point((x1 + t * (x2 - x1), y1 + t * (y2 - y1)))
                join(a, mid)
                a = mid
            join(a, b)

    for way in net["ways"]:
        add_line([n + i for i in way])
    for path in traced:
        if path["use"]:
            known = len(points)
            ids = [new_point(p) for p in path["points"]]
            ends = [nearest(points[i], known) for i in (ids[0], ids[-1])]
            add_line([ends[0], *ids, ends[1]])
    network = [i for i in range(n, len(points)) if adj[i]]
    for s in range(n):
        reach = min(math.dist(points[s], points[i]) for i in network) + ACCESS_M
        for i in network:
            if math.dist(points[s], points[i]) <= reach:
                join(s, i)
    return points, adj


def shortest(adj: list[dict], n: int, source: int) -> tuple[dict, dict]:
    """Dijkstra from site ``source``. Routes may not pass through another site's building."""
    dist, before, heap = {source: 0.0}, {}, [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u] or (u < n and u != source):
            continue
        for v, w in adj[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                before[v] = u
                heapq.heappush(heap, (d + w, v))
    return dist, before


def simplify(line: list) -> list:
    """Drop points that lie on the straight line between their neighbours."""
    out = line[:1]
    for p, after in zip(line[1:], line[2:]):
        if math.dist(out[-1], p) + math.dist(p, after) - math.dist(out[-1], after) > 0.01:
            out.append(p)
    return [[round(x, 1), round(y, 1)] for x, y in out + line[-1:]]


def build() -> tuple[list[tuple], dict[str, list]]:
    sites, edges = cs.load(cs.DATA_DIR, None)
    n = len(sites)
    points, adj = build_network(sites)
    trees = [shortest(adj, n, s) for s in range(n)]
    rows, routes = [], {}
    for u, v, estimate in edges:
        dist, before = trees[u]
        line, at = [points[v]], v
        while at != u:
            at = before[at]
            line.append(points[at])
        rows.append((u, v, round(dist[v]), estimate, sites[u].name, sites[v].name))
        routes[f"{u}-{v}"] = simplify(line[::-1])
    return rows, routes


if __name__ == "__main__":
    rows, routes = build()
    with (cs.DATA_DIR / "links_routed.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["u", "v", "length_m", "estimate_m", "u_name", "v_name"])
        w.writerows(rows)
    (cs.DATA_DIR / "link_routes.json").write_text(json.dumps(routes, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote links_routed.csv and link_routes.json: {len(rows)} links")
