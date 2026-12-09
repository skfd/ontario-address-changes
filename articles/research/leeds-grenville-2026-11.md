# Research notes — United Counties of Leeds and Grenville, 2026-11

Raw findings behind `articles/researched/leeds-grenville-2026-11.md`. Notes, not prose.
Window: net 2026-10-06 → 2026-11-03; one snapshot inside the month (11-03, store id 50;
previous kept snapshot 10-06, id 23); 30 pull days (11-01 .. 11-30), 0 failed. No open
flags for leeds-grenville. Research done 2026-12-06.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found.

Brief: net = gross (11 added / 3 removed / 37 significant / 9 location / 2 renumbered).
Rows 54,251 → 54,259 (+8). All on 11-03. Next change landed 12-01 (December's piece).

Identity: keyed on the source `Id` (stable), so renames/renumbers are modifications.

---

## 0. Store-side findings

### The "new streets" are not new addresses — 22 records changed street name
The brief's three "new streets" carry no added addresses; they are existing ids whose
STREET field changed on 11-03. Full list (old → new, count, numbers):
- SMUGGLERS COVE LANE → SMUGGLER'S COVE LANE, 8 (12, 14, 36, 38, 40, 74, 80, 82),
  Leeds and the Thousand Islands (geotownship Front Leeds & Lansdowne). Apostrophe added.
  Nearest other street: 649 1000 Islands Parkway 107 m, 19 Reynolds Rd 151 m.
- DUNHAM ROAD → DUNHAM BAY LANE, 4 (1103, 1105, 1107, 1109), Augusta. Nearest: 1129
  County Road 2 at 23 m, 1101 Keeler Terrace 116 m. After the change no Dunham Road is
  left in Augusta; the only Dunham Road on file is 78 and 79 in Elizabethtown-Kitley.
- Briton-Hougton Bay Road → Briton-Houghton Bay Road, 1 (4767A), Rideau Lakes. Spelling.
- GARDY ROAD → GRADY ROAD, 1 (619), Rideau Lakes. Joins 13 others already on Grady Road.
- HAY ROAD → FLAGGS CREEK CRESCENT, 1 (10), Leeds and the Thousand Islands. Joins 7
  others. No Hay Road left on file.
- COUNTY ROAD 20 → MEADOWVIEW DRIVE, 2 (6, 14), North Grenville. Joins 11 others on
  Meadowview Drive in North Grenville.
- COUNTY ROAD 3 → OUTLET ROAD, 2 (2920, 2940), Leeds and the Thousand Islands. Outlet
  Road already had 43 others. 2899 Outlet Road (already on Outlet Rd) moved 151 m the same
  day — the month's biggest move.
- COUNTY ROAD 18 → MAIN STREET, 1 (31), North Grenville.
- TOWNLINE ROAD → COUNTY ROAD 20, 1 (3075), North Grenville.
- KELLY'S ROAD → Kelly Road, 1 (380), Rideau Lakes. 31 others still on KELLY'S ROAD in
  Rideau Lakes, 6 now on Kelly Road there (plus 22 in Elizabethtown-Kitley). Ambiguous —
  not written up beyond a mention.
Nearest same-street neighbour after the move: 619 Grady → 560 Grady 289 m; 10 Flaggs
Creek → 14 Flaggs Creek 61 m; 6 Meadowview → 8 Meadowview 38 m; 2940 Outlet → 2935
Outlet 67 m; 31 Main St (NG) → 30 Main St 29 m. None of the old names (Smugglers Cove
Lane, Hay Road, Gardy Road, Briton-Hougton) remains on file.
Total 22 = brief's 17 + 4 + 1 street-changing modification sets. Pattern (INFERENCE,
stated as the record's shape only): most moves put a lone record onto the street its
neighbours already use, or fix a spelling.

### Reuben Crescent, Kemptville
- Record 1200019765 "29-199 Reuben Crescent" (on file since June) became plain **29**;
  **31** and **199** arrived as new ids 1200045265/66, all three on roll 071971901042400.
  31 is ~80 m east of 29; 199 ~260 m south-east. Same pattern as October's County Road 43
  range. Brief lists 31 and 199 as the street's "+2".
- No 120 Reuben Crescent on file.

### Cavalry Crescent, North Grenville (Oxford on Rideau geotownship)
- **3** and **21 Cavalry Crescent** retired (on file since June, ids 1200015176/77, rolls
  …4044298 / …4044308). Sixteen other Cavalry Crescent numbers stay. 3 Cavalry is 25 m
  from 22 Heritage Boulevard.

### 89 Benson Park Road — not new, not retired
- From the 08-04 snapshot (id 18) the record ran under a tracker-synthesized key (source
  Id missing, snapshots 18–23). On 11-03 the original source Id 1200030664 (on file
  June–07-07, ids 1–17) came
  back with the same point and roll. The brief counts it as one added + one removed.
  So: 10 genuinely new numbers, 2 genuine retirements.

### 981 Highway 15, Rideau Lakes — the "renumbering"
- Plain 981 became two records in September (ids 1200003139, 1200045191). Since then the
  full-address/number fields read 981-B on the record labelled 981-A, and vice versa.
  On 11-03 the number fields swapped to match the labels. Points unchanged (11 m apart).
  The month's two renumberings are this pair.

### New numbers (10, ids 1200045261–70, one consecutive run)
134 Creek Crossing Lane, 101 Mill Creek Drive, 120 Beaver Meadows Road (Rideau Lakes);
1667 County Road 20, 31 & 199 Reuben Crescent, 234 Honour Way, 2527A River Road (North
Grenville); 635 Snowdons Corners Road, 541 Wolford Centre Road (Merrickville-Wolford).
Not individually searched beyond Reuben.

---

## 1. Outside record

### Dunham Bay Lane — FACT, strong
- Augusta's By-law 2261, "Being a by-law to establish a municipal addressing system for
  the Township of Augusta", read three times and passed **1 November 1994**. Appendix "A",
  "Road Names - 911", lists **"Dunham Bay Lane 1100-1109"**. No "Dunham Road" in the list.
  Read off the page images (the PDF is a scan; no text layer).
  https://augusta.ca/wp-content/uploads/2261-1994_Establish-Municipal-Addressing-System-HAS-LIST-OF-ROADS-1-2.pdf
- The four numbers 1103–1109 sit inside that 1100–1109 range. Keeler Terrace (1100–1113)
  in the same appendix is the next street in the store.
- EMPTY: no 2026 Augusta agenda or by-law naming or renaming a Dunham road found
  (`augusta.ca` by-law search). The by-law index page 404s. So the file now matches a
  32-year-old by-law; nothing public says why it read "Dunham Road" until now.

### Smuggler's Cove — FACT, weak, context only
- An Airbnb listing places a waterfront cabin "in the historic Smugglers Cove on the
  St. Lawrence River in the heart of the 1000 Islands", Leeds and the Thousand Islands.
  https://www.airbnb.ca/rooms/13136104 — not used in the article (rental listing, no
  bearing on the apostrophe).
- EMPTY: no township source on the lane's official spelling.

### Reuben Crescent — FACT about the co-op, no link to the file change
- Newswire, 18 Sep 2026: groundbreaking for Reuben Crescent Housing Co-operative, 109
  homes, at **120 Reuben Crescent**, Kemptville; developed by New Commons Development;
  "Construction began in April 2026 and is to be completed by September 2028."
  https://www.cantechletter.com/newswires/109-new-co-operative-homes-under-construction-in-kemptville-on/
- Media advisory, 17 Sep 2026, same address.
  https://www.cantechletter.com/newswires/media-advisory-groundbreaking-for-109-new-co-operative-homes-in-kemptville/
- Mayor's column, 30 Mar 2023, mentions "the proposed 168 units on Reuben Crescent" —
  not confirmed to be the same project. https://ngtimes.ca/?p=41531 (not used)
- 120 Reuben is not on the file; nothing ties the 29/31/199 split to the co-op.
- North Grenville lane-closure notice URL (July 2026) 404s — not used.

### Cavalry Crescent — EMPTY on the retirements
- Only sale listings (12, 14 Cavalry Cres; "Settler's Grant neighbourhood"). Nothing on
  3 or 21.

### Flaggs Creek Crescent / Hay Road, Meadowview Drive — EMPTY
- Searches returned only listings and unrelated Hay Island / Hay Bay Lane results.
