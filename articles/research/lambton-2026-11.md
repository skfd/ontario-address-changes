# Research notes - County of Lambton, 2026-11

Window 2026-10-29 -> 2026-11-19 (snapshots kept 5, 6, 13, 19 Nov). Net +4 rows
(57,015 -> 57,019): 7 in, 3 out, 2 status flips, 2 date-only edits. No open or held flags.

## What the store shows (verified row by row in data/lambton/lambton.db)

- **Three new numbers on Egremont Road, Township of Warwick** - 8568, 8579, 8631, first on the
  6 Nov snapshot. All three carry `approveddate` 2026-11-05 (14:58, 15:02, 18:06 UTC) and
  `pointtype` "Driveway Entrance", and no `activedate`. They sit among existing numbers
  8519-8673 (8568 between 8547 and 8590; 8579 between 8568 and 8590; 8631 between 8628 and
  8636). Nearest other street per `lookup.py --near 8528`: 6213 Arkona Road, 344 m.
- **Two Egremont points moved and were re-issued, same day (6 Nov)** - 8528 Egremont Rd: old
  point ended 5 Nov, new point 95 m west from 6 Nov; 8643: old point ~110 m south of the
  road, new one 110 m north, at the road line with its neighbours. Both new rows keep the old
  `approveddate`/`activedate` of 2026-02-17 and `pointtype` "Unknown". The store keys these
  as new identities, so they count as 2 "retired" + 2 "new".
- **389 Murray Street, Township of St. Clair (Corunna)** - same pattern on the 5 Nov snapshot:
  point moved 30 m, re-issued with its 2026-02-17 stamps. Third "retirement".
- **206 Hill Street, St. Clair** - `currentstatus` 4 (Active) -> 3 (Retired), 5 Nov snapshot;
  point and everything else unchanged; still on file. 84 m from 389 Murray St (the moved
  point), per `lookup.py --near`.
- **62 Centennial Avenue, Warwick (Watford)** - new on the 19 Nov snapshot, `approveddate`
  2026-11-18, `pointtype` "Parcel Centroid". Nearest: 587 McGregor St 38 m, 606 Scenic Dr
  79 m, 580 Victoria St 114 m.
- **101 Centennial Avenue, Warwick** - `currentstatus` Active -> Retired on the same 19 Nov
  snapshot; still on file. 160 m from 62. Centennial Ave on file now: 61, 62, 101, 139.
- **6330 and 6332 Townsend Line, Lambton Shores** - already Retired (status 3) since at least
  Sept; on the 13 Nov snapshot their `activedate`/`approveddate` were reset to 2026-11-13
  14:24-14:25 UTC. Nothing else changed. These are the brief's 2 "activedate; approveddate"
  edits.

## Searches (all 2026-12-05)

| Entity | Search | Result | Confidence |
|---|---|---|---|
| Egremont Road, Warwick (8568/8579/8631) | `"Egremont Road" Warwick township severance consent 2026`; `Warwick Township Lambton council Egremont Road consent application 2026` | Nothing. Results all Warwick, Bucks County PA / Warwick NY - wrong place. | Record silent |
| 62 Centennial Avenue, Watford | `"62 Centennial Avenue" Watford` | Nothing; results all Watford, Hertfordshire (UK). | Record silent |
| 101 Centennial Avenue, Watford | `"101 Centennial Avenue" Watford Ontario` | Nothing on 101. A search summary attributed "Warwick Township Arena, 61 Centennial Ave" to one of the results but the source page was not identified - **not used**. | Record silent on 101 |
| Centennial Ave / McGregor St area | `Watford Centennial Avenue McGregor Street development 2026 Warwick Township` | Centennial Park playground in Watford being rebuilt as an accessible playground, June 2026: https://sarnianewstoday.ca/sarnia/News/2026/06/03/watfords-centennial-park-playground-closed-for-revitalization - park location relative to 62 not confirmed, so **not linked to the address**. Subdivision proposal at 7757 Confederation Line west of Watford (April 2026): https://petrolialambtonindependent.ca/2026/04/19/more-housing-in-the-works-for-watford/ - a different site. | Not used |
| 206 Hill Street, Corunna | `"206 Hill Street" Corunna` | Nothing on 206; listings for 334 and 338 Hill St only. | Record silent |

### Second round (extended mode, county-aware queries)

| Entity | Search | Result | Confidence |
|---|---|---|---|
| Hill St / Murray St, Corunna | `"Hill Street" Corunna St. Clair Township 206 OR "Murray Street" demolition OR development 2026`; `"St. Clair Medical Centre" "389 Murray" Corunna` | **St. Clair Medical Centre** opened "at the corner of Hill and Murray Streets in Corunna" (ribbon cutting 21 Oct 2025); "The former Murray Street School was demolished in 2022 to make way for the project"; "Construction started in 2023": https://sarnianewstoday.ca/news/2025/10/22/grand-opening-of-st-clair-medical-centre-celebrated (fetched, quotes verified). "Demolition of the former Murray Street School in Corunna is underway"; "two neighbouring houses have already been demolished"; 25,000 sq ft centre "at the corner of Hill and Murray Street": https://cknewstoday.ca/sarnia/news/2022/10/14/site-cleared-new-corunna-medical-centre (fetched, 14 Oct 2022). | High on the centre and the corner |
| 389 Murray / 206-208 Hill as the centre's site | St. Clair Township *The Beacon*, Oct 2022: https://www.stclairtownship.ca/residents/general-information/the-beacon/beacon_202210/ - search excerpt says the medical centre was planned for "389 Murray Street and 206-208 Hill Street", with a parking shortfall and a two-year Temporary Use By-law. **Page 403s automated fetch; not verified, not cited.** A 2016 St. Clair council agenda also has a rezoning item for 389 Murray (denied grow-op). A Birdeye directory lists an unrelated business at 389 Murray St. | Unverified - article says only "share a corner" |
| Corner geometry (store) | Murray St runs N-S (odd numbers west side, lon ~-82.4509); Hill St E-W (even numbers north side, lat ~42.8889). 389 Murray (new point 42.88956, -82.45083), 206 Hill (-82.45141) and 208 Hill (-82.45116) are all on the NW corner. 208 Hill unchanged. | High (store) |
| Centennial Ave, Watford | `"Centennial Avenue" Watford Ontario Warwick Township arena OR park OR building` | 61 Centennial Ave = Watford / Warwick Township Arena, expanded as the East Lambton Community Complex (opened Oct 2021), replacing the former Watford Centennial Hall - from directory/venue listings (e.g. https://badgha.com/Venues/61/, https://watford-on.canada-bd.com/warwick-township-arena); travelsports.com 502, warwicktownship.ca 403. Nothing names 62 or 101. | Not used - says nothing about 62/101 |
| Egremont Road, Warwick | `"Egremont Road" Warwick Township Lambton County Ontario consent severance OR building permit 2026` | Only older zoning amendments (7140 Egremont, 2022; 7023 Egremont, 2023) and generic process pages (https://www.warwicktownship.ca/planning-development/planning, https://www.lambtononline.ca/home/residents/planninganddevelopment/Pages/ConsentSeveranceApplications.aspx). Nothing on 8519-8673. | Record silent |

## Verdict for the article

Lead with Hill and Murray: two edits on the corner where a sourced medical centre opened in
Oct 2025, with the file silent on whether they are connected. Egremont Road second (three
numbers stamped approved 5 Nov, two neighbours' points moved on the same 6 Nov snapshot),
record silent. Watford and Townsend Line as short items. Links: the two news pieces.
