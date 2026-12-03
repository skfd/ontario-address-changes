# Research notes - City of Burlington, 2026-11

Window 2026-10-28 -> 2026-11-23. Snapshots kept 10, 12, 16, 17, 23 Nov. Rows 60,355 ->
60,361 (+6): 11 added, 5 removed, 4 status changes (Pending -> Active), 3,757 boundary
(ward) changes; no splits, renames or renumbers; gross equals net. 30 pull days, 0 failed.
No open flag for burlington in the month (`run.py flags`, 2026-12-03). Research run
2026-12-03, fanned out to three agents (ward boundaries; Enfield Rd; New St, Powers Common,
Lula Rd). events.burlington.ca (Committee of Adjustment agendas) refused automated fetches
this run and the Burlington Gazette and BurlingtonToday were blocked, so "nothing found"
means nothing *indexed and readable*.

## Store facts the article leans on (sqlite + lookup.py, 2026-12-03)

- **Ward recode.** Snapshot 16 Nov (read 11:09) and snapshot 17 Nov (read 11:04) hold the
  same 60,354 points; 3,757 of them differ, every one in `PROPINFOVALUE_WARD` only:
  4 -> 3: 2,140 (56 streets; Palmer Dr 181, Lansdown Dr 142, Hannibal Rd 138, Centennial Dr
  116, Consort Cres 111; Lester B. Pearson High School, Sir Ernest MacMillan PS);
  1 -> 3: 798 (39 streets; Havendale Blvd 91, Hazelton Blvd 78, Almonte Dr 78, National
  Common 59; Brant Hills Presbyterian Church, Fairchild Park);
  1 -> 2: 458 (23 streets; Augustus Dr 95, Bellview St 45, Lockhart Rd 39, Lakeshore Rd 39,
  Maple Ave 26; Joseph Brant Memorial Hospital, Joseph Brant Museum, Beachway Park x4,
  Mapleview Centre);
  2 -> 1: 360 (11 streets; Treeland St 172, Leighland Rd 66, Coric Ave 26; Leighland Park);
  None -> 1: 1 (the 0000 Enfield Rd point added in September, RSN 106775).
  3,756 ward-to-ward + 1 = 3,757. No row changed into or out of Wards 5 or 6.
- **Ward totals** (28 Oct -> 23 Nov): W1 9,035 -> 8,146; W2 6,729 -> 6,827; W3 8,361 ->
  11,299; W4 12,829 -> 10,688 (2,140 recoded + 3192 New St gone); W5 10,992 and W6 12,379
  unchanged; no ward 30 -> 30 (the old 0000 Enfield gained one, the new 0000 Enfield has none).
- **Oddity.** 4241 Cole Cres (RSN 92668) is in the 1 -> 2 group. The other 66 Cole Cres
  points are Ward 6. It was the only Ward 1 point on the street and is now the only Ward 2.
- **Enfield Rd.** 23 Nov: seven new points, all Property / Active, RSNs 107027-107033: 655,
  659, 667, 681, 685, a second 0000 (no ward) and 649. Each numbered one duplicates a number
  already on file (RSNs 8963-8984, on file since the 11 Jun baseline, still present) and sits
  36-63 m from it (649 38 m, 655 63 m, 659 48 m, 667 52 m, 681 36 m, 685 39 m); the two 0000
  points are 53 m apart. 661 (Secondary Building), 669 (Address) and 689 did not get a second
  point. Neighbours of 655: 0000 King Rd 82 m, 649 Wickens Ave 89 m. Previous max RSN was
  106796 (Fisher Ave, October); 106797-107026 have never been on the file.
- **New St.** 3192 New St (RSN 47173, Active, on file since baseline) last seen 28 Oct, gone
  on the 10 Nov snapshot. Same snapshot: 3186, 3188, 3190 New St (RSNs 106780/106778/106779,
  Pending since 15 Sep) turned Active. 3180 and 3194 are the neighbours still on file.
- **Powers Common.** The single point "4878 POWERS COMMON  UNIT" (RSN 103626, type Address,
  unit type Unit, no unit number, Ward 6, Pending since baseline) turned Active on 12 Nov. It
  is the only Powers Common point on the file.
- **Lula Rd.** 3115, 3117, 3119, 3123 Lula Rd: points moved 5, 1, 4 and 4 m between the
  12 Nov and 16 Nov snapshots; same RSNs (99954, 100036, 100037, 100039). Counted as 4
  retired + 4 added because identity is synthesized from the geometry. Neighbours: 3901
  Koenig Rd 17 m, 3898 Leonardo St 37 m.
- So of the 11 added, 4 are moved Lula points and 7 are second points on Enfield; of the 5
  removed, 4 are the same Lula points and 1 is 3192 New St. No address string is new.
- Pending on file: 185 at 28 Oct, 181 at 23 Nov (4 flipped, none new).

## Findings

### Ward boundaries - By-law 30-2025
- Council enacted By-law 30-2025 on 20 May 2025 after the 2024/25 Council Composition and
  Ward Boundary Review (consultant Watson & Associates, with Dr. Robert J. Williams and
  Dr. Zachary Spicer). Six wards and council size kept. By-law text (live burlington.ca URL
  is 404; Wayback copy read):
  https://web.archive.org/web/20250819232246/https://www.burlington.ca/en/by-laws-and-animal-services/resources/By-laws/By-law-Search/2025-By-laws/030-2025-By-law.pdf
  s.2: boundaries "shall come into force on the day the new Council ... is organized following
  the 2026 municipal election". Confidence: high.
- Effective date: "officially come into effect on the day the new Burlington City Council is
  sworn in (Monday, Nov. 16, 2026)" - https://myvote.burlington.ca/for-voters/new-voting-wards/
  (fetched). Same page lists the four moves: "The community in north Tyandaga will move from
  Ward 1 to Ward 3 / The Leighland community will move from Ward 2 to Ward 1 / The Palmer
  community will move from Ward 4 to Ward 3 / The Maple Beach community will move from Ward 1
  to Ward 2". Confidence: high. **Every source predates 16 Nov**; nothing found confirming
  the inauguration took place that day.
- The four ward pairs in the store match the four in the by-law one to one. No source names
  a street, so the mapping is by ward pair, not by street.
- Mayor's copy of the 22 May 2025 release (fetched; the burlington.ca original is 404):
  https://www.mariannemeedward.ca/latest-news/ward-boundaries-bylaw - six wards retained.
- No appeal: "The appeal period for the by-law expired on July 4, 2025 and no notices of
  appeal were received by the City Clerk." https://www.getinvolvedburlington.ca/boundaryreview
  (fetched). Confidence: high.
- Watson final report, 12 May 2025 (fetched PDF): the 4 -> 3 block is "bounded by Upper
  Middle Road, Walkers Line, Highway 403, and Guelph Line"; Ward 1 aligned to the QEW because
  residents east of it "felt more aligned with the downtown core than with Aldershot".
  https://www.getinvolvedburlington.ca/41319/widgets/172035/documents/152248/download
- Counts of people or addresses moved per area: **not found** in any source. (Agent derived
  population figures by subtracting two Watson tables - own arithmetic, not used.)
- local-news.ca 17 May 2025 (Ward 5 amendment) read only through a summariser - not used.
- Why 4241 Cole Cres carried Ward 1 and now carries Ward 2: **not found**, not searchable.

### Enfield Rd 649-685 - second points
- **Nothing found** explaining the second points: no development application, consent,
  Committee of Adjustment item, site plan or project. Ward 1 "Current Development Projects"
  list (34 titles, fetched, burlington.ca/news-and-notices/ward-1-development-projects/) has
  no Enfield, Wickens or Penny Lane entry.
- Occupants per directory (fetched): 649 Enfield Rd, Filter Solutions
  https://www.yellowpages.ca/bus/Ontario/Burlington/Filter-Solutions/6911878.html ;
  659 Enfield Rd, Aldershot Ignition Ltd
  https://www.yellowpages.ca/bus/Ontario/Burlington/Aldershot-Ignition-Ltd/63690.html .
  Directory may be stale. 667 (Brant Auto Body), 681 (Ruddock Paving): snippet only, not used.
- Branthaven 1097-1135 Gallagher Rd (access "from Gallagher Road and Enfield Road"): snippet
  of a page now 404, ~3 years old, no tie to 649-685 shown. **Not used.**
- CN shunting-yard coverage (Enfield Rd residents, 2023-24): concerns the residential end
  (333 Enfield). **Not used.**
- 0000 Enfield Rd (either point), RSN gap 106797-107026: not searchable, nothing found.

### 3186-3192 New St
- 3188 New St: 2-storey attached/row townhouse, 3+1 bed; page shows "Last Sold Price"
  $1,234,999, no sold date, no builder. https://condos.ca/burlington/3188-new-street-burlington
  (fetched). Confidence: medium that it sold; date unknown.
- July 2026 listing W13550254 (new-construction freehold townhome): snippets only this run,
  every listing URL 403/404/410. September's notes hold the fetched version.
- 3192 New St: old RE/MAX page title only ("investment property"), no date. Not used.
- 3186, 3190; any consent, permit or builder: **not found**.

### 4878 Powers Common
- "4878 Powers Common ... Burlington, ON", "Built by ADI Development Group" - Realm Condos:
  https://thecondobar.com/building/realm-condos (fetched). Confidence: high on identity.
- RENX 19 Feb 2025 (fetched): Realm is "a sold-out project featuring 401 condo units in two
  16-storey buildings joined by a podium", plus 20 townhomes, in Alton Village. Gives no
  street address. https://renx.ca/adi-shifting-focus-from-burlington-condos-to-apartments
- Occupancy / registration date, condominium corporation number: **not found** (snippets
  only: "projected move-in date of December 2025", "completed in 2026").

### Lula Rd 3115-3123
- Established freehold townhouses in Alton (3115 off the market Nov 2022; ovlix.com,
  fetched). Nothing public about any recent work. A 1-5 m point move with unchanged record
  numbers; no cause searched further.
