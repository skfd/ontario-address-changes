# Research notes — City of Mississauga, 2026-11

Raw findings behind `articles/researched/mississauga-2026-11.md`. Notes, not prose.
Window: net 2026-10-16 → 2026-11-01. The tracker's first snapshot is 2026-10-16. Every
read from 10-17 to 10-31 and from 11-02 to 11-30 matched the file already on record, so
the month holds one change, the 1 November update. 30 pull days (11-01 .. 11-30), 0
failed. `run.py flags` shows no open flag for mississauga. HELD: 2026-11-01, 24,261
location-only modifications (reviewed as technical); excluded from every number.
Research done 2026-12-06.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found.

---

## 0. Store-side findings

Rows 219,790 → 219,959 (+169); added 176, retired 7. No splits, renames, renumbers or
status changes. Gross = net (one update).

**W11 cluster (120 added)**: new streets GORMLEY TR (6800–6860, 49), MARC GARNEAU CIR
(380–472, 31), BATEAU AVE (6870–6914, 21), SOLOMON PL (370–382, 6), plus 412–438 DERRY RD
W (13). ADDR_ID 510498–510618, one run. Two CITY_PINs only: 4445800 (94) and 4445700 (26).
All Ward 11. `--near`: 6800 Gormley Tr is 28 m from 307 Oaktree Cir and 33 m from 393
Arrowsmith Dr; 412 Derry Rd W is 30 m from 388 Marc Garneau Cir; 376 Derry Rd W (still on
file, with 390) is 38 m from 380 Marc Garneau Cir.

**Malton cluster (30 added)**: 3217–3243 BRANDON GATE DR (10), 7602–7634 ROSELLE CRES (12),
7581–7601 NETHERWOOD RD (8). All on CITY_PIN 32071400, ADDR_ID 510259–510288, Ward 5.
Roselle Cres and Netherwood Rd are not new streets (only new numbers). `--near` 3229
Brandon Gate: 24 m from 7581 Netherwood, 78 m from 7765 Redstone Rd, 96 m from 7558 Lully
Crt.

**Dundas St (14 added)**: seven pairs, one each side, each pair near a cross street:
3 E / 4 W (Hurontario, 36–40 m from 2583 Hurontario St); 132 W / 141 W (Confederation
Pkwy, 37–75 m from 2619 Confederation); 143 E / 152 E (near Kirwin Ave, 79 m from 3034
Kirwin); 627 E / 648 E (118 m from 2542 Cawthra Rd); 971 E / 978 E (near Tomken, 100 m
from 3055 Tomken Rd); 1381 E / 1402 E (near Dixie, 133–158 m from 2555 Dixie Rd); 1837 E /
1844 E (near Wharton Glen Ave / Wharton Way, ~145 m). Each has its own new CITY_PIN
(35879200–35900300). Wards 1, 3, 4, 7.
- INFERENCE (not printed): the pairing at intersections looks like something built in the
  road allowance. Not published as a cause.

**Lone additions (12)**: 7033 Estoril Rd, 9 Rosewood Ave, 1090 Marina Vista, 895 Seventh
St, 1148 Haig Blvd, 3690 Stratton Woods, 4617 Regents, 4179 Woodington, 632 Lakeshore,
3120 Victory, 2589 Eglinton, 1208 Mississauga. Not researched.

**Retired (7)**:
- 1444, 1448, 1454, 1458 CAWTHRA RD: ADDR_ID 844, 843, 842, 840 (among the oldest ids in
  the file). 1462 Cawthra (id 839) remains.
- 1275, 1281 LORNE PARK RD: ADDR_ID 490786–490787, a recent consecutive pair; 1271 and
  1287 remain.
- 2207 DIXIE RD (id 207197); 2201 and 2211 remain.

**Unit labels (526 modified, "Full Address; Location")**: FULLNAME gained " UNIT nnn" for
unit rows that already had UNIT_NO: 3880 DUKE OF YORK BLVD 378, 2556 ARGYLE RD 77, 2542
ARGYLE RD 70, 1625 BLOOR ST 1. Their points also moved: min 4.6 m, median 52 m, max 99 m.
At month end 69,514 rows with a unit carry "UNIT" in the full text (68,975 before); 1,039
unit rows still do not.

**CITY_PIN (309 modified)**: 98 PIN-only, 211 PIN + location. Parcel bookkeeping.

**Location + unit (13)**: not researched.

## 1. 376 / 390 Derry Road West (Ballymore)

- FACT: insauga, 30 May 2024: "120 townhouses proposed to replace derelict homes in
  Mississauga". 376 and 390 Derry Road West, south side, east of McLaughlin Road, in
  Meadowvale; backs onto Oaktree Circle. Ballymore Homes. 48 condo townhouses + 72
  back-to-back townhouses + 2 semis + 2 detached (124 units) + a commercial building
  fronting Derry. Staff recommended approval for Planning and Development Committee, 3
  June 2024. https://insauga.com/120-townhouses-proposed-to-replace-derelict-homes-in-mississauga
- FACT: City file OZ/OPA 24-2 W11 & 21T-M 24-1 W11, "376, 390 Derry Road West and 0
  Oaktree Circle"; owner Ballymore (Uptown Meadowvale) Corp (from search extract; the
  yoursay page now redirects to the active-applications list).
  https://yoursay.mississauga.ca/oz-opa-24-2-w11-21t-m24001-w11-376-390-derry-road-west-and-0-oaktree-circle
  Concept plan: https://mississauga.ca/wp-content/uploads/2024/12/05145623/Concept-Plan-OZ-OPA-24-2-W11-21T-M24001-W11.pdf
- Confidence: high that the new streets sit on this site (location matches to tens of
  metres; 376/390 still on file next to them). The 120 new addresses equal the headline
  townhouse count, but the file's split (107 on four new streets + 13 on Derry) cannot be
  matched to the plan's blocks. Article states both numbers and claims no match.
- EMPTY: street names Gormley, Marc Garneau, Bateau, Solomon: no naming by-law or
  explanation found. Marc Garneau is the name of the Canadian astronaut and former MP, but
  nothing public ties the street to him. Not printed as a namesake.

## 2. Malton parcel (Brandon Gate / Roselle / Netherwood)

- EMPTY: two searches for a development application or builder at Brandon Gate Dr /
  Netherwood Rd / Roselle Cres. Results were older condo townhouses elsewhere on Brandon
  Gate (3525, 4020) and Malton, North Yorkshire. Printed as silent.

## 3. Dundas Street pairs

- EMPTY: searches on 627, 1381, 1844 Dundas St E returned other Dundas applications (1995,
  1580–1650, 1225, 1000–1024, 805 Dundas St E), none at these numbers.
- Context, not used as cause: Dundas BRT Mississauga East is in design, with construction
  expected late 2026/2027 (https://www.mississauga.ca/projects-and-strategies/environmental-assessments/dundas-bus-rapid-transit/).
  Nothing ties the new points to it. Not printed.

## 4. 1444–1458 Cawthra Road

- FACT: City file OZ 18/010 W1, 1444, 1450, 1454 and 1458 Cawthra Road, west side north of
  Arbor Road (2019 notice). Later notice lists 1448.
  https://www7.mississauga.ca/documents/PublicNotices/2019/OZ_18_010_W1_1444,_1450,_1454_and_1458_Cawthra_Road.pdf
  https://mississauga.ca/wp-content/uploads/2022/03/03083323/OZ-18-010-W1-Notice.pdf
- FACT: insauga, 6 Apr 2022: 1444 to 1458 Cawthra Rd, across from the Carmen Corbasson
  Community Centre; 12 three-storey townhouses + 4 two-storey detached (16 units);
  conditional approval at Planning and Development Committee on 28 March (2022); conditions
  include a subdivision agreement and "satisfying street naming requirements".
  https://insauga.com/new-townhouses-detached-homes-to-be-built-in-older-mississauga-neighbourhood
- Confidence: high on the match (the four retired numbers are the four in the file). Not
  known: whether the houses are demolished, or what addresses the new homes will get.

## 5. 1275 / 1281 Lorne Park Road, 2207 Dixie Road

- EMPTY: one search on 1275/1281 Lorne Park Rd returned listings for 1268 and 1271 only.
  2207 Dixie not searched separately. Printed as silent.

## 6. 3880 Duke of York Blvd

- FACT, not this month's news: council voted 19 Nov 2025 to remove the street's association
  with Andrew Mountbatten-Windsor and keep the name (news release 20 Nov 2025).
  https://www.mississauga.ca/city-of-mississauga-news/news/council-votes-to-remove-association-of-duke-of-york-blvd-with-andrew-mountbatten-windsor/
  The file's November edit only added unit text, and the street name did not change. Not
  used in the article: it is a year old and unrelated to the edit.
