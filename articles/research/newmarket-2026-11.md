# Research notes — Town of Newmarket, 2026-11

Raw findings behind `articles/researched/newmarket-2026-11.md`. Notes, not prose.
Window: net 2026-10-28 → 2026-11-25; 3 snapshots inside the month (11-04, 11-17, 11-25);
30 pull days (11-01 .. 11-30), 0 failed. Month `[complete]` in `--months`. No `newmarket`
flag in `flags.toml` (the only Newmarket mentions sit in a reviewed `york` flag note), so
nothing is HELD. Research done 2026-12-07.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found. **FAILED** = fetch refused or missing.

---

## 0. Store-side findings

Rows 34,922 → 34,930 (+8). Brief: added 34, removed 26, splits 2; gross = net.
Identity key is the source's `GLOBALID` (datasets/newmarket.toml), so a new GLOBALID on
the same address reads as one retired + one added. Snapshot ids: 12 = 10-28, 19 = 11-04,
32 = 11-17, 40 = 11-25.

**The 26 retirements are all re-issued records; no address number left the file.**
- 15 = units 1–15 of 835 Gorham St (old ids ended at snap 19, new from 32).
- 8 = 1019, 1025, 1029, 1033, 1037, 1041, 1045, 1051 Wildwood Dr (new ids from 11-04).
- 1 = 620 Haines Rd (new id 11-04). 1 = 38 Keffer Cir (new id 11-25).
- 1 = a second "17645 Yonge St" point (see below).
Added 34 = those 26 again + 8 genuinely new. Reconciles exactly.

**The 8 new addresses — all STATUS `RES_ADU`**, each beside an existing house:
- 11-04: 1029B Wildwood Dr (ward 2), 620B and 620C Haines Rd (ward 4), 649B McGregor Farm
  Trail (ward 7).
- 11-17: 80B Nelson Cir (ward 6), 321B Towercrest Dr (ward 5), 357B Spruce Grove Cres
  (ward 7).
- 11-25: 38B Keffer Cir (ward 6).
- Host houses 649 McGregor Farm Trail, 80 Nelson, 321 Towercrest, 357 Spruce Grove on file
  since the first snapshot (2026-10-16), untouched. 1029 Wildwood, 620 Haines, 38 Keffer
  were re-issued the same day their B/C arrived.
- RES_ADU rows on file: 1,124 at 10-28 → 1,132 at 11-25 (+8). File total 34,930, so about
  one address in 31.

**835 GORHAM ST, units 1–15** (brief lists as a 15-unit split, parent remains). Not a split
this month: units 1–15 were on file from the first snapshot, STATUS `PROPOSED`. On 11-17
all 15 came back under new GLOBALIDs with STATUS `RES_UNIT`, coordinates identical (0.0 m).
The plain 835 Gorham St (RES_MAIN) unchanged since 10-16. PROPOSED rows on file 836 → 821
(−15). Nearest other addresses: 209 Alexander Rd 32 m, 850 Sparrow Rd 72 m (lookup --near).
Lookup span "..11-04 / 11-17.." is one update between consecutive snapshots, not a gap.

**620 HAINES RD** (brief: split, parent retired): same re-issue — 620 retired and back the
same snapshot, moved 1.9 m, with 620B and 620C new. Not a retirement.

**WILDWOOD DR 1019–1051 (odd)**: eight houses re-issued 11-04, points moved 2.6–4.9 m;
only 1029 gained a B. The even side (1022–1050) untouched.

**38 KEFFER CIR**: re-issued 11-25, moved 0.8 m, with 38B new.

**17645 / 17665 YONGE ST**: the file had two RES_CONDO_MAIN points reading "17645 YONGE ST"
in MUN_ADD. One (44.05852, -79.47938) carried STREET_NO 17665. On 11-17 it was replaced by
a point at the same coordinates reading 17665 in both fields. The other 17645 (44.05776,
-79.47997) and 17655 remain. Label correction; brief counts it as 1 retired + 1 added.

**Wards**: the brief's ward 2 +24/−23 is the Gorham + Wildwood re-issue. No boundary
transitions. Ignore as a story.

**York flag 2026-11-04** (reviewed, business, 2026-12-04, slug `york`): the regional layer
shows the same-day Newmarket moves (McGregor Farm Trail 9, Wildwood Dr 4) beside the unit
additions. Context only; not Newmarket's store.

## 1. Second units (ARU)

- FACT: Town calls them "Additional Residential Unit or ARU", "a separate living unit
  within your house", incl. "basement apartments, in-law suites"; By-law 2013-13 (as
  amended) requires registration since 2013; registration needs Fire/ESA documents "or a
  final building permit inspection report"; one-time fee $268.93; each ARU needs one
  parking space in addition to two for the main dwelling. Detached units are a separate
  category (DARU). https://www.newmarket.ca/node/1233 (fetched 2026-12-07)
- FACT: Town publishes "List of Registered Additional Residential Units", an HTML table
  (registration number, street number, street name), "Displaying 1 - 50 of 1164", no
  last-updated date.
  https://www.newmarket.ca/business-development/building-renovating/additional-residential-unit/list-registered-additional
  Only page 1 (Adam Pl .. Bayview Pkwy) read; whether the eight new addresses are
  registered was NOT checked. Not used as a per-address claim.
- INFERENCE (not printed): file's RES_ADU 1,132 vs list's 1,164 are different registers;
  not compared in the article.
- FAILED: https://www.newmarket.ca/aru → 404.
- EMPTY: no per-address news or permit record for any of the eight.

## 2. 835 Gorham St

- EMPTY: no application, listing or news names 835 Gorham. York Region address directory
  has entries for 1-835 and 2-835 Gorham St (search extract only):
  https://ww4.yorkmaps.ca/locateit/AddressDirectory/Newmarket/Gorham-Street/835.html
- Nearby but different site: 849 Gorham St, 20 townhouses + 2 semis, NewmarketToday
  "Newmarket approves 20-townhouse development on Gorham Street" (403 on fetch; search
  extract only) https://www.newmarkettoday.ca/local-news/newmarket-approves-20-townhouse-development-on-gorham-street-8210898
  — different address, unit count doesn't match 15. NOT used.
- Article says: nothing public on 835.

## 3. 17665 Yonge St

- Redwood (formerly Slessor Square), 17645 Yonge St: UrbanToronto lists Phase 1 (22 storeys,
  178 units) and Phases 2+3 (20 and 18 storeys) at 17645 Yonge, different postal codes;
  neither mentions 17665. https://urbantoronto.ca/database/projects/redwood-yonge.49559
  Storey counts conflict with news extracts (21/19/17). The file marks the point
  RES_CONDO_MAIN; news describes rentals. Unconfirmed tie → NOT used.
- FAILED: https://www.newmarket.ca/redwood → 404; sire.newmarket.ca Redwood page → DNS
  failure; NewmarketToday construction articles → 403.
- Article treats 17665 as a label correction the file itself shows, nothing more.
