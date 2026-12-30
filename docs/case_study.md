# Case study: minimum-cost fibre network for the NUST H-12 campus

Author: Muhammad Muqtasid (455646), CS-251 DAA, Topic T4, Group 07.
Code: [`src/case_study.py`](../src/case_study.py) and
[`src/build_case_links.py`](../src/build_case_links.py).
Data: [`case_study/h12/`](../case_study/h12). Outputs: [`case_study/output/`](../case_study/output).

## 1. Application context

The university wants to connect 21 campus sites to the SEECS server room by fibre-optic
cable: schools, the library, the main office, NSTP, services, the boys' and girls' hostel
areas, and Gate 1. Cable is laid along existing paths between nearby sites, and its cost
grows with its length. The question is which links to lay so that every site can reach
every other site (and therefore the server room) at the least total length of cable.

## 2. Data source and construction

**Site positions are real.** Each site in `sites.csv` takes the latitude and longitude of
the matching OpenStreetMap feature, named in the `osm_feature` column: the SEECS PG
Block, the NUST Central Library, Masjid-e-Rehmat, Gate-01, the Ghazali hostel area, the
Ayesha hostel, and so on. They were extracted on 19 December 2026. `x_m` and `y_m` are the
same points in metres, east and north of 33.634° N, 72.979° E. The layout was checked
against the live OpenStreetMap view: the library sits inside Indus Loop, the Sports
Complex is south-east of it, the Medical Centre is to the east, and the hostels and NUST
Lake are to the south-west.

**Candidate links** (`links.csv`, built by `src/build_case_links.py`): two sites are
joined if they are at most 400 m apart, or if one is among the other's 3 nearest sites
(within 600 m), so that outlying sites such as SMME and Gate 1 still get links. This gives
58 candidate links.

**Link lengths are estimates.** `length_m` = 1.3 × the straight-line distance between
the two real positions, rounded to a whole metre. Cable follows paths rather than a
straight line, and 1.3 is a typical allowance for that detour. Section 8 checks this
estimate against routes measured along mapped campus paths. An earlier attempt at routing,
on a smaller OpenStreetMap extract, was dropped because it gave unrealistic detours: for
example, 555 m from SADA to ASAB, which are 98 m apart. The fuller extract used in
section 8 gives 99 m.

*Limitation.* The totals in §5 are estimates of real cable length, not surveyed values.
The tree depends only on the order of the link lengths, so the size of the factor does not
matter as long as it is the same for every link. Real detours differ from link to link, so
real lengths can change the tree; section 8 measures by how much. To use surveyed lengths,
edit `length_m` in `links.csv` and rerun `src/case_study.py`; nothing else needs to change.

## 3. Mapping the data to the algorithm's input

| Application | Graph |
|---|---|
| campus site | vertex (ids 0–20, `sites.csv`) |
| possible cable route between two nearby sites | undirected edge (`links.csv`) |
| cable length in metres | non-negative integer edge cost |
| set of links to lay | spanning tree |
| cheapest network that reaches every site | minimum spanning tree |

**Assumptions and constraints.**
- The cost of a link is proportional to its length. Trenching, ducts and labour are
  assumed to cost the same per metre everywhere.
- Every candidate link can be built, and links can only meet at sites. No junctions
  between sites, so this is a spanning tree problem, not a Steiner tree problem.
- Bandwidth and redundancy are ignored: the MST is the cheapest backbone, not a
  fault-tolerant network.
- The candidate graph must be connected. The algorithms would report a disconnected
  campus.

## 4. Running it

```powershell
python src/case_study.py                                         # all 21 sites
python src/case_study.py --subset 0,1,5,8,9,15,19 --tag 7site    # 7-site hand check
python src/build_case_links.py                                   # only to rebuild links.csv from sites.csv
```

Each run writes the graph in the project's input format (`case_study/h12/h12_fibre*.txt`),
so the standard tool also works on it:

```powershell
python src/run_algorithm.py --algorithm all --input case_study/h12/h12_fibre.txt --show-edges
```

## 5. Result (21 sites)

All registered algorithms return a valid spanning tree of **5,688 m**: 20 links, every
site reached, no loop, every link a candidate. They all agree on the total.

| link | m | link | m |
|---|---|---|---|
| Central Library – Main Office | 100 | SEECS – Central Library | 249 |
| SADA – ASAB | 128 | NSTP – Girls Hostels | 293 |
| RIMMS – Central Mosque | 136 | NICE – Boys Hostels | 300 |
| SADA – IGIS | 156 | NSTP – Medical Centre | 348 |
| IGIS – RIMMS | 171 | Main Office – Sports Complex | 356 |
| SADA – Concordia-1 | 187 | NBS – Concordia-1 | 369 |
| NBS – S3H | 203 | SCME – IESE | 434 |
| S3H – Girls Hostels | 203 | SEECS – Boys Hostels | 469 |
| IESE – Concordia-1 | 211 | NSTP – Gate 1 | 502 |
| SEECS – NBS | 232 | SMME – Boys Hostels | 641 |

The map is in `case_study/output/h12_map.png`, and the full report is in `h12_report.txt`.

**Baseline.** The proposal compares the MST with wiring every site straight to the SEECS
server room. To stay realistic, each of those dedicated cables follows the shortest chain
of candidate links (computed with Dijkstra) instead of a straight line through buildings.
That star design needs **13,330 m**, so the MST saves **7,642 m (57.3%)**.

**Interpretation.**
- From SEECS the tree splits three ways:
  - north through NBS to the Concordia-1, SADA and IGIS school cluster, and on to IESE
    and SCME;
  - east through S3H and the girls' hostels to NSTP, the Medical Centre and Gate 1;
  - south-west through the boys' hostels to NICE and SMME.

  The library, main office and Sports Complex form a short fourth branch.
- **NBS–Concordia-1 (369 m)** is the only link between the north-west cluster (eight
  sites) and the rest of campus. Likewise, **SEECS–Boys Hostels (469 m)** is the only link
  to the south-west. These are the links whose failure would cut off the most sites.
- Eight sites are end-of-line, with only one link each: SMME, SCME, NICE, ASAB, the
  Medical Centre, the Sports Complex, the Central Mosque and Gate 1. A real design would
  buy the MST and then add a few redundant links, starting with a second route into the
  north-west cluster.
- The star design costs more than twice as much because the dedicated cables to distant
  sites, such as IESE (1.6 km) and Concordia-1 (1.5 km), repeat path segments that other
  sites' cables already use. The MST lays each segment only once.

## 6. Validation

1. **Automatic structural check** (`validate()` in `src/case_study.py`): exactly n − 1
   links, every site in one component, no loop, every link is a candidate, and the reported
   total equals the sum of the links. This passes for every algorithm.
2. **Cross-algorithm check:** Kruskal, matrix Prim and (once added) heap Prim must give
   the same total. The chosen links may differ only where costs tie.
3. **Hand check on 7 sites** (below): the hand-computed total equals the program's
   1,343 m. `tests/test_case_study.py` checks this on every test run.

## 7. Hand check: 7-site version

Sites: SEECS, NBS, S3H, Central Library, Main Office, Sports Complex, Girls Hostels (ids
0, 1, 5, 8, 9, 15, 19). These are the 16 candidate links among them, cheapest first:

| # | link | m | # | link | m |
|---|---|---|---|---|---|
| 1 | Library–Main Office | 100 | 9 | NBS–Library | 329 |
| 2 | NBS–S3H | 203 | 10 | S3H–Library | 338 |
| 3 | S3H–Girls | 203 | 11 | Main Office–Sports | 356 |
| 4 | SEECS–NBS | 232 | 12 | SEECS–S3H | 385 |
| 5 | SEECS–Library | 249 | 13 | Library–Sports | 388 |
| 6 | S3H–Main Office | 260 | 14 | Main Office–Girls | 395 |
| 7 | SEECS–Main Office | 303 | 15 | NBS–Girls | 401 |
| 8 | NBS–Main Office | 306 | 16 | Library–Girls | 491 |

**Kruskal by hand** (scan links cheapest first; accept a link only if its ends are in
different groups):

| step | link | m | decision | groups after the step |
|---|---|---|---|---|
| 1 | Library–Main Office | 100 | accept | {Lib, MO} |
| 2 | NBS–S3H | 203 | accept | {Lib, MO}, {NBS, S3H} |
| 3 | S3H–Girls | 203 | accept | {Lib, MO}, {NBS, S3H, Girls} |
| 4 | SEECS–NBS | 232 | accept | {Lib, MO}, {SEECS, NBS, S3H, Girls} |
| 5 | SEECS–Library | 249 | accept | {SEECS, NBS, S3H, Girls, Lib, MO} |
| 6–10 | S3H–MO, SEECS–MO, NBS–MO, NBS–Lib, S3H–Lib | 260–338 | reject (loop) | unchanged |
| 11 | Main Office–Sports | 356 | accept | all 7 sites, 6 links: stop |

Total = 100 + 203 + 203 + 232 + 249 + 356 = **1,343 m**.

**Matrix Prim by hand**, starting at SEECS. Each row shows key[v] after the step. `∞`
means there is no link yet, and `*` marks a site that has already joined the tree.

| step | joins (via, m) | NBS | S3H | Lib | MO | Sports | Girls |
|---|---|---|---|---|---|---|---|
| 0 | SEECS (start) | 232 | 385 | 249 | 303 | ∞ | ∞ |
| 1 | NBS (SEECS, 232) | * | **203** | 249 | 303 | ∞ | **401** |
| 2 | S3H (NBS, 203) | * | * | 249 | **260** | ∞ | **203** |
| 3 | Girls (S3H, 203) | * | * | 249 | 260 | ∞ | * |
| 4 | Lib (SEECS, 249) | * | * | * | **100** | **388** | * |
| 5 | MO (Lib, 100) | * | * | * | * | **356** | * |
| 6 | Sports (MO, 356) | * | * | * | * | * | * |

Bold values were lowered in that step. For example, in step 3 the Girls Hostels offer
Main Office a link of 395 m, which does not beat its current key of 260. Total =
232 + 203 + 203 + 249 + 100 + 356 = **1,343 m**. Both algorithms choose the same 6
links, which matches `case_study/output/h12_report_7site.txt`.

## 8. Check against real campus paths

`src/build_routes.py` measures the same 58 candidate links along real paths and writes
`links_routed.csv`. The results in §5 still use the estimates in `links.csv`.

**Method.** The network is every road and footpath in OpenStreetMap on 30 December 2026
(`campus_network.json`), plus four stretches missing from the map, traced by eye from aerial
images (`traced_paths.json`): two parts of the walkway from S3H round to the Main Office, the
open ground between NBS and S3H, and the staircase from the main road down to the gym and
Sports Complex. A link's length is its shortest route through this network. Path junctions
are used only for measuring. They do not become vertices, because an MST would then have to
reach every junction, and making them optional is the Steiner tree problem.

**Result.**

| | Estimated (§5) | Along real paths |
|---|---|---|
| MST | 5,688 m | 5,560 m |
| Star design from SEECS | 13,330 m | 12,823 m |
| Saving | 57.3% | 56.6% |

- The MST totals differ by 2.3%, and 19 of the 20 links are the same. The one change is that
  NICE–Central Mosque (520 m) replaces SEECS–Boys Hostels (543 m).
- The median detour over the 58 links is 1.25 times the straight line, close to the assumed
  1.3. Single links vary much more, from 1.0 (Central Library–Main Office) to 2.2
  (NSTP–Girls Hostels, which has woodland in between).

**Sensitivity.** Each site is one point in the middle of its building, so the method needs a
rule for where cable may enter. A site can join any path point up to 30 m further away than
the nearest one. This choice matters:

| Allowance | MST | Links shared with §5 |
|---|---|---|
| 5 m | 7,367 m | 15 of 20 |
| 15 m | 6,383 m | 17 of 20 |
| 30 m (used) | 5,560 m | 19 of 20 |
| 50 m | 5,262 m | 20 of 20 |

A small allowance forces every cable through one side of a building, which overstates the
lengths. The real entry points would settle this.

**Limits.** These are map measurements, not a survey. The traced stretches are approximate,
and lengths can shift by about 10 m with small changes in how paths are sampled. Two links
that follow the same path are each counted in full, although they could share a trench.
