# Research notes — City of Kawartha Lakes, 2026-11

Raw findings behind `articles/researched/kawartha-lakes-2026-11.md`. Notes, not prose.
Window: snapshots 2026-10-26 → 2026-11-28 (2 kept inside the month: 11-07, 11-28; 30 pull
days, 0 failed). Research done 2026-12-05.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found. **UNVERIFIED** = seen only in a search or
model summary — do not print.

`python run.py flags`: 7 open, none for kawartha-lakes. The 11-07 mass-modified [location]
flag (1,742 rows) was reviewed 2026-12-04 as **business** ("point re-placement, coordinates
only... same shape as the Orillia and Markham corrections"), so it is in the numbers and
nothing is HELD.

---

## 0. Store-side findings

Net 10-26 → 11-28: rows 44,261 → 44,239 (−22); added 7, removed 29, location 1,746,
renamed 93, other significant 5. Gross = net except significant (7 vs 5).
By snapshot: 11-07 added 1, removed 29, location 1,742, renamed 91; 11-28 added 6, location 4,
renamed 2.

### The 29 "retirements" are duplicates: every one still has its number on file

For each removed `AddressID`, another record with the same number + street + unit is still
active on 11-28 (script over the store, 29 of 29).

- 28 were extra copies. Each sat on the exact point (< 1 m) of a *different* address, while
  the other copy of the same number sits elsewhere and stays. Examples:
  - 588 Sturgeon Rd (ID 1130) on 614 Sturgeon Rd's point; the other 588 (ID 1132) is 268 m away
    and stays. 614 then moved 29 m.
  - 1624 Kirkfield Rd, Eldon Twp (ID 30274) on 1561 Kirkfield Rd's point; the other 1624 is
    filed under Kirkfield (ID 30243), 839 m away. 1561 moved 414 m the same snapshot.
  - 280 Digby/Laxton Boundary Rd (ID 41840) on 270's point; the other 280 is 275 m away. 270
    moved 348 m.
  - 88-6 Mary St W, Lindsay: copy on the point shared by 84-1 to 84-6 Mary St W; the other
    88-6 is 49 m away.
  - 148 Queen St, Lindsay: copy on 150's point; other 148 is 19 m away.
  - 704 Pigeon Lake Rd, Ops Twp: copy on 610's point; other 704 is filed in Emily Twp, 862 m.
  - 111 Hazel St, Verulam Twp: copy on 110's point; other is filed in Greenhurst-Thurstonia, 37 m.
- 1 is a re-key: 671 Esker Rd, ID 1189 → 101319, same point. That is the brief's 671 Esker in
  both "added" and "retired". 1189 shared its point with the 545 Esker copy (ID 1188, also
  removed; the other 545 is 1,467 m away).
- In 4 of 29 the neighbour whose point was shared also moved (614 Sturgeon, 1561 Kirkfield,
  270 Digby/Laxton, 2010 Kawartha Lakes Rd 8 by 11 m); in the rest it stayed put.
- File-wide count of full-address strings appearing more than once: 196 on 10-26, 171 on 11-28.
- IDs mostly run in pairs (1130/1132, 2932/2934, 6892/6894...) — INFERENCE: issued together
  long ago; the file does not say how the copies arose.

**Corrected counts:** 6 new addresses, 0 addresses gone (28 duplicate copies + 1 re-key).
Net −22 = 6 − 28.

### The six new addresses

11-28 only (IDs 101344–101349): 245 Pleasant Point Rd (Pleasant Point, Fenelon),
46 Cresswell Rd (Cresswell), 121D Robin Rd (Fenelon Twp), 27D Murray St (Fenelon Falls),
70 Winchester Dr (Somerville Twp), 280 Pinery Rd (Somerville Twp). 121D Robin and 27D Murray
carry `ARUApproved = Yes` and `MultiUnitLot = Yes` (see October notes: City guide says a
registered additional residential unit gets an address).

### Street-name changes: each one makes a record match its neighbours

Store counts by place, before (10-26) → after (11-28):

- **Bond Street → Bond Street East, Fenelon Falls, 35.** Bare Bond St in Fenelon Falls 35 → 0;
  Bond St West there 47, unchanged. Lindsay's own Bond Street (107 bare, 3 East) untouched.
  e.g. 7, 8, 12 Bond St E from 11-07.
- **Sugar Bush Trail → Sugarbush Trail, Fenelon Twp, 35** (33 on 11-07, 2 on 11-28). Two
  Sugarbush Trail records were already there; now 37. Washburn Island's 26 Sugar Bush Trail
  untouched. One Manvers Twp Sugar Bush Trail → Sugar Bush Road (joins 9 there, now 10).
- **Ball Isle Island → Ball Island, Bexley Twp, 9.** The brief's "new street" is this rename;
  not a new road.
- **Stone Gate Road → Stonegate Drive, Bexley Twp, 3** (102, 104, 106), joining 6. Verulam's
  7 Stone Gate Road untouched.
- **County Road → Kawartha Lakes Road, 4:** 1202 and 1202C County Rd 36 (Ops), 259 County Rd
  41 (Bexley), 1089 County Rd 121 (Verulam).
- **459 William Street → William Street North, Lindsay.** The one October left out (October
  article: "now the only one in Lindsay without a direction").
- 65 Queen St → Queen St South, Omemee (the last bare Queen St there; joins 8+).
- 1 George St North → George Street, Bethany (joins 3 and 5 George St).
- 66 West St → West St North, Fenelon Falls (joins 16).
- 14 Bayview Rd → Bayview Dr (Somerville; joins 12); 318 Snug Harbour → Snug Harbour Rd
  (joins 89); 734 Eldon Dr → Eldon Rd (Mariposa; joins 57).
- 166 Angeline St North → 166 Springdale Drive, Lindsay, same point (brief "other
  modifications"); Springdale Dr numbers around it run 165, 167.
- 101 Rockfern Rd → "101 Shadow Lake Road 53 Bexley Twp" (missing comma in full address).
  A 101 Shadow Lake Road 53 (ID 39808) already exists 214 m away (approx., from coords) — so this
  rename *created* a doubled 101. Not used in article (one odd record; brief detail).

### Moves

1,746 location changes (brief). From the store (≥ 0.5 m, 1,747): median about 10 m; >25 m 326;
>50 m 221; >100 m 156; >500 m 4. By place: Lindsay 1,049, Fenelon Falls 192, Bobcaygeon 134,
Pleasant View Park 97. No `location_min_move_m` for this city. Largest (brief): 2869 Pigeon
Lake Rd 765 m, 651 Cedar Glen Rd 597, 421 Bulmers Rd 568 (all Verulam), 1561 Kirkfield Rd 414.

---

## 1. Kawartha Lakes Road

- **FACT** Wikipedia, List of numbered roads in Kawartha Lakes: "All county roads, including the
  former provincial highways, were renamed when Victoria County was abolished in 2001 and
  replaced with the City of Kawartha Lakes." and "all Victoria County Roads received
  *Kawartha Lakes Road* designations, with unchanged numbers."
  https://en.wikipedia.org/wiki/List_of_numbered_roads_in_Kawartha_Lakes
- **FACT** same page: Road 36 = Verulam Road / East Street, Hwy 7 to Road 49, through Lindsay,
  Dunsford, Bobcaygeon; Road 41 = Bexley–Laxton Township Line.
- **UNVERIFIED** Road 121 route detail (model summary of truncated text). Not printed.

## 2. Street naming policy

- **FACT** City page: names "shall not be duplicates of any other name currently in use in the
  City of Kawartha Lakes"; "shall not duplicate existing names to the extent that only the
  suffix is changed (ie. Street versus Road)"; "street renaming should not normally occur
  except to: eliminate duplication of names...; to facilitate emergency response". Renaming
  application needs three residents/owners; fee $297 "as of 2024". No policy number, no date.
  https://www.kawarthalakes.ca/property-environment/roads-and-parking/street-and-facility-naming/
- **EMPTY** Nothing on directional suffixes (North/South/East/West) or on correcting the
  address file. No notice or council item found for any of November's name changes.

## 3. Named streets

- Bond Street East, Fenelon Falls: **FACT that the name is in public use before November** —
  real-estate listings for 28, 32, 77, 98, 106 Bond St E, Fenelon Falls, e.g.
  https://www.remax.ca/on/kawartha-lakes-fenelon-falls-real-estate/32-bond-street-e-wp_idm73000004-28018173-lst
  (listing date not checked; listings only show the usage, not when it began). INFERENCE: the
  file caught up with a name already used on the street.
- Sugarbush Trail, Fenelon Falls: listing for 22 Sugarbush Trail ("private road", 2025 tax
  figure) https://www.squareyards.ca/sale/on/kawartha-lakes/fenelon-falls/22-sugarbush-trail
  — shows the one-word spelling in use. Weak; not printed beyond "already in use" if at all.
- **EMPTY** Ball Island: only travel-aggregator pages (Expedia/Hotels.com) naming a Ball Island
  in Kawartha Lakes; nothing on location or the "Ball Isle Island" string. Not printed.
- **EMPTY** Stonegate Drive, Springdale/Angeline, Snug Harbour Road, Bayview Drive: not found
  beyond directories. Not searched individually: Eldon Road, West Street North.

## 4. Duplicates and moves

- **EMPTY** No City notice about an address-point cleanup or re-placement in November 2026.
  The flag note's "point re-placement" is our verdict, not a City statement.
