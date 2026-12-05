# 2026-12-05 — Behind the viewers: six gap municipalities onboarded, 21 more queued

Asked (side session of the prior-art gap pass, `2026-12-05-prior-art-gap.md`): for the gap
municipalities whose sibling-catalogue reach was `viewer` or `on-server` (50), find whether an
address layer is reachable behind the viewer, and onboard what qualifies (biggest six, the rest
queued). Findings table for every one: `priorart/viewer-probe.md`.

## What the viewers were

- **CGIS publicmaps (SLIMS Viewer)** behind 28 of the 52 rows (50 in scope plus St Thomas and
  Hamilton Township, which gaps.py files under `layer`). 23 are SLIMS clients with a "Civic
  Addresses" dataset that the vault's existing `slims` fetcher pulls, all but Kearney as is (the timmins route,
  built 2026-10-31). Blind River is a client without one; Trent Hills, Perry, Neebing and Black
  River-Matheson are still on legacy CommunityPAL (no export). A sweep of the 99 `none` gap
  municipalities as SLIMS client names (one page fetch each) found six more: Cochrane, Huron
  Shores, Mattawa, Smooth Rock Falls, Armstrong, Joly.
- **Geocortex** (County of Essex hosted): the site's `REST/sites/<site>/map?f=json` names the
  backing servers. Lakeshore's is its own gis.lakeshore.ca with a live address-point layer.
  Essex's has parcels only. Prescott-Russell's proxies a token-gated server: dead for all 8
  members.
- **VertiGIS** (Renfrew): the web map's layers are the county org's. The county's points omit
  Deep River and Pembroke and hold 3 Head, Clara & Maria rows; its public parcel layer covers
  Deep River (roll prefix 4796) and HCM (4798) with civic numbers.
- **CartoVista** (St Thomas): proprietary services, terms Accept before the map. Not accepted.
- **AGOL orgs** (Kenora, Elliot Lake, Espanola, Fort Frances, Belleville): no points anywhere;
  Espanola has a clean parcel layer, Fort Frances a 2022-frozen one, Belleville a 2025-frozen
  one carrying an owner-derived code.

## Onboarded (six, all `publish_reports = false`, no licence published)

| slug | source | baseline rows | identity |
|---|---|---:|---|
| lakeshore | gis.lakeshore.ca `Fire/FireFieldMap/MapServer/10` | 16,789 | `ARN`: the town's address-point id, assigned at creation, never reused (L_00001..L_34172) |
| west-nipissing | CGIS `WestNipissing` 53738 + parcels 53734 | 7,930 | number + roll + 5 dp (3 exact collisions dropped) |
| temiskaming-shores | CGIS `TemiskamingShores` 13206 + 99280 | 6,539 | number + roll + 5 dp |
| kapuskasing | CGIS `Kapuskasing` 103662 + 107064 | 3,526 | number + roll + 5 dp |
| east-ferris | CGIS `EastFerris` 49684 + 49682 | 2,962 | number + roll + 5 dp |
| iroquois-falls | CGIS `IroquoisFalls` 60404 + 60402 | 3,706 | number + roll + 5 dp |

- Lakeshore was piloted end to end first (update, report, pytest 505 passed, landing diff only
  its row), then the five CGIS clients one at a time with a pause between, to be polite to
  cgis.com.
- Vault `catalog.db`: a source row (enabled), a 2026-12-05 snapshot and a `done` pull job for
  each.
- Backup rule: every store was new; no existing store was touched, so there was nothing to back
  up.
- Terms read per client: West Nipissing, Temiskaming Shores and Kapuskasing show CGIS's
  CommunityPAL disclaimer (same text as timmins); East Ferris and Iroquois Falls show none. The
  OGL-Ontario line on those pages attributes the LIO basemap tiles only.
- Parcel join rates: 100 / 93.1 / 100 / 99.8 / 83.2 % (Iroquois Falls is the lowest of the
  tracked CGIS clients; timmins is 86.3 %, the fetcher's floor 50 %).

## Queued (TODO.md §2, "Viewer-probe queue")

- 21 ready CGIS clients, Cochrane (2,600 points) first. Each is a toml clone and a baseline.
- Not ready: Kearney (0 % parcel join), Huron Shores (number in `address_with_qualifier`),
  Armstrong (different column names; the fetcher needs an option).
- Parcel fallbacks for the owner: clean ones (Essex `EssexGE/26`, Espanola, Red Lake, Renfrew
  parcels for Deep River and HCM). Belleville and Fort Frances are listed but not candidates as
  they stand (frozen; Belleville's row carries an owner-derived code). The vault's arcgis fetch
  asks `outFields=*`, so a layer joining owner names (Belleville MPAC, Essex `EssexGE/25`) must
  never be pulled.

## Gap figures after (`measure.py ours render`, `gaps.py`)

| | before (after pvnc) | after |
|---|---|---|
| municipalities covered (≥1 row) | 286 | 290 |
| gap municipalities (ours < 5 % NAR locations) | 147 | 141 |
| NAR rows in gap municipalities | 267,639 | 230,474 |
| reach: viewer / on-server | 42 / 5 | 36 / 5 |

Exactly the six onboarded municipalities left the list (ours vs NAR rows: Lakeshore 16,781 /
16,206; West Nipissing 7,929 / 7,676; Temiskaming Shores 6,537 / 4,676; Kapuskasing 3,526 /
4,326; East Ferris 2,960 / 2,180; Iroquois Falls 3,703 / 2,101). The 147 baseline already
includes pvnc's six (Northumberland), onboarded by the sibling session the same night.
Onboarding the 21 ready clients would take another 21 municipalities and 18,964 NAR rows
out; the big remaining blocks are Belleville (26.9k), St Thomas (20.2k), Prescott-Russell (~45k,
token-gated) and LaSalle / Essex (no points).

## Side notes

- gaps.py matches portals by bare name, so "HAMILTON (TOWNSHIP)" picked up the City of
  Hamilton's `on-server,own` reach. Cosmetic; the township is covered by pvnc now anyway.
- Not written back to the sibling catalogue (`ontario-osm-data-sources`): that is another repo
  and the edits were not trivial (27 portals change platform and reach). The findings table is
  the record; a catalogue pass can lift from it.
