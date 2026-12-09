# Research notes — Toronto, 2026-11

Raw findings behind `articles/researched/toronto-2026-11.md`. Notes, not prose.
Window researched: snapshots 2026-10-30 → 2026-11-30 (20 snapshots in the month). Research
done 2026-12-09: store-side checks by hand, plus three parallel web passes (range sweep and
place labels; Pape/Cosburn and Yonge/Steeles; Fort Dearborn/New Garden and new clusters).

Conventions as in earlier months: **FACT** = the linked page or record says it.
**INFERENCE** = a reading, not the source's. **SNIPPET** = seen only in a search-engine
summary — check by hand before printing. Every claim carries a URL. Empty searches are
recorded as results.

---

## 0. Store-side findings (this repo, not the web)

- **Flags:** `python run.py flags` (2026-12-09) lists 9 open flags, none for toronto; the
  brief's `held_events` is empty.
- **Brief (2026-12-09):** net added 56, removed 480, status 101 (RESERVED→REGULAR), location 5,
  place_name 7, renumbered 10, significant 27, split events 1; rows 525,381 → 524,957 (−424).
  Gross equal to net except renumbered 11 / significant 26. Observed 30 pull days, 0 failed.
- **Net diff (snapshot ids 165 → 196), recomputed in code.** The 480 removed, by exact tests:
  - **305 range points** (number like `1174-1176`). In every one of the 305 the individual
    numbers inside the range are active within 60 m on the same street at month end.
    Class: mostly Land; all `GENERAL_USE` Unknown.
  - **21 single points** whose number a range was restated to (e.g. the old point at
    1851 Eglinton Ave W retired as `1851-1855 Eglinton Ave W` became `1851`). 23 ranges
    were restated to their lowest number in all (9 in the brief's "renumbered" list — the
    tenth renumbering there is 46V → 46 1/2 Coleridge Ave — and 14 among the 15
    "Address Number; Full Address; Location" edits, the 15th being 461V → 461 1/2
    Birchmount Rd), e.g. 2520-2522 Eglinton Ave W → 2520,
    6-100 Parma Crt → 6, 15-45 Wakunda Pl → 15, 1646-1648 Bathurst St → 1646 (with
    1648 Bathurst St added), 14-16 Anglesey Blvd → 14 (with 16 Anglesey Blvd added).
  - **46 single points** whose exact address stays on file under another point (duplicate
    point removed; e.g. 590 and 592 Annette St, 18 and 20 Austin Ter on 3 Nov).
  - **42 reserved land numbers** on Fort Dearborn Dr (66–93, 22) and New Garden St (1–50, 20),
    all on 18 Nov, identity keys one unbroken run 30121802–30121849. New Garden St has
    **no address left** in the file; Fort Dearborn Dr keeps 48. All 42 had been RESERVED
    since the tracker's first copy.
  - **66 that left** with no same-address point remaining: 13 Pape Ave + 4 Cosburn Ave
    (24 Nov), 11 Yonge St (10 Nov), and 38 scattered singles, most of them a plain number
    retired as lettered ones (109 → 109A/B Boulton Ave, 154 → 154A/B Delta St, 31 → 31A/B
    East Dr, 35 → 35A/B Frances Ave) go RESERVED→REGULAR.
- **Stayed retired:** none of the 480 identity keys has opened a later span through the
  2026-12-09 snapshot (id 205).
- **Range points on file:** 1,668 at the first snapshot; 1,633 on 2026-10-30; **1,305 on
  2026-11-30**; **1,235 on 2026-12-09** (the sweep continues into December). Earlier range
  retirements by month: June 2026 23, July 1, August 1, September 1, November 305.
- **Range retirements by snapshot:** 4 Nov 24, 5 Nov 31, 6 Nov 16, 9 Nov 24, 10 Nov 17,
  11 Nov 19, 13 Nov 8, 16 Nov 21, 17 Nov 17, 18 Nov 25, 19 Nov 7, 20 Nov 17, 23 Nov 6,
  24 Nov 11, 25 Nov 9, 26 Nov 11, 27 Nov 26, 30 Nov 16. Every snapshot from 4 Nov on; the
  street spans per day overlap — **no order to the sweep is supported**, don't describe one.
- **Example ranges, both numbers already on file:** 192-194 Augusta Ave (Structure
  Entrance, last on file 3 Nov, gone 4 Nov) — 192 (Land) and 194 (Structure Entrance) both on file since the
  first snapshot. 1510-1512 Eglinton Ave W (Land, retired 10 Nov) — 1510 and 1512 (Structure)
  both since the first snapshot. Eglinton Ave W lost 34 points in all (10 and 11 Nov).
- **Status:** all 109 MAINT_STAGE changes are RESERVED→REGULAR (101 status-only + 8 with a
  move or label). 99 of them on 2 and 3 Nov, the same two snapshots that removed 63 points —
  mostly old plain numbers or duplicate points beside the lettered/neighbour numbers going
  regular (109A/B Boulton, 43A/B Cummings, 154A/B Delta, 5A/B Kimberley, 7A/B Orrell,
  9A/B Relmar, 1210A/B Roselawn; 859 The Queensway's regular point removed as its reserved
  twin and 863–873 The Queensway went regular; 853 and 855 The Queensway new on 24 Nov).
- **Pape Ave / Cosburn Ave (24 Nov):** Structure points 1002A, 1004, 1010, 1012, 1014,
  1016 1/2, 1020, 1024, 1032A, 1048, 1050, 1052 Pape, Land 1028 Pape, and Structure
  Entrances 103–109 Cosburn retired = **17**. The range 1051-1053 Pape (Land, retired the same
  day) is on the **east** side, ~36 m east of 1052 at the same latitude, with 1051, 1051A
  and 1053 still on file — counted with the range sweep, not the station site. No survivor
  shares a number with a retired Pape point; 1004, 1010, 1012, 1014, 1020, 1024, 1048, 1050,
  1052 have no point left at all. Land points on the same frontage stay
  (1002, 1004 1/2, 1006, 1020A, 1026, 1030, 1046 …); 1025, 1029, 1036, 1051, 1055 Pape
  each re-opened a span the same snapshot. **Not a block leaving the file** — structure
  points going, parcel points staying.
- **Yonge St at Steeles (10 Nov):** Structure Entrances 6369A, 6371, 6371A, 6373, 6373A,
  6375, 6375A, 6979, 6983, 6985, 6987 retired; Land 6369 Yonge St and range Land
  6979-6991 Yonge St (8 m away) stay. Nearest: 1 Steeles Ave E, 8 Nipigon Ave.
- **Fort Dearborn / New Garden location:** 1 New Garden St was 11 m from 3008 Kennedy Rd;
  66 Fort Dearborn Dr 30 m from 3012 Kennedy Rd; 50 New Garden St 24 m from
  3 Royal Albert Cres. Ward Scarborough-Agincourt.
- **Additions (56):** 29 REGULAR / 27 RESERVED, identity keys all in 60090058–60090780. Clusters: 734, 738, 740,
  748, 752 Sheppard Ave E, regular, 42 m from 9 Burbank Dr (24 Nov); 2444–2452 Eglinton Ave E,
  reserved, 142 m from 45 Treverton Dr; 5339 and 5357 Dundas St W + 125 Subway Cres, reserved
  (2 Nov), 21 m from 5359 Dundas St W. Labels on new points: TTC Supervisor Shack
  (771 Broadview Ave), UTSC Campus Farm (112 Chartway Blvd), UTSC Field House
  (100 Pan Am Dr), Hydro Sentinel Municipal Station (481 Sentinel Rd), Parking Garage
  (24 Yonge St).
- **Labels changed on existing points:** 40 Bay St Air Canada Centre → Scotiabank Arena;
  170 Princes' Blvd "Toronto Stadium, BMO Field" → BMO Field; 5 Old Mill Rd Old Mill
  Parkette → Old Mill Pumping Station; 780 Brown's Line St Ambrose Church → St. Ambrose
  Catholic Church, 782 Brown's Line gains the same; 835 Birchmount Rd Westminster
  Presbyterian Church → Walton Place (moved ~40 m), 841 Birchmount Rd gains Westminster
  Presbyterian Church; 2701 Queen St E gains R. C. Harris Water Treatment Plant (moved
  ~110 m, 25 Nov); 9 McArthur St McArthur Street Church of God; reserved→regular with
  labels: 209 Mavety St CommunitiCare Health, 587 Oakwood Ave The Open Bible Church,
  3550 Pharmacy Ave Bank of Montreal Institute of Learning; 1 Windsor St Mimico GO Station
  Parking Lot. 142 Lawrence Ave W became 51 Greer Rd at the same point.
- **Split:** 31 North Edgely Ave → 31A, 31B reserved (parent remains).
- **Biggest moves:** 40 Pan Am Dr 118 m, 489 Brimley Rd 86 m, 35 Brookwell Dr 74 m,
  100 Mornelle Crt 67 m, 3024 Bloor St W 50 m.
- **Label dates (span starts, via `diff.snap_date`):** 40 Bay St *Air Canada Centre* from the
  first snapshot (2025-04-01) to 20 Nov, *Scotiabank Arena* from 23 Nov. 170 Princes' Blvd
  *CNE BMO Field* to 11 May 2026, *Toronto Stadium, BMO Field* 12 May → 20 Nov, *BMO Field*
  from 23 Nov. 5 Old Mill Rd and 835/841 Birchmount Rd relabelled 18 Nov. 2701 Queen St E
  labelled 25 Nov. 142 Lawrence Ave W last 20 Nov; 51 Greer Rd from 23 Nov.
- **Removal dates:** Yonge/Steeles entrances last on file 9 Nov, gone 10 Nov. Fort
  Dearborn/New Garden last 17 Nov, gone 18 Nov. Pape/Cosburn last 23 Nov, gone 24 Nov.
  Note: the snapshots table's `downloaded` column for early ids is a backfill timestamp
  (2026-06-13), not the snapshot date; use `diff.snap_date`.
- **Other dates:** 31A/31B North Edgely Ave reserved 13 Nov; 137 Hay Ave new and 139 re-keyed
  25 Nov; 2444 Eglinton Ave E has had a point since the first snapshot and 2444–2452 new
  points arrived 26 Nov.

---

## 1. The range sweep

- **No public notice found.** CKAN `package_show` for the dataset
  (https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=address-points-municipal-toronto-one-address-repository)
  — FACT: notes say "The One Address Repository data set provides a point representation for
  over 500,000 addresses within the City of Toronto."; refresh "Daily"; nothing on ranges, a
  cleanup or any November 2026 change. Limitations field only covers attributes nullified
  29 July 2021. Searched for a City notice / open-data changelog / Municipal Numbering page:
  nothing about ranges.
- **open.toronto.ca dataset page** rendered "Retired" with empty sections in an automated
  fetch, contradicting CKAN (`is_retired: false`). Rendering artifact — don't cite.
- **Municipal Code Chapter 598, Numbering of Properties** (https://www.toronto.ca/legdocs/municode/1184_598.pdf)
  — FACT: §598-2A "The "One Address Repository" component of the City's corporate data base,
  as amended from time to time, is the official record of the municipal addresses of
  properties within the City." The chapter says nothing about ranges or hyphenated numbers.
  §598-4E(2) exempts from fees "Address changes initiated by the Deputy City Manager in order
  to improve the administration and delivery of City services" — INFERENCE only that such
  changes exist as a category; nothing ties November to it.
- **Verdict for the article:** the record is silent on why. Say so.

## 2. Pape Ave & Cosburn Ave — Ontario Line Cosburn Station

- Metrolinx notice, info as of 16 Jan 2025 — FACT:
  https://assets.metrolinx.com/image/upload/v1739569193/Images/Metrolinx/2024-12-11_Notice_Cosburn_Works_Nov2024_FINAL.pdf
  "The northwest corner of Pape Avenue and Cosburn Avenue is the future site of Cosburn
  Station, a new subway station for the Ontario Line." / "crews are demolishing 20
  Metrolinx-owned properties on Pape Avenue, north and south of Cosburn Avenue." / start "As
  early as March 17, 2025", "Four to five months". No addresses listed.
- Metrolinx notice, info as of 21 Jan 2026 — FACT:
  https://assets.metrolinx.com/image/upload/v1769537820/Images/Metrolinx/Ontario%20Line/2025-11-13_Notice_Cosburn_SOE_Ground_Improvement.pdf
  "The future Cosburn Station will be located at the west corner of Pape Avenue between
  Gamble Avenue and Gowan Avenue." Work completed to date: "Utility relocations and
  structural demolition on the northwest and southwest sides of Pape Avenue and Cosburn
  Avenue."
- Metrolinx construction update dated 7 Aug 2026 (slurry walls Aug 2026 – Jun 2027) — FACT:
  https://www.metrolinx.com/en/projects-and-programs/ontario-line/notices/cosburn-station-construction-update
- CKAN: DA 24 229459 STE 14 SA at 1030 Pape, submitted 2024-10-22, "Site Plan Approval for
  the Cosburn Station as part of the Ontario Line Subway" — FACT. BP 25 199735 at 1030 Pape
  "Construct new station for Ontario Line - Cosburn Station", shoring part permit issued
  2026-08-07 — FACT. BP 26 196488 BLD at 1052 Pape, applied 2026-07-06, current use "Vacant",
  "office trailers within the boundaries of the Cosburn Station Construction Site" — FACT.
- 103 Cosburn Ave = 1028 Pape (2014 permit: "Wine Rack" Convienence address is 103 Cosburn
  Ave) — FACT.
- No City demolition permits for 1002–1052 Pape or 103–109 Cosburn tied to the Metrolinx
  work — FACT (empty).
- blogTO May 2025 and UrbanToronto Aug 2026 — SNIPPET only, not used.
- **Lag:** demolition reported complete by the 21 Jan 2026 notice; the structure points left
  the file 24 Nov 2026 — about ten months. Land (parcel) points stay.

## 3. Yonge St at Steeles — Yonge North Subway Extension

- 6979–6991 Yonge is in Toronto (permits postal M2M, DAs ward Willowdale) — FACT.
- Metrolinx YNSE notice, info as of 28 Jan 2026 — FACT:
  https://assets.metrolinx.com/image/upload/Images/Metrolinx/YNSE/2026-02-16_-_Yonge_and_Steeles_Avenue_Commercial_Demolition.pdf
  "three buildings at the southeast corner of Yonge Street and Steeles Avenue (6369, 6991,
  and 6995 Yonge Street) will be demolished. This work is needed to make space for
  construction materials and equipment needed for tunnelling work and to build the future
  Steeles Station." / "as early as mid February 2026 – May 2026".
- CKAN demolition permit 25 189232 DEM at 6369 Yonge: issued 2025-09-19, completed
  **2026-07-23**, "Demolish existing building for future YNSE project" — FACT.
- 25 194994 DEM (filed under 1 Steeles Ave E), demolition of 6995 Yonge, completed
  2026-08-17 — FACT.
- No demolition permits under 6371–6375 or 6979–6991 — FACT (empty). DAs 22 199141 NNY 18 SA
  ("Under Review") / 22 199142 NNY 18 OZ ("Inactive"), 2022-09-02, 50-storey, 427 units at
  6979–6991 Yonge — FACT.
- UrbanToronto forum (user posts, not journalism): https://urbantoronto.ca/forum/posts/2349683
  "Demolition has begun." (25 Apr 2026). Not used as fact.
- **Lag:** 6369 demolition permit completed 23 Jul 2026; entrance points gone 10 Nov 2026 —
  110 days.

## 4. Fort Dearborn Dr / New Garden St / 3000–3020 Kennedy Rd

- 2016 subdivision 16 256254 ESC 39 SB, "Development comprised of 42 new residential lots on
  a new plan of subdivision." — FACT (CKAN, `filters={"STREET_NAME":"KENNEDY","STREET_NUM":"3000"}`).
- Rezoning 16 256248 ESC 39 OZ, Closed: "New owner. Application / approval no longer being
  pursued.Council decision on file no. 23 206748 ESC 22 OZ supersedes this application." — FACT.
- 2018 Final Report (https://www.toronto.ca/legdocs/mmis/2018/sc/bgrd/backgroundfile-118017.pdf)
  — FACT: "The draft plan of subdivision is comprised of 42 residential lots, a public road
  extension of Fort Dearborn Drive to Kennedy Road (Street A) and a new public street
  terminating at a cul-de-sac (Street B)." / "A total of 20 detached dwellings will have
  vehicular access from the new public street (Street B)".
- 2026 Decision Report, 14 Apr 2026 (https://www.toronto.ca/legdocs/mmis/2026/sc/bgrd/backgroundfile-286093.pdf)
  — FACT: 42-lot plan "draft approved on November 21, 2018"; Council approved rezoning
  26 Jun 2024 "to permit 171 residential units", By-law 2024-0711; the new plan "proposes to
  create a total of three blocks which includes two residential development blocks and one
  block to be a new public road ... extend Fort Dearborn Drive eastward ... to Kennedy Road";
  "The site is currently vacant and previously contained a garden centre and nursery."
  Staff "intends to approve" the draft plan. No source says the 2018 approval lapsed.
- Draft conditions 22 Apr 2026, owner "2820432 ONTARIO INC. (KINGSPOUND DEVELOPMENT INC.)":
  https://www.toronto.ca/legdocs/mmis/2026/sc/bgrd/backgroundfile-286251.pdf — FACT.
- 24 123437 ESC 22 SB still "Under Review"; BP 26 269097 BLD at 3000 Kennedy applied
  2026-11-12, "Construction of a new 3-storey stacked townhouse with 12 units - BLOCK 1" — FACT.
- UrbanToronto 14 Dec 2016: https://urbantoronto.ca/news/2016/12/detached-homes-proposed-scarborough-redevelopment-site.24174
  "CIM Kennedy Creek Inc. is proposing to build 41 single-detached housing units." — FACT.
- **Empty:** "New Garden" in DAs, City PDFs' text, web, six Scarborough Community Council
  street-naming reports 2017–2026 — nothing. No source names New Garden Street.
- **INFERENCE (not printable as fact):** 42 lots / 20 on Street B in the 2018 plan vs 42
  reserved numbers / 20 on New Garden St in the file. No source connects them; print only
  side by side, with the silence stated.

## 5. Additions

- **2444–2452 Eglinton Ave E — Kennedy Green.** City news release 28 Nov 2025 —
  https://www.toronto.ca/news/city-of-toronto-breaks-ground-on-canadas-largest-co-op-housing-development-in-a-generation/
  FACT (fragment): "Kennedy Green located at 2444 Eglinton Ave. E., formerly a commuter
  parking lot"; "partnership between the City, CreateTO and the Co-operative Housing
  Federation of Toronto." CKAN: rezoning 24 136301 ESC 21 OZ "919 residential units, of which
  306 units are affordable… 3 towers"; site plan 25 143453 ESC 21 SA, Phase 1 "two
  residential towers ... 612 residential units"; BP 25 243495 BLD "forty (40) storey
  apartment building containing 417 ... co-op units", foundation permit closed 2026-10-09 —
  FACT. No source ties the five new numbers to particular towers.
- **734–752 Sheppard Ave E:** no DA, no permits (direction E) — FACT (empty). Listings call
  734-752 "Sheppard Square Plaza" — SNIPPET, not used. Nothing on why five numbers appeared.
- **5339 / 5357 Dundas St W, 125 Subway Cres:** no records — FACT (empty). Next door,
  5359 Dundas St W: 50-storey, 571 units site plan NOAC issued, demolition permit issued
  2026-04-28 (CentreCourt; UrbanToronto 26 Jun 2024
  https://urbantoronto.ca/news/2024/06/resubmission-reduces-height-and-density-kipling-station.56359).
  Nothing ties the new numbers to it.
- **31 North Edgely Ave:** CoA B0053/24SC, hearing 2025-06-04, Approved, "To obtain consent
  to sever the existing lot into two new residential lots." — FACT. 31A/31B reserved
  13 Nov 2026, ~17 months later.
- **139 Hay Ave:** CoA B0042/25EYK "To obtain consent to sever the property into two
  undersized residential lots", hearing 2026-01-15, **Refused**, status "TLAB Appeal" — FACT.
  Yet 137 Hay Ave appeared reserved on 25 Nov. INFERENCE: outcome of the appeal unknown; not
  found.
- **48 Laws St:** CoA B0044/26TEY lot addition, approved 2026-09-09 — FACT. Raglan/Wendell:
  nothing.

## 6. Labels

- **Scotiabank Arena:** Global News 30 Jun 2018 https://globalnews.ca/news/4306707/air-canada-centre-gets-new-name
  "As of Sunday, July 1, the ACC Torontonians know will be no more." — FACT. File changed
  23 Nov 2026: 8 years, 4½ months later.
- **BMO Field / Toronto Stadium:** CTV 24 Mar 2026
  https://www.ctvnews.ca/toronto/photos/2026/03/24/toronto-stadium-unveiled-heres-a-look-inside-the-citys-fifa-world-cup-2026-venue/
  "As per FIFA rules, BMO Field will be known as Toronto Stadium throughout the tournament."
  — FACT. City release 3 Mar 2025 used "BMO Field (Toronto Stadium)":
  https://www.toronto.ca/news/city-of-toronto-and-mlse-announce-enhancements-to-bmo-field-toronto-stadium-setting-the-stage-for-the-fifa-world-cup-26-and-beyond/
  Match dates June 12 – July 2 SNIPPET only — not printed.
- **R. C. Harris:** City fast facts https://www.toronto.ca/services-payments/water-environment/tap-water-in-toronto/fast-facts-about-the-citys-water-treatment-plants/
  "Constructed in the 1930s and opened in 1941, it is the largest water treatment plant in
  Toronto"; "Named after Roland Caldwell Harris, Commissioner of Works from 1912 to his death
  in 1945" — FACT. Address 2701 Queen St E from Wikipedia infobox — FACT.
- **Old Mill Pumping Station (5 Old Mill Rd):** three searches, nothing. No heritage listing.
- **Walton Place / Westminster:** Walton Place Supportive Housing, Bellwoods Centres for
  Community Living, "835 Birchmount Rd, Suite 402" —
  https://www.centralhealthline.ca/mapService.aspx?id=51529 FACT. Westminster Presbyterian
  Church "841 BIRCHMOUNT RD" — https://www.canadahelps.org/en/charities/128978749RR0001-westminster-presbyterian-church
  FACT. Isabella Walton deed story — SNIPPET, not used.
- **St. Ambrose:** "St. Ambrose Parish, Etobicoke" at "782 Browns Line" —
  https://stambroseet.archtoronto.org/en FACT.
- **142 Lawrence Ave W → 51 Greer Rd:** permits and DAs at both: nothing (empty).
