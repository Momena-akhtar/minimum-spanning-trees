#!/usr/bin/env python3
"""Rebuild case_study/h12/links.csv (the candidate cable links) from sites.csv.

Author: Muhammad Muqtasid (455646) -- CS-251 DAA semester project, Topic T4, Group 07.

Where the data comes from
-------------------------
sites.csv holds 21 campus sites. Each site's latitude/longitude is the position of
the matching OpenStreetMap feature, named in the osm_feature column (a building,
or the centre of a hostel area). x_m / y_m are the same points in metres, using a
local flat projection:
    x = (lon - 72.979) * 111320 * cos(33.643 deg)      (metres east)
    y = (lat - 33.634) * 110574                         (metres north)

Which pairs become candidate links
----------------------------------
A pair of sites is a candidate link if
    * they are at most NEAR_M = 400 m apart in a straight line, or
    * one is among the other's K = 3 nearest sites, within MAX_M = 600 m.
The second rule makes sure that outlying sites (SMME, the main gate) still get
links.

Cost of a link
--------------
length_m = round(PATH_FACTOR * straight-line distance), with PATH_FACTOR = 1.3.
Cable follows footpaths and roads, not a straight line, and 1.3 is a typical
allowance for that detour. These are ESTIMATES. To use real measurements, edit the
length_m column of links.csv directly (for example with lengths measured along
paths on Google Maps) and do not rerun this script, which would overwrite them.

Usage
-----
    python src/build_case_links.py
"""

from __future__ import annotations

import argparse
import csv
import itertools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "case_study" / "h12"

PATH_FACTOR = 1.3
NEAR_M = 400.0
K = 3
MAX_M = 600.0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", type=Path, default=DATA_DIR)
    args = p.parse_args(argv)

    with (args.data / "sites.csv").open(newline="", encoding="utf-8") as fh:
        sites = list(csv.DictReader(fh))
    n = len(sites)
    pt = [(float(s["x_m"]), float(s["y_m"])) for s in sites]
    dist = [[math.dist(pt[i], pt[j]) for j in range(n)] for i in range(n)]

    pairs = {(i, j) for i, j in itertools.combinations(range(n), 2) if dist[i][j] <= NEAR_M}
    for i in range(n):
        nearest = sorted((j for j in range(n) if j != i and dist[i][j] <= MAX_M), key=lambda j: dist[i][j])[:K]
        pairs |= {(min(i, j), max(i, j)) for j in nearest}

    with (args.data / "links.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["u", "v", "length_m", "straight_m", "u_name", "v_name"])
        for i, j in sorted(pairs):
            w.writerow([i, j, round(PATH_FACTOR * dist[i][j]), round(dist[i][j]),
                        sites[i]["name"], sites[j]["name"]])
    print(f"wrote {args.data / 'links.csv'}: {len(pairs)} candidate links between {n} sites")
    return 0


if __name__ == "__main__":
    sys.exit(main())
