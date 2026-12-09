# Research notes - City of Niagara Falls, 2026-11

Window 2026-10-24 -> 2026-11-28 (snapshots 11, 19, 24 and 28 Nov). Net 10 added, 12 removed,
rows 35,694 -> 35,692. Gross equals net. 30 pull days, 0 failed. No open flag for
niagara-falls-city in November (`python run.py flags`, 2026-12-07).

The layer has no stable row id (OBJECTID is rebuilt nightly). The tracker's synthetic key
is built from number, street and parcel id (`pID`), and the Ferguson rows show it also
re-keys a point that moves with its address unchanged. A changed street or a moved point
therefore reads as one retirement and one addition. Every one of the month's 22
changed rows pairs up by `pID`, so no parcel came onto or left the file. What changed was
the address on five parcels, a three-into-one merge on McLeod Rd, one corner lot switching
streets, and three points that moved.

## What the store says (direct queries on data/niagara-falls-city/niagara-falls-city.db, lookup.py --near)

- **Upper's Ln leaves the file (11 Nov).** All five rows on the street were last seen
  24 Oct. On 11 Nov the same five `pID`s reappear on other streets:
  - pID 4607: 10033 Upper's Ln -> **5100 Thorold Townline Rd**, 157 m away. Thorold Townline's
    numbers on file run 2800-7972; 5100 sits between 4832 and 5872.
  - pID 4608: 10200 Upper's Ln -> unnumbered Thorold Townline Rd point, 75 m.
  - pID 4609: 10006 Upper's Ln -> unnumbered Thorold Townline Rd point, 71 m.
  - pID 157886: unnumbered Upper's Ln point -> unnumbered Beechwood Rd point, same coordinates.
  - pID 235978: 9764 Upper's Ln -> unnumbered Beechwood Rd point, 113 m.
  Four numbers go out and only one number comes in. No UPPER'S LN row is active after 24 Oct.
  The Niagara Region layer (data/niagara-falls) has no Upper's Ln row at all.
- **6645, 6655, 6665 McLeod Rd -> 6653 McLeod Rd.** The three were last seen 11 Nov, and on
  19 Nov 6653 arrives, 4.5 m from 6655's point and 19 m and 16 m from 6645 and 6665. It
  carries 6655's pID (23750). Before the change the three had pIDs 23751, 23750 and 23749.
  Nearest other streets: 7269 Merritt Av 98 m, 7202 Adams Av 105 m.
- **4719 Sixth Av -> 5228 Huron St.** 4719 Sixth was last seen 19 Nov. 5228 Huron St
  arrives 24 Nov, 11 m away, on the same pID 18011. Its nearest neighbour is 4727 Sixth Av
  at 17 m.
- **4473, 4475, 4479 Ferguson St moved.** On 28 Nov all three points (pID 1592) moved about
  18 m north, and their addresses are unchanged. They count as 3 added and 3 removed. After
  the month: 4475 is gone from 3 Dec, and 4473 and 4479 return to near their old spots
  (snapshots 47-48, 50). That is December's business.

## Outside record

- **McLeod Rd site: zoning application AM-2025-004.**
  https://webpublic.niagarafalls.ca/Planning/Details/232 - "6665 McLeod Rd, 6655 McLeod Rd,
  6645 McLeod Rd, (AM-2025-004)", Zoning By-law Amendment, "to facilitate the development of
  42 stacked townhouse dwelling units with 47 parking spaces", 105 units/ha, no OPA needed.
  The page lists an open house notice (9 Apr 2025) and a public meeting notice (27 May 2025).
  It shows no decision or by-law number, and it does not mention 6653. Confidence: high that
  the application exists. Its outcome and the reason for 6653 are not on record.
  - Planning justification report (Feb 2025, NPG for McLeod Development Inc.) and a Committee
    of Adjustment notice for a shared-driveway easement covering a "42-unit stacked
    townhouse development", which includes 6633 McLeod. Both were seen only as search
    snippets, so they are not cited.
  - A SkyriseCities forum thread names an 8-storey "One Urban" project at 6645 McLeod. It is
    undated, conflicts with the city's file, and is not used.
- **Upper's Lane: proposed Upper's Quarry (Walker Aggregates).**
  https://letstalk.niagarafalls.ca/uppers-quarry - the amendments apply to lands "on either
  side of the Uppers Lane Right of Way". Access is "proposed to be restricted to Thorold
  Townline Road". A 2015 application "facilitated moving a church within the subject lands to
  the corner of Uppers Lane and Beechwood Road". The OLT case management conference was
  25 Feb 2025, and the OLT step is "To be determined". "No decisions have been made by City or
  Regional Council." The page has no update date.
  https://walkerind.com/walker-uppers-project-appeal/ - Walker appealed to the OLT
  (release 21 Aug 2024). The city received the appeal of non-decision on 14 Aug 2024 (per
  letstalk).
  Searches for a closure, stopping-up or renaming by-law for Upper's Lane found nothing.
  Searches for an OLT decision found nothing after Feb 2025. **Silent:** nothing public ties
  the re-addressing to the quarry. Confidence: the quarry context is certain, the link is
  not established.
  - Not claimed: whether the Beechwood Rd point at the old Upper's Ln coordinates is the church.
- **4719 Sixth Av / 5228 Huron St:** searches found only listing-aggregator pages for
  4719 Sixth Avenue and nothing for 5228 Huron St. The city's property-listing pages
  (`/services/property-listing/<pID>-<slug>.prop`) return 404. **Silent.**
- **Ferguson St:** not searched. It is a point move with no change of address.
