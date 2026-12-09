# 2026-12-05 — PVNC school-board address compilation onboarded as `pvnc`

Asked (side session of the prior-art gap pass, `2026-12-05-prior-art-gap.md`): evaluate the
Peterborough Victoria Northumberland and Clarington Catholic DSB layer
`PVNCapp2026_gdb/FeatureServer/4` and onboard it if it qualifies. It does: tracked in the
vault, `publish_reports = false`, licence "None published". Config and its evidence:
`datasets/pvnc.toml`.

## The layer

- `https://services9.arcgis.com/7t7WAQcMAP2svZzG/arcgis/rest/services/PVNCapp2026_gdb/FeatureServer/4`,
  "addressPoints", 194,692 points, Web Mercator, maxRecordCount 2000, capabilities **Query
  only**. editorTrackingInfo lists allowAnonymousToUpdate/Delete, but that has no effect
  while editing is off.
- Item `53bd985441af4d3cb3a3f4c6cdc11cef`, owner `tedmondstone_STSCO` (Tom Edmondstone).
  - The same owner publishes the "PVNC Find a School" apps, which this layer feeds, plus bus
    routes, stops and school points. The provider is recorded as the board ("Find a School
    app data").
  - `_STSCO` reads as Student Transportation Services of Central Ontario, the busing
    consortium. That is inferred: the org exposes no name, and the item has no description,
    licence or access text.
- Six fields: `ASSESSM_11` (civic address), `ASSESSM_12` (municipality, 24 values),
  `ASSESSM_15` (assessment-abbreviated street), `AddressPt` (= 11 + ", " + 12 on every row),
  `ASG` (codes 251–257 that partition the board area geographically; blank outside it), and
  OBJECTID. The ASSESSM_ names suggest an assessment-roll join.
- Extent lon −79.21..−77.41, lat 43.87..44.91. 8,112 rows have no civic number (parcels on a
  named road, e.g. "7TH LINE").

## 2025 vs 2026 editions: a frozen copy

| | PVNCapp_gdb (old) | PVNCapp2026_gdb (tracked) |
|---|---|---|
| item created | 2023-06-07 | 2026-01-08 |
| data last edited | 2025-12-08 | 2026-01-08 |
| rows | 194,692 | 194,692 |

Same OBJECTID set, identical attributes on every row, and one point moved (843 LIFFORD RD,
Kawartha Lakes, ~290 m). The 2026 service is a re-publish of the December 2025 data, and its
data has not been edited in the 11 months since. That is **one rename after ~2.5 years of
in-place overwrites, not a proven yearly rename**. Cadence handling:

- Daily pulls will be byte-identical. The 90-day `source-stale` alert (`tools/source_alerts.py`)
  will fire around 2027-03; that is expected, the same as kingsville.
- **Re-point trigger:** a `PVNCapp20NN_gdb` appearing in the org's service list, or
  editingInfo moving on either service. On re-point, keep this store if the synth keys
  survive; otherwise re-baseline (the repoint-rebaseline rule).
- The old edition is a provable duplicate (one coordinate apart) and is not tracked.

## Coverage against what we hold and NAR 202606

Points binned to LIO municipalities (`priorart/muni.py`). "Matched" means one of our stores
(kawartha-lakes, durham, peterborough, peterborough-county, cobourg, quinte-west, hastings)
has a point with the same civic number within 150 m.

| municipality | pvnc rows | NAR 202606 locations | ours before | numbered | matched in ours |
|---|---|---|---|---|---|
| KAWARTHA LAKES | 38,676 | 35,974 | 44,239 | 37,162 | 34,225 (92%) |
| CLARINGTON | 33,762 | 34,616 | 38,140 | 32,899 | 31,216 (95%) |
| PETERBOROUGH | 27,120 | 26,941 | 34,044 | 26,965 | 26,807 (99%) |
| QUINTE WEST | 17,252 | 17,599 | 20,300 | 15,905 | 15,171 (95%) |
| SELWYN | 9,293 | 8,395 | 9,288 | 8,966 | 8,364 (93%) |
| **TRENT HILLS** | 7,888 | 6,501 | 7 | 7,213 | 3 |
| COBOURG | 7,174 | 7,247 | 7,846 | 6,966 | 6,895 (99%) |
| **PORT HOPE** | 6,845 | 6,624 | 0 | 6,645 | 0 |
| TRENT LAKES | 6,794 | 5,095 | 6,713 | 6,480 | 5,843 (90%) |
| **BRIGHTON** | 5,704 | 5,254 | 4 | 5,340 | 0 |
| **HAMILTON (TOWNSHIP)** | 4,930 | 4,297 | 0 | 4,699 | 1 |
| HAVELOCK-BELMONT-METHUEN | 4,458 | 2,364 | 4,612 | 4,206 | 3,784 (90%) |
| NORTH KAWARTHA | 4,298 | 3,157 | 4,300 | 4,009 | 3,574 (89%) |
| DOURO-DUMMER | 4,049 | 3,435 | 4,055 | 3,823 | 3,186 (83%) |
| CAVAN MONAGHAN | 3,930 | 3,727 | 4,707 | 3,735 | 3,172 (85%) |
| **ALNWICK/HALDIMAND** | 3,793 | 2,988 | 0 | 3,456 | 0 |
| OTONABEE-SOUTH MONAGHAN | 3,415 | 3,193 | 3,613 | 3,184 | 2,540 (80%) |
| **CRAMAHE** | 3,216 | 2,782 | 0 | 2,936 | 0 |
| ASPHODEL-NORWOOD | 2,061 | 2,047 | 2,267 | 1,956 | 1,666 (85%) |
| Scugog / Stirling-Rawdon / Highlands East / outside | 34 | | | | |

- The six bold municipalities are the Northumberland gap: 32,376 pvnc rows against 28,446
  NAR locations, and about 30,285 numbered addresses that match nothing we track.
- Where we already have a source, our municipal layers hold more rows than this compilation
  (units and secondary points). The 1–20% unmatched there are mostly number or offset
  mismatches; this pass did not separate those from genuinely missing addresses.
- The compilation reaches Quinte West (Hastings, outside the board) but not Belleville.

## Config decisions (datasets/pvnc.toml)

- **Identity:** synthesized from number + street + unit + 5 dp point. OBJECTID is
  sequential, and there is no GlobalID. Geometry is stable across the republish.
- **Number and unit:** `number_unit_from_full` splits ASSESSM_11 around ASSESSM_15.
  - 1,860 rows get a unit, measured on the stored baseline.
    - About 1,340 look like real units: a tail used by fewer than 3 civic numbers on its
      street and not a street word ("50 MILL ST N 101", "16B", "REAR").
    - About 520 are the street's own tail. About 240 are a type or direction word that
      ASSESSM_15 omits (CRES, RD, DR). The rest are numbered-road and island suffixes shared
      by many numbers ("SHADOW LAKE RD 3" ×26, "KIRKFIELD RD 6" ×26, "STONY LAKE ISLAND 72").
    - The split is a pure function of the two columns, so these are stable. The tail is also
      what separates "134 SHADOW LAKE RD 55" from "134 SHADOW LAKE RD 4" in the key, so the
      config stays.
  - 692 numbers keep a spaced letter suffix ("331 B"), 143 carry "1/2", 4 are not digit-led
    ("R", "H", "AA1000", "FR72"), and 8,109 rows have no number.
  - The first baseline used `number_from_full` with no unit in the key: 8 rows collided,
    because units of one building share a point. That store was new and only this session's,
    so it was deleted and re-imported from the same vault pull.
- **ignore_fields = ["AddressPt"]:** an exact echo. It was set before the baseline, so
  there is nothing to backfill. Without it, a municipality change would touch two fields and
  the boundary class could never fire.
- **[classes] boundary:** `["ASSESSM_12", "ASG"]`.

## Baseline

- `run.py update --city pvnc`: snapshot 1, 194,690 rows. Two collisions were dropped: "132 A
  ELGIN ST" twice, byte-identical; and "148 THIRD ST 101", whose street column doesn't match
  its address, so no unit splits out.
- Vault `catalog.db` holds the source row (enabled), the 2026-12-05 snapshot (194,692
  features, 59.6 MB on disk), and pull job `done`.
- Backup rule: no existing store was touched, so there was nothing to back up.

## Gap figures after (`measure.py ours render`, `gaps.py`)

| | before | after |
|---|---|---|
| municipalities covered (≥1 row) | 282 | 286 |
| gap municipalities (ours < 5% NAR locations) | 153 | 147 |
| NAR rows in gap municipalities | 299,596 | 267,639 |

Exactly the six above left the gap list, and none joined. The closure comes from a frozen,
unlicensed third-party compilation, not from a municipal layer we track daily.

## Lead seen in passing

`gaps.py` matches ST THOMAS (20,169 NAR rows, gap) to the Thames Valley DSB layer
`addresspoints-20220127v4`, a January 2022 merge of 264,259 points with no licence. It is
the same kind of school-board compilation and worth the same evaluation.
