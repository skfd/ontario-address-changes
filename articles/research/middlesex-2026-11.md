# Research notes — County of Middlesex, 2026-11

Raw findings behind `articles/researched/middlesex-2026-11.md`. Notes, not prose.
Window: net 2026-10-30 → 2026-11-20; four snapshots inside the month (11-02, 11-03,
11-17, 11-20); 22 good pull days (every day 11-01 .. 11-22), then every pull failed
11-23 .. 11-30 (vault jobs table); next good pull 12-03. `--months` marks 2026-11
`[complete]` (22/30 ≥ 2/3, bracketed by Oct and Dec pulls). `run.py flags` ran
cleanly (exit 0, 8 open flags, none for middlesex); nothing HELD.

Distances: 33606 ↔ 33863 Coursey Line 1,374 m. "Parkhill" for 201 Duchess Ave rests on
the neighbours: the file prefixes Parkhill's King St as "PARKHILL KING ST", and Mill,
Prince, Duke, Victoria Sts sit within 220 m. 180 Emily St (NMID) is 22 m from 280
Station St; not placed in a named town in the article. Research
done 2026-12-06.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found.

Identity: `datasets/middlesex.toml` synthesizes the key from number + street + unit +
rounded lon/lat (no stable source id). MUNCODE names the member municipality: SCT
Strathroy-Caradoc, MIDC Middlesex Centre, THC Thames Centre, NMID North Middlesex, SWM
Southwest Middlesex, LB* Lucan Biddulph, AMT Adelaide Metcalfe, NEWB Newbury. London is
not in this layer.

---

## 0. Store-side findings

Net: rows 34,317 → 34,325 (+8); added 8, removed 0. Gross = net (8 added). No splits,
renames, renumbers, status or boundary transitions, no moves; entities checklist empty.

| address | MUNCODE | first snapshot | coords | neighbours (store) |
|---|---|---|---|---|
| 16856 STOREY DRIVE | THC | 11-02 | 43.19991, -81.20729 | Storey has 4 addresses: 16733, 16827, **16856**, 17000; `--near` finds no other street close by |
| 124 EMILY STREET | SCT | 11-03 | 42.95609, -81.62993 | 24 m from 177 Front St W, 52 m 227 Victoria St; Strathroy's Emily St numbers on file: 93, **124**, 127, 128, 131, 132, 135 |
| 24606 AMIENS ROAD | MIDC | 11-17 | 42.99441, -81.53967 | Amiens has 35 addresses (18 SCT, 17 MIDC); new number sits between 24545 and 24630; `--near` finds no other street close by |
| 4168 CRAMPTON DRIVE | THC | 11-17 | 42.94467, -80.94397 | 85 m from 4503 Putnam Rd; between 4159 and 4177 on a 61-address street |
| 201 DUCHESS AVE | NMID | 11-17 | 43.16345, -81.69272 | 65 m 119 Parkhill King St, 137 m 107 Mill St, 140 m 117 Prince St, 207 m 118 Duke St |
| 22766 PRATT SIDING ROAD | SWM | 11-17 | 42.71457, -81.74964 | 24 m 22770, 30 m 22760, 88 m 22767, 90 m 22758 (same street); 223 m 2830 Concession Dr |
| 33606 COURSEY LINE | LBT | 11-20 | 43.16728, -81.41875 | between 33572 and 33641 on a 77-address street; 401 m 6375 Airport Dr |
| 33863 COURSEY LINE | LBT | 11-20 | 43.17921, -81.42308 | between 33822 and 33874; 264 m 5961 William St |

- **201 Duchess Ave is the only Duchess Avenue point in North Middlesex.** The other 30
  Duchess Ave points on file are all LBT (Lucan), numbered 97–160, and sit
  23.6–24.1 km from the new point. The new point's neighbours are Parkhill streets
  (the file writes Parkhill's King St as "PARKHILL KING ST"). FULLADDRES reads
  "201 DUCHESS AVE", FULLSTREET "DUCHESS AVENUE".
  INFERENCE (not printed as fact): 201 would continue Lucan's numbering, so either
  Parkhill has a Duchess Avenue the file has not shown before, or a Lucan point carries
  Parkhill coordinates and municipality. The file does not say which.
- **Emily Street is two streets.** 7 Emily St points in Strathroy (SCT, 93–135) and 15
  in Parkhill (NMID, 180–200). 124 is the Strathroy one.
- **Spelled-out suffixes.** 22766 PRATT SIDING ROAD is spelled out while the street's
  other 37 points read "RD"; 124 EMILY STREET likewise against "ST" next door. In the
  final snapshot 7,725 full addresses end in " RD" and 64 in " ROAD". Not used in the
  article beyond one line, if at all. A format detail, not news.

## 1. 22766 Pratt Siding Road (Southwest Middlesex)

- **FACT**: Southwest Middlesex, *Notice of Public Meeting, Application for Zoning
  By-law Amendment P13-2025*, dated at Glencoe 28 January 2026. Owner Dion Custom
  Carpentry Inc.; location 22760 Pratt Siding Road, hamlet of Pratt Siding; northwest
  corner of Pratt Siding and Concession Road (County Road 14); Part of Lot 8,
  Concession 2; Part 1, RP 34R2244 (Mosa). Purpose: "to rezone the severed lands of
  Consent Application B1-2025 from the 'Hamlet Commercial (HC) Zone' to the 'Hamlet
  Residential (HR) Zone' to permit the construction of a single-detached dwelling",
  and the retained lands to site-specific HC-# to allow a dwelling alongside the
  commercial uses. "This property was subject to Application for Consent B1-2025,
  which was approved by Council on May 20, 2025. The application created an additional
  lot for residential building purposes." Public meeting Wed 18 Feb 2026, 6 pm.
  The key map (County of Middlesex Planning, Dec 2025) shows the severed (yellow)
  strip between 22760 and 22770 on the Pratt Siding Rd frontage.
  https://www.southwestmiddlesex.ca/sites/default/files/2026-01/Notice%20of%20Public%20Meeting%20for%20Zoning%20Amendment%20Application%20P13-2025-%2022760%20Pratt%20Siding%20Road.pdf
  Confidence: high on the notice's contents (read the PDF).
- **INFERENCE**: 22766 is the new lot. Fits the number (between 22760 and 22770) and
  the position (30 m from 22760, 24 m from 22770). The notice gives the new lot no
  number, so the article says "fits", not "is".
- **EMPTY**: whether the by-law passed after the 18 Feb meeting. Search for P13-2025 /
  Dion Custom Carpentry found only the notice.
- Context only, not used: 2024 culvert replacement on Pratt Siding Rd
  (https://southwestmiddlesex.ca/sites/default/files/2024-10/C133%20-%202024%20Culvert%20Replacement%20%28006%29.pdf);
  a vacant-land listing at 21938 Pratt Siding Rd.

## 2. 201 Duchess Ave (North Middlesex / Parkhill)

- **EMPTY**: `"201 Duchess Ave" Parkhill` and `"Duchess Avenue" Parkhill`: nothing.
  Hits were Lucan's Duchess Ave (101 Duchess listed with Saintsbury cross street) and
  London's Duchess Ave. Neither is in this layer at this point.
- Westwood Estates (Saratoga Homes) turned up as a current Parkhill subdivision,
  https://www.rew.ca/developments/10680/westwood-estates-parkhill-north-middlesex-on
  — nothing ties it to Duchess Avenue. Not used.

## 3. Other six

- 124 Emily Street, Strathroy. **EMPTY**: listings for 131 and 132 Emily St only.
- 24606 Amiens Road, Middlesex Centre. **EMPTY**: Middlesex Centre's 2026 consent
  decisions (128 Ontario Ave, 115 Prince St, 13594 Fourteen Mile Rd, 22756 Komoka Rd,
  24538 New Ontario Rd) are none of them on Amiens Road.
- 33606 and 33863 Coursey Line, Lucan Biddulph. **EMPTY** (search returned Lucan,
  Co. Dublin, which is the wrong-place trap).
- 4168 Crampton Drive and 16856 Storey Drive, Thames Centre. **EMPTY**.
