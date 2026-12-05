# 2026-12-05 — prior art re-measured: where we are behind and why

Asked: "why are we behind other services". `priorart/measure.py all` re-run (81 datasets,
NAR 202606, Overture 2026-11-18.0, OA batch as of 2026-11-19). Back-office report only;
`docs/prior-art/` (public, written by `render.py --public`) left at 2026-10-21.

## Numbers

| | ours | NAR 202606 | Overture 2026-11-18.0 |
|---|---|---|---|
| municipalities with ≥1 row (of 414) | 281 (269 on 10-21) | 414 | 392 |
| rows binned to a municipality | 5,213,673 | 6,211,604 | 5,424,604 |
| unit filled | 16% | 35% | 39% |

- **Overture is not a separate comparator.** All 5,433,763 Ontario rows are dataset
  `ca/countrywide`, OpenAddresses' upload of the NAR ("Adapted from Statistics Canada,
  National Address Register, 2025-07-29"). Row count identical in the 10-21 and 11-18
  releases, so Overture carries a NAR vintage one behind StatCan's own (202606), minus ~13%.
- **The row gap splits cleanly in two.** In the 261 municipalities we cover (≥5% of NAR
  locations) we hold 5.21 M rows against 3.90 M NAR locations (134%), and no municipality is
  under 80%. The ~0.7 M short of NAR's 5.91 M rows there is units: NAR 2.13 M unit rows, ours
  0.75 M. The other ~0.3 M is 153 municipalities with nothing (4.8% of NAR rows, down from
  6.1% on 10-21: timmins, leamington, kingsville, lanark).
- **Gap municipalities vs the sibling catalogue** (`ontario-osm-data-sources` portals.csv):
  101 no portal found, 43 web viewer only, 7 an ArcGIS server with no address layer seen.
  Largest: Belleville 26.9k NAR rows, St Thomas 20.2k, Lakeshore 16.2k, LaSalle 12.6k,
  Clarence-Rockland 11.3k, Essex 9.6k, Russell 8.5k, Port Hope 8.1k, Kenora 7.8k.
- **Third-party compilations that reach gap municipalities** (no licence: vault-only per
  vault-tracks-everything): PVNC Catholic board `pvncapp2026-gdb-addresspoints`, 194,692
  points over Peterborough, Kawartha Lakes, Northumberland and Clarington, would reach Port
  Hope, Trent Hills, Brighton, Cramahe, Alnwick/Haldimand, Hamilton Twp (~32k NAR rows).
  TVDSB's 2022 merge reaches St Thomas but is a frozen 2022 copy.
- **OpenAddresses**: the 11 OA sources with no match are dead or static cache zips. The
  batch shows 0 of 85 Ontario sources run in the last 14 days (latest 2026-11-19); possibly
  a stalled batch, not checked further.
- NAR coordinates are blockface centroids (StatCan user guide), not rooftop/entrance points.

Gap list with catalogue joins: regenerate with the scratch `gap_join.py` logic (ours max per
municipality from `coverage.csv` < 5% of NAR 202606 locations).

## Correction, same day

The blockface line above is wrong. The NAR's `BG_X/BG_Y` (what OpenAddresses and Overture
use) are building points, about 1 m from kitchener's own; only `BF_REPPOINT_*` (202606+) is
the blockface point, about 40 m off. Measured in `prototype-nar/UNITS.md` (branch
claude/nar-units-946348). After the follow-up sessions the gap is 141 municipalities,
230,474 of 6,246,543 NAR rows (3.7%): pvnc took six, the viewer probe six.
