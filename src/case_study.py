#!/usr/bin/env python3
"""Case study: a minimum-cost fibre network for the NUST H-12 campus.

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.

Model (proposal, section 3)
---------------------------
vertex          a campus site (school, library, hostel block, admin building, gate)
candidate edge  a cable route between two nearby sites along an existing path
edge cost       cable length in metres (non-negative integer)
MST             the links to lay so that every site is connected at the least total length

Data lives in case_study/h12/ (see docs/case_study.md for where it comes from):
    sites.csv          id, name, kind, lat, lon, x_m, y_m, osm_feature
                       (positions from OpenStreetMap; x/y are only used to draw the map)
    links.csv          u, v, length_m, straight_m, u_name, v_name
                       (written by src/build_case_links.py; length_m is the edge cost)
    campus_paths.json  campus boundary and roads/footpaths from OpenStreetMap (map background)

What the script does
--------------------
1. Reads the CSVs (optionally only a subset of the sites, e.g. the 7-site
   hand-check version) and writes the graph in the project's input format,
   so it can also be run with  run_algorithm --algorithm all --input <file>.
2. Runs every registered MST algorithm on the same graph.
3. Validates the result: exactly n-1 edges, every site reached, no loop,
   every chosen edge is a candidate link, and all algorithms give the same total.
4. Compares the MST with the "star" design the proposal uses as a baseline:
   each site gets its own cable to the SEECS server room, routed along the
   shortest chain of candidate links (Dijkstra), so that cable never crosses
   buildings.
5. Writes a text report, the chosen links (CSV) and a map figure to
   case_study/output/.

Usage
-----
    python src/case_study.py                       # full 20-site campus
    python src/case_study.py --subset 0,1,2,8,11,14,15 --tag 7site
"""

from __future__ import annotations

import argparse
import csv
import json
import heapq
import sys
from dataclasses import dataclass
from pathlib import Path

from mst.graph import Edge, Graph, MSTResult, write_graph
from mst.registry import ALGORITHMS
from mst.timing import environment_info, format_bytes, format_ns, measure

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "case_study" / "h12"
OUT_DIR = ROOT / "case_study" / "output"
HUB_NAME = "SEECS"          # the server room the star baseline wires every site to

# Label placement on the map, in points: (dx, dy, horizontal alignment). Only the
# sites that sit close together need one; everything else is labelled up-right.
LABEL_OFFSETS = {
    "SEECS (server room)": (-7, 6, "right"),
    "Central Library": (0, -14, "center"),
    "Main Office (Admin)": (7, 4, "left"),
    "RIMMS": (-7, 4, "right"),
    "Central Mosque": (-7, -12, "right"),
    "IGIS": (8, -4, "left"),
    "SADA": (8, -2, "left"),
    "ASAB": (-7, 4, "right"),
    "NBS": (0, -14, "center"),
    "S3H": (0, -14, "center"),
    "Concordia-1 (C1)": (8, 0, "left"),
    "Girls Hostels": (8, 4, "left"),
}


@dataclass
class Site:
    id: int                 # vertex number in the graph being solved (0..n-1)
    source_id: int          # id in sites.csv
    name: str
    kind: str
    x: float
    y: float


def load(data_dir: Path, subset: list[int] | None) -> tuple[list[Site], list[Edge]]:
    """Read sites.csv and links.csv; keep only ``subset`` (renumbered 0..k-1) if given."""
    with (data_dir / "sites.csv").open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    keep = [int(r["id"]) for r in rows] if subset is None else subset
    by_id = {int(r["id"]): r for r in rows}
    missing = [i for i in keep if i not in by_id]
    if missing:
        raise SystemExit(f"error: unknown site id(s) {missing}")
    new_id = {old: k for k, old in enumerate(keep)}
    sites = [Site(new_id[i], i, by_id[i]["name"], by_id[i]["kind"],
                  float(by_id[i]["x_m"]), float(by_id[i]["y_m"])) for i in keep]

    edges: list[Edge] = []
    with (data_dir / "links.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            u, v, w = int(r["u"]), int(r["v"]), int(r["length_m"])
            if u in new_id and v in new_id:
                edges.append((new_id[u], new_id[v], w))
    return sites, edges


def validate(n: int, edges: list[Edge], result: MSTResult) -> list[str]:
    """Return a list of problems with ``result`` (empty list = valid spanning tree)."""
    problems = []
    if len(result.edges) != n - 1:
        problems.append(f"{len(result.edges)} edges, expected n-1 = {n - 1}")
    candidates = set(edges)
    if any(e not in candidates for e in result.edges):
        problems.append("an edge that is not a candidate link was chosen")
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v, _ in result.edges:
        ru, rv = find(u), find(v)
        if ru == rv:
            problems.append(f"link {u}-{v} closes a loop")
        parent[ru] = rv
    if len({find(x) for x in range(n)}) != 1:
        problems.append("not every site is reached")
    if sum(w for _, _, w in result.edges) != result.total_weight:
        problems.append("reported total does not equal the sum of the chosen links")
    return problems


def star_baseline(n: int, edges: list[Edge], hub: int) -> list[int]:
    """Cable length from the hub to every site along the shortest route (Dijkstra)."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    dist = [float("inf")] * n
    dist[hub] = 0
    heap = [(0, hub)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    return [int(d) if d != float("inf") else -1 for d in dist]


def draw_map(sites: list[Site], edges: list[Edge], tree: list[Edge], hub: int,
             total: int, star_total: int, path: Path, data_dir: Path = DATA_DIR) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colours = {"school": "#1f77b4", "library": "#9467bd", "admin": "#7f7f7f",
               "services": "#2ca02c", "hostel": "#ff7f0e"}
    fig, ax = plt.subplots(figsize=(10, 9))
    background = data_dir / "campus_paths.json"
    if background.exists():
        # Real campus boundary and roads/footpaths (OpenStreetMap), drawn faintly for orientation.
        bg = json.loads(background.read_text(encoding="utf-8"))
        bx, by = zip(*(bg["boundary"] + bg["boundary"][:1]))
        ax.plot(bx, by, color="#8fbf8f", lw=1.2, zorder=0)
        for (x1, y1), (x2, y2) in bg["paths"]:
            ax.plot([x1, x2], [y1, y2], color="#e3dccb", lw=0.8, zorder=0)
    for u, v, _ in edges:
        ax.plot([sites[u].x, sites[v].x], [sites[u].y, sites[v].y],
                color="#cccccc", lw=1, zorder=1)
    for u, v, w in tree:
        ax.plot([sites[u].x, sites[v].x], [sites[u].y, sites[v].y],
                color="#d62728", lw=2.6, zorder=2)
        ax.annotate(f"{w}", ((sites[u].x + sites[v].x) / 2, (sites[u].y + sites[v].y) / 2),
                    fontsize=7, color="#d62728", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8), zorder=4)
    for s in sites:
        ax.scatter(s.x, s.y, s=160 if s.id == hub else 60, color=colours.get(s.kind, "black"),
                   marker="*" if s.id == hub else "o", edgecolor="black", lw=0.6, zorder=3)
        dx, dy, ha = LABEL_OFFSETS.get(s.name, (5, 6, "left"))
        ax.annotate(s.name, (s.x, s.y), xytext=(dx, dy), textcoords="offset points", fontsize=8,
                    ha=ha, zorder=5, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))
    handles = [plt.Line2D([], [], color="#e3dccb", lw=0.8, label="campus road / footpath (OSM)"),
               plt.Line2D([], [], color="#8fbf8f", lw=1.2, label="campus boundary (OSM)"),
               plt.Line2D([], [], color="#cccccc", lw=1, label="candidate link"),
               plt.Line2D([], [], color="#d62728", lw=2.6, label="chosen link (MST)")]
    handles += [plt.Line2D([], [], ls="", marker="o", color=c, markeredgecolor="black", label=k)
                for k, c in colours.items() if any(s.kind == k for s in sites)]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4, fontsize=8)
    ax.set_xlabel("metres east of 72.979° E")
    ax.set_ylabel("metres north of 33.634° N")
    ax.text(0.01, 0.01, "Site positions: OpenStreetMap. Link labels: estimated cable length (m) = 1.3 x straight-line "
            "distance\n(replace with measured path lengths). Map data © OpenStreetMap contributors (ODbL).",
            transform=ax.transAxes, fontsize=7, va="bottom", color="#555555")
    ax.set_title(f"H-12 fibre network: MST = {total} m of cable, "
                 f"star from SEECS = {star_total} m ({len(sites)} sites)")
    ax.set_aspect("equal")
    margin = 220                     # metres of map around the outermost sites
    ax.set_xlim(min(s.x for s in sites) - margin, max(s.x for s in sites) + margin)
    ax.set_ylim(min(s.y for s in sites) - margin, max(s.y for s in sites) + margin)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", type=Path, default=DATA_DIR, help="folder with sites.csv and links.csv")
    p.add_argument("--subset", help="comma-separated site ids to keep (e.g. the 7-site hand check)")
    p.add_argument("--tag", default="", help="suffix for the output file names, e.g. 7site")
    p.add_argument("--out-dir", type=Path, default=OUT_DIR)
    p.add_argument("--repeats", type=int, default=7)
    p.add_argument("--no-plot", action="store_true", help="skip the map figure (no matplotlib needed)")
    args = p.parse_args(argv)

    subset = [int(x) for x in args.subset.split(",")] if args.subset else None
    sites, edges = load(args.data, subset)
    n = len(sites)
    hubs = [s.id for s in sites if s.name.startswith(HUB_NAME)]
    if not hubs:
        raise SystemExit(f"error: the {HUB_NAME} site must be part of the graph")
    hub = hubs[0]

    suffix = f"_{args.tag}" if args.tag else ""
    args.out_dir.mkdir(parents=True, exist_ok=True)
    graph_file = args.data / f"h12_fibre{suffix}.txt"
    legend = "\n".join(f"vertex {s.id} = {s.name}" for s in sites)
    write_graph(Graph(n, edges), graph_file,
                comment=f"NUST H-12 fibre case study ({n} sites, cost = cable metres)\n"
                        f"generated by src/case_study.py from sites.csv and links.csv\n{legend}")

    lines: list[str] = []
    out = lines.append
    out(f"NUST H-12 campus fibre network{' (' + args.tag + ')' if args.tag else ''}")
    out(f"Sites (n): {n}    candidate links (m): {len(edges)}    graph file: {graph_file.relative_to(ROOT)}")
    out("")

    results: dict[str, MSTResult] = {}
    out("Algorithm results (same input for every algorithm)")
    for name, algo in ALGORITHMS.items():
        meas = measure(algo, n, edges, name=name, repeats=args.repeats)
        r = meas.result
        results[name] = r
        problems = validate(n, edges, r)
        out(f"  {name:<12} total = {r.total_weight:>5} m   median time = {format_ns(meas.median_ns):>10}   "
            f"peak memory = {format_bytes(meas.peak_memory_bytes or 0):>8}   "
            f"valid = {'yes' if not problems else 'NO: ' + '; '.join(problems)}")
    totals = {r.total_weight for r in results.values()}
    agree = len(totals) == 1
    out(f"  Cross-check: {'all algorithms agree' if agree else 'MISMATCH ' + str(totals)}")
    out("")

    best = results["kruskal"]
    total = best.total_weight
    out("Links to lay (from Kruskal; other algorithms may pick a different tree of equal length when costs tie)")
    for u, v, w in sorted(best.edges, key=lambda e: e[2]):
        out(f"  {sites[u].name:<24} -- {sites[v].name:<24} {w:>5} m")
    out(f"  {'TOTAL':<52}{total:>5} m")
    out("")

    dist = star_baseline(n, edges, hub)
    star_total = sum(d for d in dist if d > 0)
    out(f"Baseline: a separate cable from {sites[hub].name} to every site along its shortest route")
    for s in sorted(sites, key=lambda s: dist[s.id]):
        if s.id != hub:
            out(f"  {s.name:<24} {dist[s.id]:>5} m")
    out(f"  {'TOTAL':<24} {star_total:>5} m")
    saving = star_total - total
    out("")
    out("Interpretation")
    out(f"  The MST connects all {n} sites with {total} m of cable, {saving} m "
        f"({100 * saving / star_total:.1f}%) less than the star design ({star_total} m).")
    degrees = [0] * n
    for u, v, _ in best.edges:
        degrees[u] += 1
        degrees[v] += 1
    leaves = [sites[i].name for i in range(n) if degrees[i] == 1]
    branching = sorted((i for i in range(n) if degrees[i] >= 3), key=lambda i: -degrees[i])
    out(f"  Branching sites (3 or more links): "
        + ", ".join(f"{sites[i].name} ({degrees[i]})" for i in branching))
    out(f"  End-of-line sites (a single link; one cable cut isolates them): {', '.join(leaves)}")
    out("  A tree has no redundancy: any single cut disconnects part of the campus. The MST is the")
    out("  cheapest backbone; a real design would add a few redundant links on top of it.")
    out("")
    env = environment_info()
    out(f"Environment: Python {env['python_version']} on {env['os']}, repeats = {args.repeats}")

    report = "\n".join(lines)
    print(report)
    (args.out_dir / f"h12_report{suffix}.txt").write_text(report + "\n", encoding="utf-8")

    with (args.out_dir / f"h12_mst_links{suffix}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["u", "v", "length_m", "u_name", "v_name"])
        for u, v, c in sorted(best.edges, key=lambda e: e[2]):
            w.writerow([sites[u].source_id, sites[v].source_id, c, sites[u].name, sites[v].name])

    if not args.no_plot:
        draw_map(sites, edges, best.edges, hub, total, star_total,
                 args.out_dir / f"h12_map{suffix}.png", args.data)
    return 0 if agree else 1


if __name__ == "__main__":
    sys.exit(main())
