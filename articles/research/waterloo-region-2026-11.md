# Research notes - waterloo-region 2026-11

Window 2026-10-30 -> 2026-11-21 (6 snapshots in the month: 4, 5, 7, 19, 20, 21 Nov; 30 pull
days, 0 failed; every later November read matched 21 Nov; next change on file is 2 Dec).
Rows 263,201 -> 263,348 (+147). Brief: net 164 added, 17 removed, 2 significant, 5 splits;
gross 164 / 17 / 26. No waterloo-region flag in `run.py flags` (open flags are haliburton,
brampton, durham, peel-region, york, kitchener only). Nothing HELD.

## From the store (data/waterloo-region/waterloo-region.db)

Identity is synthetic (`syn:` keys; `key_field = ""` in datasets/waterloo-region.toml), so a
moved point is re-keyed as a retirement plus an addition.

- **Additions by municipality and snapshot** (rows whose identity key is new): Kitchener 133
  on 4 Nov, Wilmot 3 on 7 Nov, Cambridge 28 on 19 Nov. 133 + 3 + 28 = 164. Confidence: high.
- **Eskerwood Way 59 (200-317), Taverners Cres 47 (5-80), Mihai Eminescu Way 16 (6-36)**, all
  Kitchener, all 4 Nov. Point types: Eskerwood 33 Building / 26 Multiple; Taverners 23 / 24;
  Mihai Eminescu (17 on file incl. 3, on file since the 16 Oct first read) 5 / 12.
  `--near 200 Eskerwood Way`: 29 Taverners Cres 7 m, 847 Amand Dr 74 m, 19 Mihai Eminescu Way
  155 m, 401 Sandymount St 173 m, 247 Rosenberg Way 265 m.
- **Other Kitchener additions on 4 Nov (11)**: 70 and 75 Blair Valley St (new street to this
  file); Units 1-2 at 104 Boniface Ave, 4 Markwood Dr, 254 Westwood Dr; 185 Gateway Park Dr;
  10 Tu Lane St; RY-555 Westheights Dr (unit "RY", IsPrimary No). `--near 70 Blair Valley St`:
  101 Wild Chicory St 145 m, 136 Jacob Detweiller Dr 183 m, 139 Winter Wren Cres 185 m.
- **Wilmot, 7 Nov**: 136 Foundry St Units 1-3 (Settlement "Baden"); plain 136 stays.
- 40 Millcreek Rd: plain 40 since first read, Units 2 and 3 new 19 Nov, no Unit 1 ever.
  14 Linnwood Ave: 2-14 on file since first read; 3-14 new 19 Nov. 555 Westheights Dr plain on
  file since first read; RY-555 new 4 Nov.
- **Cambridge, 19 Nov (28)**: 6 re-keyed points on Lowrey Ave S (below); 17 unit records on
  houses already on file - 15 "Unit 2" (2-8 Alexander Ave, 2-144 Cambridge St, 2-83 Dawn Cres,
  2-268 Freure Dr, 2-130 Holland Cir, 2-16 Lands Crt, 2-91 and 2-95 Langridge Way, 2-100 Lauris
  Ave, 2-643 Lowther St S, 2-1339 Lydia St, 2-40 Millcreek Rd, 2-104 Myers Rd, 2-310 Newman Dr,
  2-71 Weaver St) and 2 "Unit 3" (3-14 Linnwood Ave, 3-40 Millcreek Rd; 40 Millcreek has 2 and
  3 and no Unit 1); 5 plain numbers - 200 and 242 Blenheim Rd, 2055 Main St, 2 Miseferi Cres
  (Parcel type), 36 Brant Pl (Building). `--near 2 Miseferi Cres`: 305 Franklin Blvd 28 m,
  642 Main St 51 m. `--near 2055 Main St`: 199 Robinson Rd 116 m.
- **The 21 + 3 edits of 20-21 Nov** are those same Cambridge arrivals being completed: 21 gain
  FullAddressWithSettlement (Settlement was already "Cambridge" on arrival) ("..., Cambridge") on 20 Nov; 2-100 Lauris, 2-1339 Lydia and
  2-310 Newman gain AddressPointType "Multiple" on 21 Nov. Edits, not addresses.
- **The 2 net modifications (5 Nov)**: 390 Green Gate Blvd and 32 Old Mill Rd, both Cambridge,
  gain AddressPointType "Building" where it was blank.
- **Lowrey Ave S 117, 119, 121, 123, 127, 129 (Cambridge)**: closed after the 7 Nov snapshot
  and reopened on 19 Nov with identical properties (same FireID, e.g. R117038390148) and the
  points shifted 1.6 (117), 3.7 (119), 8.4 (121), 6.6 (123, 127, 129) m. 125 did not move. One snapshot transition, no gap. These are the 6 "removed" and 6 of
  the "added" on Lowrey: re-keyed points, not new or lost addresses. So 158 genuinely new,
  11 genuinely gone.
- **580 Beaver Creek Rd (Waterloo), units 85, 86, 108, 111-115, 117-119**: on file since the
  16 Oct first read, gone on the 19 Nov snapshot (still gone at 21 Nov and 2 Dec). Region file
  labels every unit at 580 "Townhouse" (UnitType). Unit records 340 -> 329; plain 580 stays.
  Same eleven numbers the City of Waterloo's own layer dropped on 4 Nov
  (articles/research/waterloo-2026-11.md) - the Region's file followed 15 days later.

## Cross-check against the cities' own layers (this tracker's other stores)

- **Kitchener (data/kitchener/kitchener.db)**: Eskerwood Way, Taverners Cres and the 16 Mihai
  Eminescu numbers arrived in the City's file on the **21 Sep** snapshot
  (articles/research/kitchener-2026-09.md). The Region's file has them from **4 Nov**, 44 days
  later. Set check: every Region number on the three streets is in the City file; first seen
  21 Sep, except some Mihai Eminescu numbers from 4 Sep. Units 1-2 at 104 Boniface Ave,
  4 Markwood Dr, 254 Westwood Dr: City file from 21 Sep (plain numbers since 10 Jun).
  70 and 75 Blair Valley St: City file from 11 Oct. RY-555 Westheights Dr: in the City
  file since the tracker's first read, 10 Jun. Kitchener's own file did not change in November
  (articles/README.md row). Confidence: high (store).
- **Cambridge (data/cambridge/cambridge.db)**: the City's layer has not changed since 7 Aug.
  It has none of the five new plain numbers (200, 242 Blenheim; 2055 Main; 2 Miseferi; 36 Brant
  Pl) and none of the 17 unit records (all 17 checked by street + number; 14 Linnwood has only
  its Unit 2); it holds the plain houses (e.g. 1339 Lydia St, 643
  Lowther St S, 40 Millcreek Rd). In November the Region's file is ahead of the City's own.
  Confidence: high (store) - but the Cambridge layer formats units differently ("8 MISEFERI
  CRES 117"), checked by number, none present.

## Outside record

- **Eskerwood / Taverners / Mihai Eminescu = Stamm Investments' draft plan 30T-14201, Rosenberg
  community.** LPAT decision PL171483, 14 Feb 2020: ~43 ha at 186 Gehl Place "within the
  Rosenburg Community"; Tribunal granted draft approval; the draft plan labels the three
  streets; revision table "Sept. 20, 2016 ... addition of Mihai Eminescu Way"; registration in
  stages. https://www.omb.gov.on.ca/e-decisions/pl171483-Feb-14-2020.pdf
  Confidence: high (carried from kitchener-2026-09 notes; primary source naming the streets).
- City of Kitchener Zoning Grid Schedule 63 (26 Jun 2023) already labels Eskerwood Way,
  Taverners Cres, Mihai Eminescu Way, Amand Dr, Rosenberg Way.
  https://app2.kitchener.ca/appdocs/Zonebylaw/PublishedCurrentText/Appendix%20A%20-%20Zoning%20Grid%20Schedules//SCHEDULE_63.pdf
  Confidence: high (agent extracted PDF text). Not used in the article (one source suffices).
- NOT used: a research agent's guess that the streets are Mattamy "Wildflowers" / DP 30T-18202,
  resting on listings for neighbouring streets; contradicted by the LPAT decision above.
- **Mihai Eminescu**: Romania's national poet (1850-1889).
  https://en.wikipedia.org/wiki/Mihai_Eminescu - high. No Kitchener record of why the street
  carries the name. A Romanian Orthodox church (St. John the Baptist, 2150 Bleams Rd) is
  1.5-2 km away (https://www.oca.org/parishes/oca-ro-kitsjb) - no evidence of a link; NOT used.
- **Blair Valley St = "Harvest Park at Doon South"** (listings): KeyHomes, Lot H43
  https://www.keyhomes.ca/property/ontario/kitchener/30177433 (from kitchener-2026-10 notes);
  rew.ca Lot H42 https://www.rew.ca/properties/lot-h42-blair-valley-street-kitchener-on names
  Activa. Confidence: medium-high (listings). UrbanToronto forum "Stauffer Woods" and a
  Jan 2026 neighbourhood-meeting snippet (calendar.kitchener.ca, 403): NOT used.
- **580 Beaver Creek Rd = Green Acre Park**, a park of mobile homes; see
  articles/research/waterloo-2026-11.md (Campendium, rew.ca unit 243). New agent pass: more
  resale listings (rew.ca lot 158, realtor.ca 236, kijiji 235), nothing about removals in
  2025-2026. **Public record silent on why the eleven left.**
- **136 Foundry St, Baden**: 2025 listing as a duplex (realtor.ca MLS 40699113,
  https://a2-ws-realtor-pr.realtor.ca/real-estate/27936201/136-foundry-street-baden), but a
  second listing describes a single house; inconsistent. No committee of adjustment or permit
  record found. NOT used; record treated as silent.
- **2 Miseferi Cres**: a rental listing for 8 Miseferi Cres calls it "MODAL on Main"
  (https://www.point2homes.com/CA/Home-For-Rent/ON/Cambridge/8-Miseferi-Crescent-Unit-12-12.html);
  Reid's Heritage "Modal at Main" at Main St / Franklin Blvd
  (https://www.livabl.com/cambridge-on/modal-at-main). Fits `--near` (Franklin Blvd 28 m,
  Main St 51 m). Confidence: medium (listings). Used, attributed.
- **2055 Main St, 200 / 242 Blenheim Rd, 36 Brant Pl**: nothing specific found. Activity nearby
  on Blenheim (160 Blenheim OPA/ZBA, Cambridge West road realignment) does not name these
  numbers - NOT used. Record silent.
- **Cambridge ARUs**: City programme allows up to two additional residential units per
  detached/semi/townhouse lot (three in total), building permit required.
  https://www.cambridge.ca/business-building-development/building-planning/additional-residential-units
  Confidence: high for the programme; nothing ties these 17 records to permits. Used as
  context only, with that caveat.
- **"RY" in RY-555 Westheights Dr**: no public source defines it. Kitchener's duplex/ADU meter
  guide asks "Is this a Rear Yard ADU" and says main floor is always unit 1
  (https://kitchener-ca.govstack.com/media/x5wabzgu/dsd_build_duplex_adu_guide.pdf). "RY = rear
  yard" is plausible, unconfirmed - NOT stated as fact.
