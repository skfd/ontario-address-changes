# Research notes — Brampton, 2026-11

Raw findings behind `articles/researched/brampton-2026-11.md`. Notes, not prose.
Window researched: net 2026-10-31 → 2026-11-30 (27 snapshots inside the month; 29 pull
days, 1 failed). Research done 2026-12-24.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **SNIPPET** = seen only in a search-engine summary; the page itself could not
be read — do not print. **EMPTY** = searched, nothing found. Every claim carries a URL.

Source caveat (as before): the City's monthly addressing lists live at URLs named only
by month and are overwritten each year. On 2026-12-24 `October.pdf` is the October 2026
list (PDF created 2026-11-16) and `November.pdf` the November 2026 list (created
2026-12-10).

---

## 0. Store-side findings (this repo, not the web)

Net, 10-31 → 11-30: rows 250,071 → 250,457 (+386); added 393, removed 6, location 9
(floor 25 m), significant 150, 3 split events. Gross: added 393, removed 6, location 50,
significant 210. HELD: 2026-11-22, 299 modified [PROP_CODE_DESC] (technical
mass-modified flag) — excluded everywhere, not news. No open flag for brampton.

**Added 393, by `PROP_CODE_DESC`:** Condo Apartment 197, Single Family Detached 123,
Semi Detached 38, Freehold Townhouse 10, Commercial 7, Road Widening 7, Link Home 2,
Industrial 2, Office 2, One Foot Reserve 2, Road Parcel 1, and a few singles.

Decomposition: 198 unit numbers at 180 and 215 Veterans Dr (§1); 169 Unit 2s (§2);
10 "UNASSIGNED" land records (road widenings, reserves, a road parcel, open space —
not addresses anyone lives at); 1 Raj Kapoor St (§3); 1 and 54 Circleview Cres (§2);
2-5 and 3-5 Mill St N; scattered commercial/office units: 100-9425 Clarkway Dr,
104-6161 Mayfield Rd, 106-18 Kensington Rd, 1001-24 Queen St E (11-20), 213-164
Sandalwood Pkwy E, 2A-142 Kennedy Rd S, 9-10 Tasker Rd, 0 Tasker Rd, 6 Wilson Ave
(11-13), 309-180 Valerian St, 4-10 Coventry Rd.

**Veterans Dr.** All 198 unit records first appear on the 2026-11-15 snapshot (the
busiest day: 204 added). 215 Veterans Dr: 124 unit numbers 101–1211, floors 1–12
(3 on floor 1, 10–12 a floor above), site plan SP17-105, postal L7A5L6; 122 coded Condo
Apartment, 410-215 coded "One Foot Reserve" and 901-215 "Commercial" (file's coding,
not explained). 180 Veterans Dr: 74 unit numbers 101–809, floors 1–8, SP18-009, postal
L7A5G7, all Condo Apartment; the list skips 309 and 808. Both plain addresses (215, 180)
on file since the first read (2026-06-10) as Condo Apartment and still there (parent
remains). 225 Veterans Dr: plain address only, no units. On 11-24 all of them were
re-pointed by a few metres (below the 25 m floor; gross location activity).
Nearest other streets (end-Nov store): 180 is 14 m from 309-180 Valerian St, 52 m from
Dufay Rd, 70 m from 0 Sandalwood Pkwy W. Ward 6.

**Unit 2s:** 169 net additions with unit "2" outside Veterans Dr (SFD 118, Semi 38,
Freehold Townhouse 10, Link Home 2, Commercial 1), on 154 streets, every ward (6: 32,
5: 29, 4: 21, 10: 21, 1: 15, 9: 14, 7: 11, 8: 11, 2: 10, 3: 5). Arrival by snapshot
(keys first seen in Nov, 172 incl. three Kennedy Rd S units, Lionhead Golf Club, 2-5
Mill): 11-03 6, 11-04 4, 11-05 18, 11-06 3, 11-07 9, 11-11 5, 11-15 2, 11-17 19,
11-18 17, 11-22 19, 11-26 42, 11-27 15, 11-28 13. Earlier months: Jul 265, Aug 243,
Sep 246, Oct 263.

**Raj Kapoor St:** 1 RAJ KAPOOR ST first on the 2026-11-26 snapshot; the only address on
the street. Single Family Detached, ward 9, block plan 48-1.001, SEC_PLAN_AREA "48 (b)",
Lot 17 Con 4 EHS. GIS_ID 1669569 — in sequence with 47 Thorold Dr (1669570) and 49
Thorold Dr (1669571), both on file since 06-10. Nearest: 47 Thorold Dr 12.5 m, 82
Tapscott Cres 37 m, 3 Strand Cir 49 m. Not on the City's November addressing list.

**Removed 6:** 15-, 17-, 18-900 Ray Lawson Blvd (Commercial Condo, last seen 11-12, gone
11-13; units 1–14 and 16 and the plain 900 remain). 241 Queen St E (Commercial, SP06-020,
last seen 11-06). 50 Kennedy Rd (Commercial, last 11-15/16, gone on 11-17 snapshot).
3-10 Coventry Rd (last 11-12) with 4-10 Coventry Rd added 11-13 — a unit number changing,
counted as one out one in. Nothing searched; no public reason found or claimed.

**5 Mill St N:** coded "Other" since June; on 11-27 recoded Single Family Detached and
Units 2 and 3 added (plain 5 remains). 14 m from 124 Queen St W. Not on the November
two-unit register (that has 18 Mill St S, a different address).

**Heritage field, 22 November.** All 94 changes on the 11-22 snapshot:
LISTED → blank 39; POTENTIAL HERITAGE VALUE → blank 43; POTENTIAL HERITAGE VALUE →
LISTED 12. Counts of records: 10-31 DESIGNATED 953, LISTED 616, POTENTIAL HERITAGE VALUE
55, DESIGNATION IN PROGRESS 7; 11-30 DESIGNATED 953, LISTED 590, PHV 0, DIP 7.
- LISTED → blank includes 8, 12, 14, 16, 18, 20, 24, 28, 93, 104, 127 Queen St W; 30, 31
  Church St E; 39 Chapel St; 22, 24 John St; 200, 239, 253, 284 Main St N; 28 Archibald
  St; 42, 56 Wellington St W; 79 Wellington St E; 8 Mary St; 80, 84 Wilson Ave; 77 Nelson
  St W; 57 Elizabeth St S; 80 Mill St S; 39 Mill St N; 16 Peel Ave; 10294 and 8957
  Heritage Rd; 10450 McVean Dr; 155 Salvation Rd; 5556 Countryside Dr; 8935 Mississauga
  Rd; one UNASSIGNED.
- PHV → blank: Main St S 61–140 (38 records incl. 133A, 66A/B, 2-89), 13 and 2-13
  Clarence St, 5 UNASSIGNED.
- PHV → LISTED: 79, 83, 84, 93, 102, 108, 114, 2-114, 118, 144 Main St S; 6 Etobicoke Dr;
  one UNASSIGNED.
These are records, not properties (a unit record and its building both carry the flag).

**Direction suffixes, 17 November.** 38 records gained a STREET_DIRECTION, so the full
address gained it too: 24 Kennedy Rd → Kennedy Rd S, 11 Church St → Church St E, 2
Kennedy Rd → Kennedy Rd N, 1 McLaughlin Rd → McLaughlin Rd N. Neighbours already
carried the suffix. INFERENCE: editorial fill, not a rename (no number or street
changed).

**Biggest net move:** 293 Queen St E, 42 m. 9 net moves ≥ 25 m in all.

**Wards gaining:** 6 +234 (198 Veterans + 32 Unit 2s + …), 10 +30, 5 +29.

---

## 1. Veterans Drive — M Condos (Primont Homes)

- 215 Veterans Dr = "M Condos 2", Primont Homes, 12-storey, 258 units **for 215 and 225
  together**, "Built in 2023"; condo corporation "PCC-1157", "Date Registered Nov 24,
  2023" — https://condos.ca/brampton/m-condos-2-215-veterans-drive-225-veterans-drive —
  FACT (read by research agent).
- Owner "Primont (M2 Condos) Inc." at "215 & 225 Veterans Drive"; certificate of
  substantial performance, work "substantially performed November 24, 2023", published
  2024-01-18 — https://canada.constructconnect.com/dcn/certificates-and-notices/BCC77251-C625-4144-9E1A-7EABCF11E0FE
  — FACT.
- Strata.ca "13-storey" — SNIPPET, do not print (conflicts with 12; the file's unit
  numbers run to floor 12).
- 180 Veterans Dr = "M Condos", 8 storeys, 75 units —
  https://www.condodork.com/en/brampton/m-condos-180-veterans-dr — FACT.
- Primont, 8 storeys, 75 units, NW corner of Sandalwood Pkwy and Veterans Dr —
  https://hamiddanaie.com/M-Condos-by-Primont-Homes — FACT (old pre-construction page,
  "Approx Occupancy Date: May 2020").
- UrbanToronto forum: "The first phase, an 8-storey building at Veterans Drive and
  Sandalwood is just nearing completion" (17 May 2021) —
  https://urbantoronto.ca/forum/threads/m-condos-brampton-primont-multiphase-to-28s-core-architects.32341/latest
  — FACT (forum post; use as "a forum post in May 2021 described…").
- Apartments.com "built 2018", PSCC #1101 for 180 — SNIPPET, do not print.
- Why the unit numbers appeared in November 2026 — EMPTY (`"SP17-105" OR "SP18-009"
  Brampton Veterans Drive Primont`; `Primont M Condos PSCC`). INFERENCE: the file
  catching up years after registration/occupancy; print as "nothing public explains
  the timing".
- Origin of the name Veterans Drive — EMPTY; By-law 286-2017 naming "Remembrance Road
  and Veterans Drive" seen only as SNIPPET. Not printed.

## 2. Two-unit registers and the addressing lists

- **October 2026 list** (https://www.brampton.ca/EN/residents/Building-Permits/homeowners/Municipal%20Addressing%20List/October.pdf,
  created 2026-11-16) — FACT, read with pdftotext:
  - "Registered Two-Unit Dwelling Report — October 1 – October 31, 2026": 263 entries.
    Matched against Unit 2s whose record first appeared in October: 262 match. The
    other reads "113 Sugarhill Dr, Unit #2 … October 19, 2026"; the file has no Unit 2
    at 113 Sugarhill but added **2-13 Sugarhill Dr on 2026-10-21**. INFERENCE: one of
    the two has a typo; can't say which. File's October Unit 2 count was also 263.
  - Registered plan M2199 (printed October 14, 2026): 73–51 Carl Finlay Dr and the
    Glowing Cres numbers; "Total Singles 47"; two lots "Unassigned". The file added 32
    Glowing Cres + 12 Carl Finlay on 2026-10-15. Resolves the October article's "what to
    watch".
  - Also: 98 Veterans Dr, Unit #2 (Oct 20) — unrelated to the condos.
- **November 2026 list** (https://www.brampton.ca/EN/residents/Building-Permits/homeowners/Municipal%20Addressing%20List/November.pdf,
  created 2026-12-10) — FACT:
  - Register "November 1 – November 30": 205 entries. 167 match a Unit 2 the file added
    in November; 37 match one the file added on 2026-12-01 or 12-02; 1 — "8 Malcolm
    Cres, Unit #2 … November 2, 2026" — has no Unit 2 in the file as of the last
    snapshot (2026-12-20).
  - Corner lots, Plan M2176 lots 1, 60, 88: "1 Circleview Crescent", "54 Circleview
    Cres", "53 Misted Breeze Street". File: 1 Circleview Cres added 11-26, 54 Circleview
    Cres 11-27; 53 Misted Breeze St on file since June.
  - New commercial building: 9916 Airport Road (on file since 2026-07-24).
  - Veterans Dr condos, Raj Kapoor St: not on the list.
- City ARU registration rule (from September/October notes):
  https://www.brampton.ca/EN/residents/Building-Permits/second-dwelling — "To be legal,
  second units, third units and Garden Suites must be registered with the City of
  Brampton". FACT (read 2026-11-03).

## 3. Raj Kapoor St

- 2011 City announcement of a "Raj Kapoor Crescent", location not given: "The City
  previously announced a Raj Kapoor Crescent, in an unannounced location" —
  https://en.wikipedia.org/wiki/Brampton_Arts_Walk_of_Fame — FACT (page read; its sources
  404).
- "The street will be named as Raj Kapoor Crescent" in Brampton, tied to the 2011 IIFA
  weekend — https://www.dnaindia.com/entertainment/report-street-in-brampton-to-be-named-after-raj-kapoor-1551826
  — FACT.
- City press release "Brampton Street to be named 'Raj Kapoor Crescent'" (2011), URL now
  404 — SNIPPET via Wikipedia footnote. Not printed as a link.
- Raj Kapoor: "14 December 1924 – 2 June 1988", born Peshawar, Indian actor and
  filmmaker — https://en.wikipedia.org/wiki/Raj_Kapoor — FACT.
- "Raj Kapoor Street" in any council item, by-law, news or developer page — EMPTY
  (`"Raj Kapoor Street" Brampton`; `Brampton street named after Raj Kapoor`; `"Raj
  Kapoor St" OR "Raj Kapoor Street" Ontario subdivision`; `Brampton "Raj Kapoor" street
  sign unveiled`; `"Raj Kapoor" Brampton street council 2025 OR 2026`).
- INFERENCE (not printed as fact): the 2026 street is the 2011 promise. Nothing connects
  them; the article says so.
- Research agent's note that SPA 48(b) lies east of Dixie Rd conflicts with the brief I
  gave it, not with the store; not used. The article places the street only by its
  store neighbours (Thorold Dr, Tapscott Cres, Strand Cir).

## 4. Heritage field, 22 November

- Provincial deadline: "Municipalities now have until January 1, 2027, to issue a
  notice of intention to designate"; a listed property removed cannot be relisted "for a
  period of five years starting January 1, 2027"; Bill 200 Royal Assent June 6, 2024 —
  https://ero.ontario.ca/notice/019-8738 — FACT.
- inSauga, 14 Sept 2026: "Brampton intends to remove 70 properties from its municipal
  heritage registry — and possibly more"; staff reviewed 300+ listed properties; Heritage
  Board dealt with it; council to approve; no addresses —
  https://www.insauga.com/removal-of-70-properties-from-bramptons-heritage-registry-clears-way-for-development/
  — FACT.
- Brampton engagement page: listed properties "must be officially designated by the end
  of 2026 or they will lose heritage protection"; ~60 downtown properties meet the
  criteria; no addresses — https://letsconnect.brampton.ca/heritage — FACT.
- Brampton 2026 notices archive: notices of intention to designate 64 Union St, 93 and
  38 Scott St, 115 Mill St S, 15 Bramalea Rd; by-laws for 7749 Kennedy Rd S and 3448
  Castlemore Rd. None of the 94 addresses —
  https://www.brampton.ca/EN/City-Hall/Pages/Public-Meetings-and-Notices-Archive.aspx — FACT.
- Main Street South HCD page: District Plan "IN PROGRESS", latest dated event a 27 Sept
  2018 public meeting —
  https://www.brampton.ca/EN/Arts-Culture-Tourism/Cultural-Heritage/Pages/Main-St-S-HCD.aspx
  — FACT for status. INFERENCE (not printed as fact): "potential heritage value" on Main
  St S came from that study.
- Published listed register last updated July 2021 —
  https://www.brampton.ca/EN/Arts-Culture-Tourism/Cultural-Heritage/Documents/Listed_Register.pdf
  — FACT.
- Council vote / staff list for the 70 — EMPTY (queries: "Brampton heritage register
  listed properties removal 2026 Main Street South"; "Brampton Heritage Board 2026
  delisting listed properties"; "Brampton council heritage register delist properties
  October November 2026"; eScribe not indexed). The 94 record changes are *consistent*
  with the delisting; nothing ties them address by address. 82 records lost a flag vs
  "70 properties" — different units (records vs properties), and unverified.
- The 12 PHV → LISTED upgrades — EMPTY, unexplained.

## 5. Not researched / silent

- 900 Ray Lawson Blvd units 15, 17, 18; 241 Queen St E; 50 Kennedy Rd; 1001-24 Queen St
  E; 6 Wilson Ave; 5 Mill St N units — not searched beyond the lists above; the article
  states them as file facts only.
