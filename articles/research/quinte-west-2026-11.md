# Research notes — City of Quinte West, 2026-11

Raw findings behind `articles/researched/quinte-west-2026-11.md`. Notes, not prose.
Window researched: net 2026-10-27 → 2026-11-27; five snapshots kept inside the month
(11-04, 11-12, 11-14, 11-23, 11-27); 30 pull days (11-01 .. 11-30), 0 failed.
Research done 2026-12-08.

Conventions: **FACT** = the linked page says it (fetched directly). **INFERENCE** = a
reading, not the source's. **SNIPPET** = seen only in a search-engine summary; the page
itself could not be fetched — do not print. **EMPTY** = searched, nothing found.

Source caveat (unchanged): the layer has no stable row id, so `datasets/quinte-west.toml`
synthesizes identity from number + street + unit + 5 dp geometry. A point moved more than
~1 m, or a renumbered point, mints a new key and shows as retired + added.

---

## 0. Store-side findings

Net 10-27 → 11-27: rows 20,325 → 20,331 (+6); added 14, removed 8; one significant
(Full Address) edit; three splits. Gross identical (14 / 8 / 1). No renames,
renumberings (as classed), status, boundary or place events. No open flags for
quinte-west in `run.py flags`; no HELD events. October for comparison: +10.

Days: 11-04 +1/−1; 11-12 +3/−1; 11-14 +1/−2; 11-23 +9/−4; 11-27 one edit.

**12 Wolfe Street, Frankford ward (11-23).** On file since 06-10 as units A, B, C only —
no plain 12 ever on file (brief: parent `none`). A and B end 11-14; A - 1, A - 2, B - 1,
B - 2 begin 11-23, unit_type `Apartment`. A - 1 sits exactly on old A's point, B - 1
exactly on old B's; A - 2 and B - 2 within ~5 m. Unit C untouched (no unit_type).
Net on the street +2. `--near 12 WOLFE STREET`: 206 South Trent St 27 m, 117 Centre St
30 m, 51 Sidney Rd 116 m.

**19 and 61 Kidd Avenue, Trenton ward (11-23).** Plain 19 and plain 61 on file 06-10 ..
11-14; units 1 and 2 (unit_type `Apartment`) begin 11-23 for each. Unit 1 on the old
point exactly; unit 2 ~3–5 m west. Parent retired. Net on the street +2. Rest of Kidd
Ave (3–62) unchanged since 06-10. `--near 19 KIDD AVENUE`: 14 Hollandale Ave 48 m,
12 Somerset St 129 m, 277 Sidney St 140 m.

**89 Carmel Road, Sidney ward (11-23).** Plain 89 on file since 06-10 and stays; a new
unit B (unit_type `Apartment`) begins 11-23 ~13 m from it. No unit A on file.
`--near` finds no address on another street within range.

**102 → 106 McMaster Road, Murray ward.** 102 arrived 10-07 (in October's article as a
new single number), on file to 11-04; 106 begins 11-12 ~39 m west (lon −77.61008 →
−77.61057). Not classed as a renumber (different point → different key). Net effect:
one address, number and point changed a month after it arrived.

**566 Airport Road → numberless "AIRPORT ROAD", Sidney ward.** 566 on file 06-10 ..
11-12; on 11-14 a point with street but no number begins at identical coordinates
(44.24851, −77.53032). A second numberless Airport Road point has been on file since
06-10.

**865 Frankford-Stirling Road, Sidney (11-12).** New single number. Nearest other
address 33 Richardson Point Lane, 261 m.

**180 Golf Course Road (11-12).** New; arrived with no ward, ward `Sidney` filled 11-14
at the same point (a row version, not a second address).

**43 Patrick Drive, Frankford (11-04).** A second point for 43 arrives ~31 m from the
one on file since 06-10. Both remain. `--near`: March St 95 m, 20 Brittany Lane 163 m.

**33 Cedarwood Street, Frankford (11-04).** The file held two points for 33 since 06-10,
~12 m apart; one left (last seen 10-27). The other remains. Not an address leaving.

**Pine Point (11-14).** A point with address text "Pine Point", no number, no street,
ward "Prince Edward" — the only point in the file with that ward label (October notes:
"one point labelled Prince Edward (not investigated)"). On file 06-10 .. 11-12. At
44.10783, −77.49249, ~1.5 km south of 28/38 Ghent Drive.

**38 → "28" Ghent Drive, Sidney (11-27).** The file held two points for 38 Ghent Drive,
~34 m apart, since 06-10. On 11-27 one of them changed its full-address text to
"28 GHENT DRIVE" while its number field still reads 38; same point, same key. The other
38 is unchanged. `--near 28 GHENT DRIVE`: 19 Highside Rd 70 m, 32 Dorthy Dr 92 m.

**Net +6 reconciled:** Wolfe +2, Kidd +2, Carmel B +1, 865 Frankford-Stirling +1,
180 Golf Course +1, second 43 Patrick point +1, second 33 Cedarwood point −1, Pine
Point −1. Zero-sum swaps: 102 → 106 McMaster, 566 → numberless Airport Rd, and the six
units replacing Wolfe A/B and plain Kidd 19/61 are inside the +2s above.
New street numbers in the month: two (865 Frankford-Stirling, 180 Golf Course), plus
106 McMaster in place of 102.

---

## 1. Web

- **12 Wolfe Street, Frankford — EMPTY.** No listing, permit or planning item for 12
  Wolfe. Search returned other Wolfe Streets (Penetanguishene, St Thomas, Peterborough)
  and 71 Wolfe St in Frankford Ward (zolo). Nothing on the units.
- **19 and 61 Kidd Avenue — EMPTY.**
  - SNIPPET: a wahi.com listing page for 61 Kidd Ave (detached, four bedrooms, asking
    $349,900), date unclear: https://wahi.com/ca/en/real-estate/on/hastings/quinte-west/61-kidd-ave-quinte-west-k8v2c6-ontario-canada
    Not fetched; says nothing about a second unit — do not print.
  - SNIPPET: 268 Byron St listing, a lot at Sidney St and Kidd Ave "draft plan approved
    for 8 detached homes" — unrelated to 19/61, not fetched — do not print.
  - Quinte West's building-permit page for new homes and additions
    (https://quintewest.ca/building-renovating/building-permits/new-homes-additions)
    came up but, per the search summary, says nothing about additional residential
    units. Not used.
  - Nothing found for 19 Kidd at all.
- **89 Carmel Road — EMPTY.** No result for the address.
- **Pine Point — EMPTY on the point.** SNIPPET: a Quinte Conservation core-areas PDF
  lists a "Pine Point" and "Pine Point Wetland" among Bay of Quinte features
  (https://www.quinteconservation.ca/media/44mbu0cz/biogeography_coreareas_qc_20241219.pdf);
  map label list, location not confirmable — do not print. Nothing on why the point had
  a "Prince Edward" ward or why it left.
- **McMaster Rd, Airport Rd, Frankford-Stirling Rd, Golf Course Rd, Patrick Dr,
  Cedarwood St, Ghent Dr — not searched beyond the above;** rural single numbers and
  duplicate-point housekeeping, no expectation of a public record.
