# Research notes — Stratford, 2026-11

Window: net 2026-10-29 -> 2026-11-06 (snapshots 11-05 and 11-06; nothing after the 6th).
30 pull days, 0 failed. Rows 14,887 -> 14,888 (+1): 8 added, 7 removed; gross the same.
No splits, renames, renumbers, status or boundary changes. No open flags for Stratford.

## From the store (lookup.py)

- **Kastner St, 2026-11-05** — the five `0 KASTNER ST` points (on file 10-14 .. 10-29) are
  gone; 6, 12, 18, 24 and 30 Kastner St start on 11-05. 6 Kastner is at (43.39593, -80.98939),
  30 Kastner at (43.39541, -80.98983), 68 m apart: the same line the zeros occupied (October
  notes: same coordinates). The October 16 Kastner St (43.39594, -80.99015, on file 10-14 ..
  10-29) also ends; no 16 Kastner is on file after 11-05. Neighbours already on file: 5, 15,
  19, 23, 29, 35, 36 Kastner (since 2026-08-20). Kastner: 6 out, 5 in.
- **4189 Perth Line 36, 2026-11-05** — new, at (43.39636, -80.99015): same longitude as the
  last 16 Kastner point, 47 m north of it. `--near`: 6 Kastner St 78 m, 0 O'Loane Ave 82 m,
  34-2 Orchard Dr 154 m. The street had 4025-4117 and 4235-4275 before; 4189 fills the numeric gap (physical position of neighbours not checked).
- **Erie St, 2026-11-06** — 976 Erie St ends at (43.34900, -81.00274) and a 976 Erie St
  starts at (43.34866, -81.00306), 46 m south-west, with a new record key: a moved point the
  tracker counts as one out, one in. 940 Erie St appears the same day at (43.34925, -81.00256),
  31 m from the old 976 point. Nearest other streets: 70 Packham Ave (169 m), 15 Crane Ave
  (185 m), 30 Embro Road 113 (260 m). Not the end of Erie St (numbers run to 1266); no
  neighbourhood named. Numerically between 925 (~155 m E) and 945 (~120 m SE).
- **12, 18, 24 Kastner** checked: (43.39581,-80.98949), (43.39566,-80.98962),
  (43.39553,-80.98973), on the 6-30 line. 5 and 15 Kastner ~40 m east; side of street not
  asserted.

So the month's genuinely new numbers are seven: 6, 12, 18, 24, 30 Kastner, 4189 Perth Line
36, 940 Erie. The departures that are not moves: five numberless Kastner points and 16 Kastner.

## From outside the file

- **16 Kastner Street — consents B03-26 to B09-26.** City of Stratford Committee of Adjustment
  notice dated 28 April 2026:
  https://www.stratford.ca/media/1qdg1hsf/b03-26-b09-26-16-kastner-street-final.pdf
  Owner Countryside Developments (2014) Inc.; land legally Plan 44M-93, Block 44. B03-B07
  would "sever five (5) residential lots ... from the eastern portion ... municipally known as
  16 Kastner Street", to "permit the development of five (5) single-detached dwellings" with
  frontage on Kastner Street (frontages 15 to 19.05 m). The retained western land, with 102.9 m
  of frontage on Quinlan Road (Perth Line 36), "would be developed with a four-storey apartment
  building ... and access from Quinlan Road (Perth Line 36)". B08/B09 are servicing easements.
  Zoning at notice date: R5(3)-29 and R1(3). Hearing Wednesday 20 May 2026, 4 p.m.
  Confidence: high (City PDF, read in full).
- **Decision on B03-26..B09-26** — searched; no published decision found. Council calendar
  pages 403 to automated fetches. Not claimed.
- **OPA2-25 / Z06-25** (cited in October's piece) — Engage Stratford page re-read, unchanged:
  https://engagestratford.ca/official-plan-amendment-opa2-25-and-zoning-by-law-amendment-z06-25-16-kastner-street
  Still shows "council consideration 26 Jan 2026" as current stage; no decision.
- **4189 Perth Line 36** — searched; no listing or City record. Record silent. Not claimed to
  be the apartment site; only its position relative to the old 16 Kastner point is stated.
- **940 Erie St, 976 Erie St** — searched; nothing found for either. Record silent.
  (streetsofstratford.ca: Erie Street named for Lake Erie — not used.)

- Flag check: `run.py flags` exit 0, 8 open flags, none for Stratford.
