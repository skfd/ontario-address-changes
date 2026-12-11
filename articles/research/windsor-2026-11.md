# Research notes — City of Windsor, 2026-11

Raw findings behind `articles/researched/windsor-2026-11.md`. Notes, not prose.
Window: snapshots 2026-10-12 (id 28) → 2026-11-26 (id 72), the only snapshot kept inside the
month; 30 pull days, 0 failed. Research done 2026-12-11.

Conventions: **FACT** = the linked page says it (page fetched and read). **INFERENCE** = a
reading, not the source's. **EMPTY** = searched, nothing found. **UNREACHABLE** = the page
that might answer could not be read. **UNVERIFIED** = seen only in a search summary; do not
print.

No open flag for windsor (`python run.py flags`: 6 open — haliburton, brampton, durham,
peel-region — none windsor). Six flags on 2026-11-26 are reviewed `technical` (2026-12-05) and
HELD: one-time upstream republish, street names recased (OUELLETTE → Ouellette), Legal1
separators dropped, "Not Applicable" and Zoning nulls; pulls 11-27 → 12-03 byte-identical.
Not news, not counted.

---

## 0. Store-side findings

Brief: rows 118,843 → 119,220 (+377); net added 763, removed 386, significant 2,603,
split events 149; gross = net (one snapshot). Numbers printed come from the brief only.

- Raw key diff 28 → 72 is 909 added / 532 removed; the brief pairs ~146 of them as
  comebacks (same number/street/unit, re-keyed by a moved centroid). Not printed.
- On every key present in both snapshots whose street changed (117,616), the change is
  **case-only**. So the brief's "streets appearing for the first time" list (Riverside,
  Wyandotte, Ouellette …) is the recase, not new streets. Recomputed: the only street names
  in 72 absent from 28 (case-folded) are **Holland (19), Drake (6), Villeneuve (3)**.
- Per-street gain/loss lists in the brief mix new casing (gains) with old casing (losses);
  they are not nets. Northway shows 11 and 11. Not printed as nets.
- The 2,603 "significant" modifications are dominated by the restyle (1,167 Full Address /
  Street / suffix rows etc.). **Not printed.**
- Sampled new unit rows carry Legal1 "Not Applicable" and often a blank Ward — that is the
  republish's shape, not evidence about buildings. Live layer checked on 2026-12-11 for the
  parcels below; the store matches the source.

| Parcel (PROP_RSN) | Snapshot 28 (Oct 12) | Snapshot 72 (Nov 26) | Live layer 12-11 |
|---|---|---|---|
| 121353 Pelissier | 1 row, "0 Pelissier" (no number) | 56: 625, 635, 645, 655, 665, 675, 685, 695 Pelissier St, each plain + units a–f | 57 rows, same numbers; Legal1 "PLAN 381 LOTS 34 & 35" |
| 52028 1400 Ouellette | 163: 1400 Ouellette + 160 units (101 … 1511), 1410 Ouellette, 13 Ellis St E | 2: 1400 Ouellette Ave, 13 Ellis St E | 2 rows, unit "None" |
| 189913 North Talbot | 1: 1095 North Talbot Rd | 35: 19 Holland Crt (1067–1174), 6 Drake Ave (4405–4434), 3 Villeneuve Ave (4409–4433), 7 North Talbot Rd (1075, 1083, 1091, 1159, 1167, 1175, 1183); 1095 gone | 36 rows |
| 61952 2121 Riverside Dr W | 1 | 47 (plain + 46 units) | — |
| 111420 1460 Lauzon Rd | 1 | 78 (plain + 77 units) | 78 rows |
| 21060 4470 North Service Rd E | 1 | 42 (plain + 41 units) | — |
| 164310 3841 Howard Ave | 1 | 21: 3841 Howard + **new** number 455 Cabana Rd E + its 19 units (455 not on file before) | — |
| 186273 2601 Lauzon Pky | 54: 2601 Lauzon + 7020 Enterprise Way (plain + 42 units) | 11: 2601 Lauzon Pky only | 11 rows |
| 191554 5050 Tecumseh Rd E | 3: 5050, 5054, 5060 (October's piece) | 1: 5050 | 3 rows, all labelled 5050 |

- 1400 Ouellette: no unit rows left on the source at all; the building's own number remains.
  Not a column being blanked in the store — the live layer has 2 rows on the parcel.
- 5054/5060 Tecumseh: the live layer still has three rows on the parcel but all now read
  5050 Tecumseh Rd E; the store keeps one row per key, so the two October numbers left.
  **FACT (store + live layer).** Answers October's "what to watch".
- `--near` (parcel centroids, never print as a location): Pelissier parcel 35 m from 664
  Victoria Ave, 50 m from 659 Ouellette Ave, 73 m from 133 Wyandotte St W; 1400 Ouellette 50 m
  from 1433 Dufferin Pl; Holland parcel 50 m from 1112 Stoneybrook Cres.

## 1. 625–695 Pelissier St — Pelissier Park — LEAD

- **FACT** — [City of Windsor newsroom, groundbreaking](https://citywindsor.ca/newsroom/housing-solutions-made-for-windsor-project-celebrates-major-milestone):
  "Pelissier Park"; three-storey townhomes, 48 units: 32 two-bedroom townhomes with
  single-car garages, 8 accessible one-bedroom, 8 affordable one-bedroom; about $16.8M;
  developer Pelissier Park Ltd. (BK Cornerstone Design Build, Philip Fernandes Designs,
  Realty ONE Group Iconic). Undated page; describes the 10 Aug 2026 groundbreaking.
- **FACT** — [Let's Talk Windsor, Pelissier Street parking lot](https://letstalk.citywindsor.ca/pelissier-street-parking-lot):
  site was City-owned Municipal Parking Lot 15, about 0.74 acres, west side of Pelissier
  between Wyandotte St W and Elliott St W; call for proposals EOI 106-24 (5 Nov 2024 – 25 Feb
  2025). Page updated 25 Nov 2026.
- **FACT** — [DHSC minutes, 6 Jul 2026](https://www.citywindsor.ca/documents/city-hall/city-council-meetings/Standing%20Committees/2026/DHSC/07-06/Minutes%20.pdf):
  Z-013/26, DHSC 832, CD3.6 → RD3.1x(30); max 12 units per building, a building may be
  divided by a lot line into two of at most 6 units each. Lands: Lots 34 to 45, Plan 381.
  (The file's Legal1 says "LOTS 34 & 35"; not printed either way.)
- **FACT** — [AM800, Aug 2026](https://www.am800cklw.com/news/groundbreaking-for-new-housing-development-in-downtown-windsor/):
  groundbreaking 10 Aug 2026; developer expected first building done and renters early in
  the new year.
- **FACT** — [CK News Today, 25 Mar 2026](https://cknewstoday.ca/windsor/news/2026/03/25/new-housing-development-planned-for-downtown-windsor):
  lot sold for $950,000; occupancy planned 2027. Single source for the price; cut for length.
- **INFERENCE** — eight numbers × six lettered units = 48, the City's unit count, and the
  bylaw's 6-unit halves fit the a–f shape. Printed as arithmetic, not as the City's statement.
- EMPTY: site plan approval date; CIP grant amount; Windsor Star/CBC coverage. City
  application page 404 (**UNREACHABLE**). Council 29 Jun 2026 "four three-storey multiple
  dwellings" — **UNVERIFIED**.
- Cannot say: the townhomes are finished or occupied; which unit is which.

## 2. 1400 Ouellette Ave — 160 unit records leave

- **FACT** — [Zumper, Mintz River](https://www.zumper.com/apartment-buildings/p214706/mintz-river-south-central-windsor-on)
  and [PadMapper](https://www.padmapper.com/buildings/p214706/mintz-river-apartments-at-1400-ouellette-ave-windsor-on-n8x-4t4):
  rental apartment building "Mintz River", 1400 Ouellette Ave, N8X 4T4, managed by Morguard,
  studios and one-bedrooms listed for rent. Undated listings, read 2026-12-11.
- **UNVERIFIED** — ForRent: 15 storeys, 161 units, built 1974 (403). Not printed. (The file's
  units run to 15xx, consistent; not printed as a storey count.)
- Hazelview Properties has a `/properties/1400-ouellette-avenue` page with no details — low
  confidence, not printed.
- EMPTY: any 2025–2026 sale, conversion, fire, vacancy, demolition or planning item for 1400
  Ouellette (citywindsor.ca, CBC, CTV). Windsor Star **UNREACHABLE** — so the article names the
  sources searched rather than saying "local news" is silent. 1500 Ouellette condo
  conversion CDM-004/22 is a different property — do not use.
- Article: the building is listed for rent; the file does not say why its unit records left.
  No demolition implied.

## 3. Holland Crt, Drake Ave, Villeneuve Ave — new streets off North Talbot Rd

- **FACT** — [DHSC minutes, 6 Jun 2022](https://www.citywindsor.ca/documents/city-hall/committees-of-council/standing-committees/development-and-heritage-standing-committee/June%206%2C%202022%20complete.pdf):
  DHSC 402 approved Bellocorp Inc.'s draft plan of subdivision SDN-001/21, Ward 1, south side
  of North Talbot Rd between Southwood Lakes Blvd and Highway 401; 33 single-detached lots,
  stormwater and park blocks, three streets labelled "Streets A, B & C"; trail link to
  Stoneybrook Park.
- **INFERENCE (medium-high)** — this is the parcel: Ward 1 in the file, 50 m from Stoneybrook
  Cres, three new streets on a parcel that carried 1095 North Talbot. Application page title
  "0, 1095, 1185 North Talbot Road" is **UNVERIFIED** (404). Article attributes with care:
  "the plan the City approved there in 2022".
- Marketing name "Southwood Lakes Luxury Estates" ([rew.ca](https://www.rew.ca/developments/12195/southwood-lakes-luxury-estates-lasalle-on),
  header wrongly says LaSalle) — not printed.
- EMPTY: any by-law or document naming Holland, Drake or Villeneuve, or whom they commemorate;
  registered plan number; press coverage.

## 4. 2121 Riverside Dr W — 46 unit numbers

- **FACT** — [AM800, 9 Sep 2025](https://www.am800cklw.com/news/city-approves-rezoning-application-for-proposed-riverside-drive-development.html):
  council approved a rezoning on 8 Sep 2025 against the planning department's advice; Agbaba
  Holdings; 46 studio units under 400 sq ft, 3.5 storeys, 12 parking spaces, between Rankin
  and Askin; the existing house to be demolished.
- Whether the AM800 page prints 2121 was not checked (agent did not report an address). Store tie: `--near` puts 2121 Riverside Dr W 43 m from 126 Rankin Ave and 167 m from 146 Askin Ave — printed as the file's own placement; address tie via city file Z-014/25
  is **UNVERIFIED** (404). The count 46 = 46 matches. Article: "a 46-studio building council
  rezoned for in September 2025 between Rankin and Askin" — the address tie flagged as the
  match of count and street, medium confidence. CBC "student housing, by 2027" UNVERIFIED.

## 5. Other items, not in the article (or one line)

- 1460 Lauzon Rd, 77 units: CTV 6 Feb 2024 ([fetched](https://www.ctvnews.ca/windsor/article/east-end-condo-development-gets-rezoning-nod-from-windsor-committee))
  reports a committee rezoning nod for "Gateway Gardens" condos in east Windsor; the body
  gives no address. 291 units / Alta Nota / former GM Trim plant all **UNVERIFIED**. 77 ≠ 291.
  Not printed beyond the file's count.
- 4470 North Service Rd E, 41 units: industrial flex condos by Supreme Developments, "only 41"
  units — all **UNVERIFIED** (realtor/remax snippets). Not printed beyond the count.
- 455 Cabana Rd E (on 3841 Howard Ave's parcel), 19 units: EMPTY. CTV May 2026 "29-unit
  apartment on Cabana Road" has no address; not tied.
- 7020 Enterprise Way, 43 records left; parcel 2601 Lauzon Pky. [DHSC 5 Apr 2023](https://www.citywindsor.ca/Documents/city-hall/City-Council-Meetings/Standing%20Committees/2023/April%205%2C%202023%20DHSC%20minutes%20complete.pdf)
  rezoned part of 2601 Lauzon Pky (east side of Enterprise Way, north of Hawthorne Dr) for a
  multiple dwelling (JBM Capital, Z-011/23). Not shown to be 7020. EMPTY for "7020 Enterprise
  Way" anywhere. Article: one line, record silent.
- Drouillard Rd (1141–1145, 1364–1372), Devonshire Crt, Malden Rd, Vanier St: numbers each
  with units 1–3 — not researched; not printed by name.

## 6. Wording decisions (review pass)

- 35 records on the North Talbot parcel vs 33 plan lots: the tie to Bellocorp's SDN-001/21 is
  not established, so the article sets the two side by side and says no source ties them;
  no "rest of the 33 lots".
- "Unit numbers", not "apartments": 4470 North Service is zoned MD1.1 (industrial); use is
  not on record for most of the unit additions.
- "Apartment building", not "tower", for 1400 Ouellette (storeys UNVERIFIED).
- Everything this month arrived in the one 11-26 republish; the date is publication, not
  assignment (Pelissier ground broken Aug 2026, Riverside rezoned Sep 2025).
