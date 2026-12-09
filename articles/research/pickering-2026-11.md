# Research notes — City of Pickering, 2026-11

Raw findings behind `articles/researched/pickering-2026-11.md`. Notes, not prose.
Window: net 2026-10-16 → 2026-11-27; 2 snapshots inside the month (11-13, 11-27);
30 pull days (11-01 .. 11-30), 0 failed. 2026-10-16 is the store's first snapshot
(baseline, 42,764 rows), so this is Pickering's first article. No open `pickering` flag
in `run.py flags` / `flags.toml` (the only Pickering mention is a reviewed `durham` flag
dated 2026-11-06, verdict technical), so nothing is HELD. Research done 2026-12-08.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found. **FAILED** = fetch refused or missing.

---

## 0. Store-side findings

Rows 42,764 → 42,777 (+13). Brief: added 13, nothing else; gross = net. Snapshot ids:
1 = 10-16 (baseline), 42 = 11-27 (last non-skipped id in the month).

**The 13 new records carry PIC_ID P_425453 … P_425465, an unbroken run** — the 13
highest P_ ids on file (P_425450–452 were already there at baseline).

**12 of 13 are an "A" beside an existing number, tagged `UNITTYPE: ADU` in the file.**
Every base number has been on file since 10-16 and is still there (no split, no
retirement). Distance A → base from store coordinates:

| address | snapshot | file's DATE_ADDED | A → base |
|---|---|---|---|
| 2885A Altona Rd | 11-13 | 10/26/2026 | 29.8 m |
| 609A Amberwood Cres | 11-13 | 11/05/2026 | 6.8 m |
| 533A Braeburn Cres | 11-13 | 10/26/2026 | 6.0 m |
| 948A Cecylia Crt | 11-13 | "2026" | 7.9 m |
| 1510A Elmsley Dr | 11-13 | 10/27/2026 | 5.8 m |
| 1002A Mountcastle Cres | 11-13 | "2026" | 8.4 m |
| 1451A Mourning Dove Lane | 11-13 | 11/12/2026 | 6.9 m |
| 1913A Rosebank Rd | 11-13 | 11/09/2026 | 6.0 m |
| 2862A Shortreed Gdns | 11-13 | 11/12/2026 | 7.5 m |
| 904A Duncannon Dr | 11-27 | 11/18/2026 | 10.3 m |
| 1059A Maury Cres | 11-27 | 11/18/2026 | 5.6 m |
| 791A Oliva St | 11-27 | 11/18/2026 | 7.5 m |

- Two rows' DATE_ADDED read just "2026". Dates are the file's own field, not the tracker's.
- 2885A Altona is the outlier at ~30 m; the file says nothing more. No cause offered.

**Whole-file context (queries on snapshot 42, row counts, same basis as 42,777):**
- `UNITTYPE` counts: none 33,064; Unit 8,376; **ADU 1,235**; dock 56; PH 25; AAP 21.
- Rows whose number ends in A: 1,281; of those, 1,212 tagged ADU.
- 1,235 / 42,777 ≈ one record in 35.

**The 13th: 1515 Sandy Beach Rd (P_425454, DATE_ADDED 10/21/2026, snapshot 11-13).**
No UNITTYPE. Both labels (LABEL2, LOOKUP2) read "1515 Sandy Beach Rd", but the street
field is `STREET: Bayly`, `STREETTYPE: St`, and LOOKUP1 reads "1515 Bayly". No
"1515 Bayly St" on file. Nearest addresses (`lookup.py --near` + store query):
1523 Bayly St 47 m, 940 Reytan Blvd 88 m, 1477 and 1525 Bayly St 88 m,
1503 Sandy Beach Rd 96 m (filed under STREET "Sandy Beach"). Only 26 active records
have a street field that doesn't appear in their label (most are Tom Thompson Crt vs
STREET "Tom Thomson"), so this disagreement is rare. INFERENCE (not printed as fact):
a point near the Bayly / Sandy Beach corner filed under one street and labelled with
the other.

## 1. Outside record

- **ADU registration — FACT.** "Registration of additional dwelling units is mandatory
  under City of Pickering Municipal By-law 8040/23." ADUs include basement apartments,
  tiny homes, coach houses; registered with Building Services and Fire Services.
  https://www.pickering.ca/en/city-hall/additional-dwelling-units.aspx
- **Who assigns numbers — FACT.** "The civic number is assigned by the City of
  Pickering, City Development Department", under By-law 7686/19 and a standard
  operating procedure.
  https://www.pickering.ca/property-roads-safety/parking-roads-and-driveways/municipal-addressing/
- **What an "A" suffix means / at which step an ADU gets an address — EMPTY.** Neither
  page above mentions suffixes or ADU addressing. Searched for By-law 7686/19 text and an
  ADU suffix convention: nothing found. The by-law PDF itself not found in results.
  Whether these 12 are registered units: the file doesn't say, nothing public checked.
- **The 12 individual addresses — not searched one by one.** House-level search of
  private homes is out of scope (and would add nothing citable about why).
- **1515 Sandy Beach Rd — EMPTY for the address itself.** Search found only commercial
  listings for an industrial building at "1503-1519 Sandy Beach Rd" (LoopNet
  https://www.loopnet.ca/Listing/1503-1519-Sandy-Beach-Rd-Pickering-ON/38319534), which
  does not confirm 1515 is part of it; listing not fetched. Not used in the article.
