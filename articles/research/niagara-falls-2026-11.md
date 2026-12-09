# Research notes — Niagara Region (slug niagara-falls), 2026-11

Raw findings behind `articles/researched/niagara-falls-2026-11.md`. Notes, not prose.
Window: net 2026-10-01 → 2026-11-05; one snapshot kept inside the month (11-05, store
snapshot 56). Store snapshots 24–55 (reads 10-03 .. 11-04) all skipped as unchanged, so
everything below landed between the 4 and 5 November reads. The 25 November reads after
the 5th (snapshots 57–81) were all unchanged. Brief: 30 pull days 11-01..11-30, 0 failed.
Research done 2026-12-07.

Conventions: **FACT** = the linked page says it (fetched or read directly). **INFERENCE** =
a reading, not the source's. **EMPTY** = searched, nothing found.

Source caveat: the layer is the Region's, region-wide, despite the slug. Identity is
GSmartID; placement by the `Municipality` property and a hand-rolled nearest-street query.
`location_min_move_m = 25`.

Flag queue: `python run.py flags` on 2026-12-07 shows 7 open flags (haliburton, brampton,
durham, peel-region, york); none for niagara-falls. Brief has no HELD section.

---

## 0. Store-side findings

Net: rows 208,286 → 208,634 (+348); added 427, retired 79, location 24, significant 6,
split_events 28. Gross identical (one snapshot). October was +207.

Additions by Municipality: Fort Erie 250, Niagara Falls 153, Thorold 11, Port Colborne 3,
Grimsby 3, Wainfleet 3, St. Catharines 2, Lincoln 1, Welland 1 (= 427). All *Active*.

**The Fort Erie re-plan (lead).** 78 Fort Erie records retired, 211 added on the same
ground, all on 11-05:
- Retired (all on file since the first read, ids 11519482–11519557 for the four streets):
  Long Street 42 (1111–1167), Eisley Street 16 (1116–1172), Terry Drive 10 (1270–1279),
  John Bright Avenue 8 (1241–1248); plus 1220 and 1230 Pettit Road (ids 11284380, 11284593).
  After 11-05 none of Long, Eisley, Terry or John Bright has any active Fort Erie row.
  Pettit Road goes 62 → 60 active.
- Added (ids 11543021–11543232, one unused): Morgan Crescent 93 (1112–1294), Barrett 92
  (1002–1177; 71 typed *Street*, 21 typed *St* — the file spells the type two ways on one
  street), Bright Avenue 18 (1230–1299), Bertran Avenue 8 (1304–1332). No units.
  93+92+18+8 = **211**.
- New to the file: Bright and Bertran (brief). Morgan exists elsewhere (Morgan St, St.
  Catharines; Morgan Ave, West Lincoln) and Barrett too (Barrett Cres, Niagara Falls),
  so those two are new to Fort Erie only.
- Same ground: bounding boxes coincide (old lat 42.9058–42.9103, lon −78.9647..−78.9621;
  new 42.9058–42.9103, −78.9649..−78.9620). Nearest new point to every retired one is
  within 26 m; 27 of the 76 four-street points have a new point within 3 m. Long → mostly
  Barrett (and north end Morgan), Eisley and John Bright → Morgan, Terry → Bright (and
  Barrett), 1230 Pettit → 1328 Bertran 2.4 m. No old number survives: every nearest pair
  has a different number.
- Nearest older streets (active 11-05): Pettit Rd ~121 m, Nathaniel Dr ~247 m, Benner Ave,
  Garrison Rd ~307 m, Bertie St ~340 m. Pettit runs N-S at lon ~-78.965; the block lies east of it, behind the even-numbered Pettit houses.

**Other additions.**
- 230 Walden Blvd, Fort Erie: plain 230 + Units 1–36, all first seen 11-05 (brief says
  "parent remains" — the parent is new too). Nearest: Garrison Rd ~41 m, Concession Rd.
- 4358 Willick Rd (plain + Units 1–41) and 4212 Willick Rd (plain + Units 1–37), Niagara
  Falls, all first seen 11-05. Nearest: White Oak Ave, Tallgrass Ave, Sodom Rd,
  Shuttleworth Dr. 4336 Willick Rd (id 11353107, on file since the first read) retired
  the same day, ~214 m from 4358; not the same point.
- 2242 Stanley Ave, Niagara Falls: plain + Units 1–22, all first seen 11-05. Nearest:
  Morning Glory Ct ~34 m, Portage Rd, Thompson Rd.
- 22 existing Niagara Falls addresses (bases on file since the first read) gain Units 1–2:
  14 on Emerson Common (6567–6594), 4 on Alexa Common, 2 on Sunshine Common, 6349 Jewel
  Common, 7114 Mount Forest Lane. Plus 4744 Paddock Trail Dr Units 1–3 (base arrived 10-01)
  and 3533 Main Street Chippawa Units 1–2. Total 28 split events (brief NET).
- Uppers Lane, Thorold: 10 new numbers (1176–1200) on a street already on file.

**Modifications.** Six Fort Erie addresses, 266–296 Cambridge (266, 278, 280, 282, 286,
296): StreetType Place → Road, StreetDir none → West, same points. 121 Cambridge rows in
Fort Erie active after.

**Location moves.** All 24 are units of 6638 McLeod Rd, Niagara Falls (101–108, 201–208,
301–308) moving 36–38 m; same ids, nothing else changed. 61 unit rows at that number.

---

## 1. Fort Erie: Spears Garden subdivision, Plan 59M-469

- FACT — Town of Fort Erie By-law 45-2026 (read from the PDF): "Being a By-law to Stop-Up
  and Close and convey to the Developer the streets known as Bright Avenue, Long Street,
  Eisley Street and Terry Drive, Plan 59M-469 Spears Garden Subdivision (Formerly
  Lulongping Gardens Subdivision)". Recitals: by report PBBS-64-2025 on 8 Sep 2025 Council
  approved a Subdivision Agreement with Yiliming Real Estate International Limited; "a new
  Plan of Subdivision will be developed on the lands ... and the streets known as Bright
  Avenue, Long Street, Eisley Street and Terry Drive ... are no longer required." Finally
  passed 22 June 2026.
  https://www2.forterie.ca/bylaws/2026-045
  Confidence: high. Note the by-law names *Bright Avenue*, not *John Bright Avenue*, which
  is what the file carried; the file has no "Bright Avenue" before 11-05. Not reconciled —
  the article states each as its source says.
- FACT — Fort Erie Radio, Luke Edwards, 11 Sep 2025, "Development projects will speed up
  Pettit Road reconstruction timeline": "Spears Garden, a 211-unit development that fronts
  onto Pettit between Garrison Road and Bertie Street"; "127 lots for single detached
  houses, as well as 14 blocks of townhouses, totaling 84 units"; developers "Yiliming
  International Real Estate"; Coun. Redekop asked staff to "keep in mind the area's
  history as they work with the developers to develop street names." No names given.
  https://forterieradio.ca/?p=10181
- FACT — Fort Erie Radio, 25 Feb 2025, "New plan approved for Pettit Road Spears
  High-Pointe subdivision": "a total of 203 units, up from the 103 that the previous owner
  got approval for a few years ago"; "119 single detached homes, and 14 blocks for 84
  street townhouse units"; "The town approved two phases of the previous plan back in 2015
  and 2018." https://forterieradio.ca/?p=7051
  Confidence: medium on 203 vs 211 — the two pieces disagree on singles (119 vs 127).
- INFERENCE — the retired streets are the ones By-law 45-2026 closes (Long, Eisley,
  Terry by name; Bright/John Bright unresolved), and the store's nearest streets (Pettit,
  Garrison, Bertie) match the radio's location. Nothing found names Barrett, Morgan,
  Bright or Bertran as Spears Garden streets; tie is location only.
- INFERENCE — 211 new points vs "211-unit development": same number, not shown to be the
  same thing (no units in the file; 203 in the earlier report).
- Not fetched: By-law 21-2025 (OPA 86, PDF over 10 MB); By-law 31-2026 (subdivision
  agreement); PBBS-64-2025.
- Different project, not used: 1211–1237 Pettit Road, Marina Developments, 97 units
  (forterieradio.ca/?p=1106) — west side of Pettit north of Nathaniel.
- EMPTY — the street names Barrett / Morgan / Bertran / Bright with Fort Erie: no naming
  by-law or listing found.

## 2. Other items

- EMPTY — "230 Walden Boulevard" Fort Erie: only listings for 232, 238, 409–423 Walden.
- EMPTY — "4358 Willick Road" / "4212 Willick Road": listings for 4279–4391 Willick only.
- EMPTY — "2242 Stanley Avenue": 2220 Stanley (28-unit planning application) is a
  different address; not used.
- FACT — Cambridge Road West, Crystal Beach, Fort Erie exists in listings, e.g. 278
  Cambridge Road W. https://www.rew.ca/properties/278-cambridge-road-w-fort-erie-on
  EMPTY on any "Cambridge Place". INFERENCE: the six records were corrected to the
  street's real name; the file doesn't say.
- FACT — 6638 McLeod Road, Niagara Falls is a multi-unit complex (listings for units 115,
  311, 315 etc.). Not used beyond "a building of numbered units"; why the points moved:
  EMPTY.
- Not searched: Uppers Lane (Thorold), the 22 two-unit splits, singleton additions.
