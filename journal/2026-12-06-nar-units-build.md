# 2026-12-06 — NAR units built, back-office

Asked (relayed from the prior-art session, owner's decisions of 2026-12-06 in DESIGN.md §7):
build the NAR units feature back-office only: the NAR tier store, the link tool with the
precedence and nearest-point rules, parcel layers skipped, a back-office report, the vault
source if the vault already supports it, tests; merge quietly, don't push.

## What exists now

- `src/nar.py`: civic keys and link rules (tiers exact / bag / name / letter, nearest point
  at ambiguous civics, the city's units win across every store covering a municipality,
  the per-release quiet-line buckets).
- `tools/nar_import.py`: release zip -> `data/nar/nar.db`, SCD-2 like a city store, identity
  `ADDR_GUID`, one snapshot per release, coordinates = the NAR's building point.
- `tools/nar_link.py`: rebuilds `unit_link` and `link_runs` in nar.db for every release
  against every city store's current rows; municipality of our points by LIO polygon
  (priorart/muni.py), of NAR rows by CSD name; writes `logs/nar-units.md` and `.json`.
- `nar_units = false` on grey, gorham-ware, haliburton, oliver-paipoonge, windsor (parcel
  polygons, per their TOML notes; grey confirmed Polygon in the vault's latest pull).
- `tests/test_nar_link.py`: 12 tests (keys, precedence across stores, parcel skip,
  nearest point, Structure preference, letter tier, quiet-line buckets, importer and an
  end-to-end link run on synthetic stores).

## Run

**Import** (`data/nar/nar.db` in the main checkout, detached, log
`logs/nar-import-2026-12-06.log`): four snapshots in 19 min, 5.6 GB before the link tables.

| release | rows | unchanged | new or modified | time |
|---|---|---|---|---|
| 202412 | 6,247,557 | — | 6,247,557 | 224 s |
| 202507 | 6,245,263 | 4,860,680 | 1,384,583 | 273 s |
| 202512 | 6,245,550 | 6,133,213 | 112,337 | 322 s |
| 202606 | 6,246,543 | 6,148,875 | 97,668 | 300 s |

Three tries before this one: the default SQLite cache made the 6 M random-key insert
I/O-bound (4.5 GB of WAL in 10 min, killed; now an 8 GB cache, temp_store MEMORY and inserts
in key order); FED_CODE / ER_CODE dropped from props before they churned on the federal
redistribution; and 202412 names the building point `REPPOINT_LATITUDE/LONGITUDE`, so the
first full load had no coordinates (now renamed; it is the same point as later releases'
`BG_*`, 4 cm apart at the median on 20k Toronto buildings). Coordinates now hash at 5 dp,
like the city stores.

The 22% churn at 202507 is the release, not the importer: from 202507 on, StatCan publishes
no building point for about 18% of Ontario buildings (842k addresses in 202507, 753k
buildings blank in 202512, 747k in 202606), where 202412's `REPPOINT` filled every one.
Coordinates moved by more than 5 dp on ~70k more (spread across cities: a real point
update). The store keeps what each release says. For linking it only means the nearest-point
tie-break falls back to Structure at those buildings.

**Links** (`tools/nar_link.py`, log `logs/nar-link-2026-12-06.log`): 88 stores loaded (83
point layers) in 124 s, then ~4.65 M links a release, 26 min in all.

Latest release (202606), against the prototype of 2026-12-05:

- **Units gained across all stores, distinct: 1,465,576.**
- **Toronto:** 849,806 gained at 99.3% (prototype ~849.5k at 99.3%).
- **London:** 69,880 (prototype ~69.9k).
- **Kitchener:** 99.8% attach (prototype 97.5%; the letter tier and the bag fixes).
- **Mississauga:** 15,903 gained and 110,796 counted only, since peel-region lists most of its
  units (prototype guess 15 to 24k).
- **Ottawa:** 110,275 gained at 91.8%.
- **Peel-region and waterloo-region** list most units themselves, so most of theirs are
  counted only.

Below 75% match: grey-assigned-addresses 3.8%, hastings 62.2%, kingsville 69.7%, lanark
70.9%, blue-mountains 72.5%, sdg 72.6%, prince-edward-county 73.7% and wellington 74.4%.
All are point layers by their TOML notes, so none is a parcel candidate. grey-assigned is a
partial layer. The rest are likely street-name spelling gaps; parked in TODO.md.

Quiet line, per release pair (at buildings where NAR units show; full tables in
`logs/nar-units.md`):

- **Small everywhere,** in the hundreds a store.
- **Toronto 202512 → 202606** is the outlier: 3,814 units no longer listed. Of 12,129 Toronto
  unit rows closed at 202512, 8,132 continue as modified rows. The ~4k real removals are led
  by 17 Anndale Rd, which dropped 234 of 235 units.

## Decisions taken here (parked in TODO.md where the owner may want a say)

- Loaded 202512 as well: it sits inside the asked range (202412 to 202606) and was missing
  from prototype-nar/data; postal-codes holds it. Skipping it would have made the
  202507 -> 202606 quiet line span two releases.
- Older releases (2022, 2023, 202406) not loaded: TODO decision.
- Vault: address-vault takes only GeoJSON/shapefile sources; NAR zips are CSV. Parked, the
  zips are in postal-codes and backed up by kk-backups.
- `unit_link` carries three columns beyond the spec (`nar_units`, `shown`, `municipality`):
  the precedence result has to live somewhere, and the report needs the counts.
- Parcel stores take part in precedence (a unit they list makes the civic counted-only)
  but get no links.
