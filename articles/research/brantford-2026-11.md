# Research notes - City of Brantford, 2026-11

Window 2026-10-29 -> 2026-11-26 (snapshots 17, 19, 24 and 26 Nov). Net 23 added, 21 removed,
rows 38,998 -> 39,000. Gross equals net. 30 pull days, 0 failed. No open flag for brantford
in November (`python run.py flags`, 2026-12-03).

## What the store says (verified by direct queries on data/brantford/brantford.db and lookup.py --near)

- 20 of the 23 "added" and 20 of the 21 "removed" are the same address with identical props
  (FULLADDRESS, POSTALCODE, STREETNAME, STREETNUM, STREETNUMIN, STREETTYPE) and only the point
  moved. Brantford has no stable row id; the tracker's synthetic key includes the position,
  so a moved point reads as one retirement and one addition. All 20 had been on file since
  tracking began (snapshot 1, 2026-06-11).
  - 17 Nov, 19 points:
    - Powell Rd 213, 215, 217, 219, 221, 223, 225, 229, 231, 233: 1.4-5.1 m. Ten of the
      eleven odd numbers from 213 to 233; 227 did not move.
    - Thomas Ave 177, 179, 181, 183: 1.4-2.7 m.
    - Marlborough St 5 (8.0 m), 15 (3.3 m), 31 (21.3 m).
    - 45 King George Rd: 11.2 m.
    - **66 Mohawk St: 127.9 m**, from (43.12903, -80.24736) to (43.12946, -80.24882). The
      largest move of the month. Old point's nearest active addresses: 95 and 93 Mohawk St
      (71, 72 m), 1 Mintern Ave (80 m). New point's nearest: 69, 71, 65 Mohawk St (50-54 m);
      nearest on other streets 107 Emilie St (82 m), 9 Bishop St (83 m). 66 is the only even
      number on Mohawk St between 41 and 95.
  - 24 Nov, 1 point: 71 Albemarle St, 7.4 m.
- Genuinely new (3), each a plain number where only unit or letter rows were on file:
  - **65 Mary St** (19 Nov), postal N3S 3B3. Units 1-65 to 6-65 Mary St on file since
    11 June; no plain 65 until now. Its point is 6 m from the point for 6-73 Murray St.
  - **73 Murray St** (19 Nov), postal N3S 5N8. Units 1-73 to 9-73 Murray St and 73A, 73B
    Murray St on file since 11 June; no plain 73 until now. Nearest other streets: 24 Sarah
    St (33 m), 4-65 Mary St (35 m).
  - **335 West St** (26 Nov), postal N3R 3V8. 335A, 335B, 335C, 335D West St on file since
    11 June; no plain 335 until now. Nearest other street: 4A Harris Ave (32 m).
  - None of the unit or letter rows changed. The brief counts no splits, correctly.
- Genuinely retired (1): **53 Albemarle St** (24 Nov), postal N3S 4N8, on file since 11 June.
  Its point sat 18 m from 65 Albemarle St's and 20 m from 43 Rowanwood Ave's. The file has no
  55-63 on that side: the odd numbers ran 47, 53, 65. Still absent on 26 Nov.

## Outside the file

- **66 Mohawk St** - the Cockshutt Plow Company site.
  - Canadian Register of Historic Places, "Cockshutt Plow Company", other name "66 Mohawk
    Street", listed 2010-02-12: "on the north side of Mohawk Street, west of Emilie Street";
    office building constructed 1903; designated by the City under Part IV of the Ontario
    Heritage Act, By-law 135-2002, recognized 2002-07-15. The entry describes the office and
    time office as standing and a warehouse behind as partially demolished - a 2010
    description, not today's.
    https://historicplaces.ca/en/rep-reg/place-lieu.aspx?id=15694
    Confidence: high for name, address, by-law and date. The page's only coordinates are a
    "nearby places" search centre, not the site - not used.
  - National Trust for Canada, "Cockshutt Office and Timekeeper's Building", Top 10
    Endangered Places List 2011, status "Partially Lost": City-owned since 2005; "In April
    2012, councilors voted to demolish the buildings" retaining "heritage elements as well
    as the façade of the Timekeeper's Building"; "The buildings were torn down shortly
    thereafter."
    https://nationaltrustcanada.ca/nt-endangered-places/cockshutt-office-and-timekeepers-building
    Confidence: high for what the page says; it stops in 2012.
  - Wikipedia "Cockshutt Plow Company" gives headquarters 66 Mohawk Street; says White
    stopped Brantford production in 1962. Not used beyond confirming the address.
  - Ontario Heritage Trust file (heritagetrust.on.ca/oha/details/file?id=1147) is a scanned
    PDF with no text layer - not read.
  - Silent: what stands at 66 Mohawk St today, and why the point moved on 17 Nov. Nothing
    fetched ties the site to the Mohawk Lake District plan, so that is not claimed.
- **65 Mary St / 73 Murray St** - searched both addresses and the corner with "townhouses",
  "co-op", "apartments". Nothing: listings for 73 *Mary* St, 77 Murray St and others only;
  a City notice of lane closures on Mary and Murray in Oct-Nov 2025 with no address.
  A search of O. Reg. 368/11 (designated housing projects) surfaced Brantford entries for
  121 and 105 Mary St and 151, 231 Murray St, none for 65 Mary or 73 Murray - from search
  snippets only: **the regulation page itself returned 403 and was not read**, and the City's
  community-housing page used in October (brantford.ca/en/living-here/community-housing-options.aspx)
  **now returns 404**. Those two are unread, not empty. Nothing says the two addresses are
  one complex; the article prints the distance only.
- **335 West St** - searched the address. Nothing: listings for 325, 342-346 and 354 West St.
- **53 Albemarle St** - searched the address. Nothing: listings for 10, 29 and 50 Albemarle St.
- **Powell Rd 213-233** - listings describe 215 Powell Rd as a freehold townhouse in
  "Wyndfield" (realtor wording, not used). Nothing on why ten points moved.
- Thomas Ave, Marlborough St, 45 King George Rd: moves of a few metres, not searched.

## Not used

- The realtor neighbourhood name for Powell Rd.
- Any cause for the three plain numbers or for 53 Albemarle leaving: none found.
