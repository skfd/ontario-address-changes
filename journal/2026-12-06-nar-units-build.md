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

RESULTS_PLACEHOLDER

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
