# Research notes - Thunder Bay, 2026-11

Window 2026-09-09 -> 2026-11-25 (one snapshot, 25 Nov; the file did not change in October).
Brief: 64 added, 2 removed, 44 significant, net +62, 45,164 on file. 30 pull days in
November, 0 failed. No open flag for thunder-bay (`run.py flags`, 2026-12-09).

## From the store

- **Weiler Blvd 511-605 + Bruin Cres 221-241 (36 addresses).** 26 numbers on Weiler
  (511-595 every 4, then 597, 599, 603, 605) in a straight line at lon -89.3043, and 10 on Bruin
  Cres (221-241) beside them. Parcel numbers PCL_PIN 622681558-622681591 (34 parcels) run unbroken across
  both streets: one block of parcels registered together. 597/599 share 622681559, 603/605
  share 622681558 (the second number on each is "Address Only"). Previous highest numbers on
  file: Weiler from 695 up, Bruin to 217. Neighbours (lookup --near 551 Weiler): 164 Bruin
  Cres 47 m, 4403 Neebing Ave 152 m, 1090 Toronto St 176 m, 100 Cougar Cres 234 m.
- **Weiler Blvd 814-824 (6 addresses)** all on one parcel 622681473, 6.6-8.1 m apart in a row (haversine)
  (five "Address Only", 824 "Regular Property"). Neighbours: 435 Muskrat Dr 32 m, 101
  Reindeer Ave 102 m. Next door, **828-838 Weiler** (on file before) moved from one shared
  parcel 622681472 to six separate parcels 622681595-600; same for 191/193 and 195/197 Bruin
  Cres, 165/167 Bruce St, 110/112 Conestoga St, 99/101 Lawrence Ave, 554 Strand/478 Tokio.
  16 rows changed only PCL_PIN, 11 PCL_PIN + REFNAME/TYPE. The file does not say why.
- **Meadow Pl (8 addresses, new street).** 1025, 1030, 1035, 1040, 1045, 1050, 1055, 1065
  (no 1060). No PCL_PIN on any of them; ROOT field reads "MEADPW PL" (typo in source),
  STREET/COMPLETE read MEADOW. Nearest: 2139 15th Side Rd 49 m, 1660 Highway 61 139 m.
  Same day, 2139 15th Side Rd's point moved ~6.0 m (re-keyed by the tracker as one removal
  and one addition; same PIN 622590184). No "Mountain View" street anywhere in the store.
- **2010 Innovation Dr -> 1210 Innovation Dr.** Same coordinates (48.41066, -89.2847), same
  PIN 621170113: a renumber the tracker shows as a retirement + addition (identity is
  number + street). 2010 had been on file since the first snapshot.
- **1217 Innovation Dr** (PIN 621170118), **1064 Innovation Dr** (621170076), **1300 Capital
  Way** (621170115): new, same parcel series as 1091 Central (621170041) and 1112 Premier
  Way (621170117, Sept). 1064 is 74 m from 915 Golf Links Rd and 133 m from 1175 Central
  Ave. 1217 is 100 m from 1300 Capital Way and 115 m from 1112 Premier Way.
- **639 Hilldale Rd** - not new. The September row (no ADDRESS / ADDRESS_NUMBER fields) is
  still on file, and a second point carrying those fields appeared 5.6 m away, same PIN
  622330365. Two points for one address now; brief counts it as an addition.
- **Erindale Cres 400-413 -> Erindale St** (8 addresses: 400, 401, 404, 405, 408, 409, 412,
  413). 418 and up stay Erindale Cres. **4256 Broad Oaks Pl -> Broad Oaks Dr.** Brief lists
  no street renames because STREET (the bare name) did not change; only the type did.
- Other new: 220 and 240 Junot Ave S (one City Owned parcel 621870498), 230 McVicar St
  (City Owned), 315 Burwood Dr, 125 North St, 110 Round Blvd, 6480 Townline Rd (next
  door 6500 Townline's parcel changed the same day, 622390009 -> 622390173; 6480 is
  622390174), 495 Wardrope Ave.
- TYPE flips: 113 Amelia St W City Owned -> Regular; 216 Brodie St S and 208 Simpson St
  Regular -> City Owned; 131 Syndicate Ave S Address Only -> City Owned; 635 Fulton Blvd
  and 880 Oliver Rd Regular -> Address Only.

## From outside

- **Mountain View Estates / "Formally 2139 15th Side Rd."** keyhomes.ca listing for 12
  Mountain View Dr. (MLS X13245048, "Listed 239 days ago" on 2026-12-09, so about mid-April
  2026): "MOUNTAIN VIEW ESTATES", "Up to 9 lots available.", directions "Down Hwy 61. South
  down 15th Side Rd. The first street on the right.", municipal water + septic, Tarion.
  https://www.keyhomes.ca/property/ontario/thunder-bay/29596128 - fetched and read.
  High confidence on what the listing says. Medium on the identification with Meadow Pl:
  location fits (49 m from 2139 15th Side Rd, ~140 m from Hwy 61), the name does not.
  realtor.ca copies (29596128, 29542777) 403'd.
- **1091 Central Ave rezoning** (from the September notes) - retail warehouse with gas
  station, south side of Central, west of Golf Links Rd, north of Innovation Dr. Your
  ThunderBay, 14 Apr 2025. https://yourthunderbay.ca/114107-2/ - read in Sept.
- **Costco** - NetNewsLedger 7 Apr 2026 (read in Sept):
  https://www.netnewsledger.com/2026/04/07/costco-in-thunder-bay-could-reshape-jobs-prices-traffic-and-retail-across-northwestern-ontario/
  City notice "Growth Continues as Costco Permit Application Submitted" now 404s.
  Search summaries mention "final site plan approval" and a fall 2027 target (Oct 2026) -
  unread, not used.
- **Parkdale, Bruin Crescent stage** - TBNewsWatch "City approves next stage of Parkdale
  subdivision" (summary: seventh stage, 55 lots, new Bruin Crescent north of existing
  development across from Cougar Crescent, part of the 1992 plan; William Bog concern).
  https://tbnewswatch.com/local-news/city-approves-next-stage-of-parkdale-subdivision-7339746
  - 403, date unknown, search summary only. Not used in the article.
- 828-836 Weiler listings (REW, condos.ca) described in search summaries as brand-new
  townhomes by Syncor Contracting - pages not read. Not used.
- 2365 15th Side Road: City notice of a 56-lot subdivision on partial services (search
  summary); the notice URL 404s. Not shown to be Meadow Pl; 2365 is a different number.
  Not used.

## Searched, nothing found

- "Meadow Place" / "Meadow Pl" Thunder Bay - nothing.
- Weiler Blvd 511-605 / Bruin Cres 221-241 - only listings for older numbers; nothing on a
  plan, street extension or registration date that could be read.
- "Erindale Crescent" / "Erindale Street" Thunder Bay - nothing.
- 1217 / 1064 / 1210 Innovation Drive, 1300 Capital Way - nothing.
- Neighbourhood name for Weiler/Bruin: listings fetched (REW 156 Bruin, REMAX 170 Bruin)
  name only "Thunder Bay"; article uses cross streets.
