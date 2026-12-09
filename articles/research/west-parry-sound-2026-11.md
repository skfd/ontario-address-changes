# Research notes — West Parry Sound, 2026-11

Window 2026-10-30 -> 2026-11-20 (4 snapshots: 5, 11, 18, 20 Nov). Net: +5 added, 0 retired,
3 records edited (gross 4 edits). 21,739 -> 21,744 rows. No open or held flags.

The entities checklist (`--format entities`) was empty: no new streets, no street with 3+
changes, no splits or renames. The searchable things came from the records themselves,
whose `extra_data` field carries the GIS editor's own note on each change.

## From the store (verified with lookup.py)

| Record | What the file shows | Note in `extra_data` |
|---|---|---|
| 36 Smith Crescent -> 39 Parry Sound Drive, Town of Parry Sound | same identity key {9858BB96…}, same point (45.36752, -80.04337), same parcel 493205000401300; number and street changed on the **20 Nov** snapshot | "was orig 36 Smith Crescent" |
| 39 Parry Sound Drive (the other one) | on file since tracking began (2026-10-16), parcel 493205000502835, **159 m** south | "Town of Parry Sound -Bulk Water Filling Station" |
| 786 Highway 520, Whitestone | new **11 Nov** | "new addr assigned pm261111" |
| 7925 Kashegaba Lake, Whitestone | new **11 Nov**; the lake is the "street" (water-access numbering) | "new addr assigned, pm261111" |
| 29 Red Gate Lane, Whitestone | new **11 Nov**; nearest points 28677 Wah-Wash-Kesh Lake (205 m), 21 Dorets Island (240 m) | "new addr assigned pm261111" |
| 97 Carling Bay Road East, Carling | new **18 Nov** | "new addr assigned wl261118" |
| 99 Carling Bay Road East, Carling | new **18 Nov**, 30 m from 97, own parcel 493600000101841; 101 Carling Bay Rd E is 41 m west on another parcel | "addr point was missing, added wl261118" |
| 19 Mountain Basin Drive, McDougall | parcel id changed 493101000424346 -> …344 on **5 Nov**; note added **11 Nov** | "orig linked to 493101000424346" |
| 13 Rose Point Road, Seguin | parcel id changed 490303000703803 -> …805 on **18 Nov** | "orig linked to 490303000703803" |

Gross 4 vs net 3: 19 Mountain Basin Drive was edited twice (parcel, then note).

## From the outside record

- **36 Smith Crescent: YMCA gift.** YMCA of Simcoe/Muskoka release, 22 Sep 2025: as part of
  the Tamarack North Centre operating agreement, the YMCA "will gift the Municipal Service
  Board with their vacant property on Smith Crescent", and proceeds from "the Board's sale of
  the Smith Crescent property" go to the Tamarack North Centre (44 Joseph St).
  https://www.ymcaofsimcoemuskoka.ca/?p=7893 — confidence high on the gift. The release gives
  no civic number; the link to *36* comes from the Town notice below, which names the Board.
- **WPSRCC = West Parry Sound Recreation and Cultural Centre** joint municipal services board
  (agreement): https://www.parrysound.ca/media/h4kduyag/wps-recreation-cultural-ctr-joint-msb-agmt-executed-copy.pdf
- **Listing.** MLS X12546786, 36 Smith Crescent: 14.57 acres, frontage on both Smith
  Crescent and Parry Sound Drive, about 10,000 sq ft building, zoned Open Space, listed at
  $1 for a bid process with offers after 14 Dec 2025. https://nrcrealty.ca/?p=716542 and
  ?p=716602 — seen via search snippets only; both 404 on direct fetch (2026-12-09).
  **Not used in the article**: no live page to link.
- **Planning file OPA 8 / Z26-01.** Town notice posted 8 Jan 2026, titled "36 Smith
  Crescent (WPSRCC Joint Service Board)": the 20 Jan meeting was "deferred at the applicant's
  request pending potential changes to the applications".
  https://www.parrysound.ca/news/posts/deffered-notice-of-public-meeting-opa-8-z26-01-36-smith-crescent-wpsrcc-joint-service-board/
  Re-noticed 6 Feb 2026 for **2745464 Ontario Inc.**, public meeting 3 Mar 2026: Open Space
  to Highway Commercial (C3) in part, Rural Residential (RR) in part, Environmental
  Protection in part, low-effluent uses only until full municipal services arrive. Lands:
  Part of Lot 29, Concession 4, former Township of McDougall.
  https://www.parrysound.ca/news/posts/notice-of-complete-application-public-meeting-opa-8-z26-01-36-smith-crescent/
  and the PDF https://www.parrysound.ca/media/tchn02z0/opa-8-and-z26-01-36-smith-cr-opa-and-za-notice-of-complete-application-and-public-hearing.pdf
  — high.
- **No decision found.** No notice of passing for OPA 8 / Z26-01 turned up (searched the
  Town news page by title). Nothing public found on the re-addressing to Parry Sound Drive,
  or on why its new number repeats the filling station's 39.
- **99 Carling Bay Road East.** Listed together with 101 as "101 & 99 Carling Bay Road E":
  a home "complete with the added value of a separately deeded vacant lot", near Carling
  Bay Marina. https://www.keyhomes.ca/property/ontario/carling/30060279 — seen via search
  snippet only; the page is 410 Gone (2026-12-09), and the wahi copy redirects to another
  brokerage. **Not used in the article.**
- **97 Carling Bay Road East.** Search found nothing.
- **786 Highway 520, 29 Red Gate Lane.** Search found nothing on either address or on Red
  Gate Lane. Silent.
- **7925 Kashegaba Lake.** Nothing on the address. The lake is in Burton Township,
  Municipality of Whitestone (lake fact sheet:
  https://bracebridgerealty.ca/Lakes/Fact_Sheets/Kashegaba_Lake.pdf). Not used in the article.
- **Wahwashkesh Lake** (near Red Gate Lane): largest lake in Parry Sound District,
  https://en.wikipedia.org/wiki/Wahwashkesh_Lake — not used.
- **Mountain Basin Drive, Rose Point Road parcel re-links.** Not searched beyond the
  file; bookkeeping, not news.

## Wrong-city check

Smith Crescent and Parry Sound Drive: all sources say Parry Sound, P2A. Carling Bay Road
East: Carling, P0G 1G0. "99 Bayview Drive, Carling" results set aside (different street).
