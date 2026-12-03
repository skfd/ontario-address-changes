# Research notes - City of Cornwall, 2026-11

Window 2026-10-27 -> 2026-11-27. Snapshots kept 26 and 27 Nov. Net +1 (3 added, 2 removed),
no splits in the brief, 1 location move, 18 other edits (all POSTAL). Gross equals net. No
open flags for cornwall. 30 pull days, none failed. Research run 2026-12-03.

## Store facts the article leans on (verified with lookup.py / sqlite, 2026-12-03)

- **Ruby Dr postal codes, 27 Nov.** The brief's 18 POSTAL edits are all on Ruby Dr, and
  every one is a blank becoming a code: 193, 197 -> K6H 0J8; 201, 205, 209, 213, 217, 221,
  A-221, 223, A-223 -> K6H 0H2; 210, 212, 216, 220, A-220, 222, A-222 -> K6H 0J9. Nothing
  else on those rows changed and none moved. With the two new units (below) all 20 Ruby Dr
  addresses now carry a code: 9 on 0H2, 9 on 0J9, 2 on 0J8. 193 Ruby arrived 21 Jul; the
  other 17 are on file since the 11 Jun baseline, so most went 5.5 months without a code.
- **Postal format.** The Ruby codes are written with a space (`K6H 0J9`). City-wide at
  27 Nov only 89 of 20,708 rows have a spaced code: Portland 59, Ruby 20, Caroline 7,
  Pine 3. Woodland Dr next door is unspaced (`K6H0J8`, `K6H0K1`). Not used in the article
  beyond a clause.
- **Still without a code at 27 Nov:** 5 rows (1700 Industrial Park Dr, 2801 Montreal Rd,
  489 Pacific Av, 3130 and 3132 Leger Av). Another 17 hold a stub (`K6H`, `K6J`, `K0C`,
  `NA`). Not used.
- **A - 210 and A - 212 Ruby Dr, 27 Nov.** AddressIDs 24441, 24442, ADD_TYPE UNIT,
  FLOOR -1, POLY_ID 17059, the polygon 210 and 212 (24079, 24080, FLOOR 1) share. The unit
  points sit 4-5 m from their base points. The bases stay, unmoved. The brief does not count
  these as splits. Ruby Dr now has 6 lettered units, all FLOOR -1: A-210, A-212, A-220,
  A-221, A-222, A-223 (the last four on file since baseline). 79 m from 189 Woodland Dr,
  86 m from 216 Bellwood Dr.
- **3500 Vincent Massey Dr, 26 Nov.** AddressID 24440, new, POLY_ID 0, no FLOOR, postal
  K0C1P0 (a code 45 rows in the file share). The westernmost point in the file, about 150 m
  west of 3400 Vincent Massey Dr (AddressID 551, on file since baseline, POLY_ID 15197),
  until then the westernmost. `--near` finds no other street's address around either.
  Numbers at or above 3200 on the street: 3201, 3205, 3260, 3400, 3500. **No 3300 on file.**
  Only two rows city-wide have POLY_ID 0 at 27 Nov.
- **60 / 62 / 64 Marlborough St S, 27 Nov.** All three on POLY_ID 4459, postal K6H3Z5, on
  file since baseline, AddressIDs 7746 (60), 7747 (62), 7745 (64): an unbroken run. 62 and
  64 left; 60 kept its AddressID and moved 8 m east. No units were added and nothing else
  arrived on the polygon. 66 (polygon 4458) stays. 21 m from 3 William St, 33 m from
  10 Race St. Same fold shape as October's Baldwin/Second corner, minus the units.
- Total on file 20,707 -> 20,708. Unchanged through the 3 Dec read.

## Web searches

| Entity | Found | URL | Confidence |
|---|---|---|---|
| 210 Ruby Dr | MLS X12903344, status Expired: "House to Be Built!", "semi-detached bungalow" in "the desirable Bellwood subdivision", basement "fully finished" with "2 beds + 1 bath", "ideal for extended family living", Tarion-registered builder (unnamed). Postal K6H0J9, matching the file. **No mention of a second unit, separate entrance or separate civic address.** No date, price hidden | https://www.exprealty.ca/cornwall-on-real-estate/210-ruby-dr | medium: page read; undated |
| 210 Ruby Dr | other copies of the same listing; prices $485,000 and $525,000 in search snippets | teamrealty.ca (403), suttonottawa.ca (404), centralrealty.ca (404), remax.ca (empty), homesforsalelondon.ca ("no longer available") | snippet only; prices not used |
| 212 Ruby Dr | nothing under this number | - | silent |
| 221 / 221A Ruby Dr | MLS X12634406, Off-Market, last list price $740,000: "Investor-Friendly Semi-Detached Duplex", "House Under Construction", "Lower Level Basement has Separate entrance, large windows and identical floor plan as Main unit", "Both units will have Separate Civic Address, Separate Utility Meters and bills". Page gives K6H 0J9; **the file gives 221 and A - 221 K6H 0H2** | https://filipesells.ca/property/221-221a-ruby-drive-cornwall/ | medium: page read; a different lot from 210/212, and its Unit A predates November |
| 221 / 221A Ruby Dr | "Sold For $676,000" in a snippet (AI summary on an aggregator) | wahi.com, dwelly.ca | snippet only; not used |
| 220 / 220A Ruby Dr | "Apartment In Basement, Separate Entrance", under construction, $740,000 | houseful.ca, suttonottawa.ca (404) | snippet only; not used |
| 201, 209, 216 Ruby Dr | new-build listings; snippet postal codes 0J8 (201), 0H2 (209), 0J9 (216). File says 0H2, 0H2, 0J9, so 201 disagrees | royallepage.ca, suttonottawa.ca, property.ca | snippet only; not used |
| "Ruby Drive" | Lot 15, 18333 Ruby Drive, Sapphire Woods | remax.ca, houseful.ca | **wrong municipality** (South Glengarry); discarded |
| Ruby Dr postal codes | nothing on when or why the codes were assigned or entered | - | silent |
| 3500 Vincent Massey Dr | nothing under this number | - | silent |
| 3400 Vincent Massey Dr | nothing under this number | - | silent |
| 3300 Vincent Massey Dr | Notice dated 1 Apr 2026, files OPA No. 9 and Z-02-26: re-designate from Employment Area and Open Space to Urban Residential and rezone "to permit the construction of one (1) new single-family dwelling at 3300 Vincent Massey Drive". Legal: Plan 293 Pt Blks B and C, RP 52R8722 Parts 9-13, 15, 16. Public meeting 21 Apr 2026. No location text, applicant unnamed, no decision found | https://www.cornwall.ca/en/news/posts/notice-of-applications-and-notice-of-a-public-meeting-concerning-a-proposed-official-plan-amendment-and-zoning-by-law-amendment-opa-no-9-z-02-26/ | high for what the notice says (page read). A different number, not on the file; nothing ties it to 3500 |
| 60 / 62 / 64 Marlborough St S | nothing under any of the three numbers, no demolition or listing | - | silent |
| 42-46 Marlborough St S | listings; on the City's heritage list as a c. 1880 "Boomtown Front House" | c21.ca, rew.ca | different lot; not used |

Nothing public says why any address changed in November. The listings describe buildings on
Ruby Dr, not the file's edits, and their postal codes do not all agree with the file's.
"Eamers Corners" again appears only in listing URLs; streets are placed by the store's
neighbours.
