# Research notes - County of Dufferin, 2026-11

Window 2026-10-21 -> 2026-11-05. One snapshot kept in the month, 5 Nov. Net +3 (4 added,
1 removed, 1 split event); gross equals net. No open flag for dufferin. 30 pull days, none
failed. Tracking of this layer began 2026-10-16, so there is no earlier month to compare
with. Research run 2026-12-03.

## Store facts the article leans on (verified with lookup.py / sqlite, 2026-12-03)

- **877103 5TH LINE E, Mulmur, 5 Nov.** Not a new point. An unnumbered row (`FULLADDY`
  "5TH LINE E", no `CIVIC_NO`, TOWN Mulmur) sat at 44.17581, -80.0556 from the 16 Oct
  baseline and ended on the 21 Oct snapshot; on 5 Nov a row with `CIVIC_NO` 877103 begins at
  exactly the same coordinates (0 m). The layer has no key column, so the tracker's
  synthesized key (number + street + unit + geometry) changed when the number arrived: the
  brief's one "removed" and one of its four "added" are this single point. Neighbours on
  file since baseline: 877098 (48 m), an unnumbered "5TH LINE EAST" point (75 m, still
  unnumbered), 877113 (103 m), 877091 (108 m).
- **Unnumbered points.** 2,623 of 28,306 rows had no civic number at 21 Oct; 2,622 of
  28,309 at 5 Nov (9.3%). By town at 5 Nov: Melancthon 967, Mono 674, Mulmur 472 (of
  Mulmur's 2,459), East Garafraxa 191, Amaranth 161, Grand Valley 117, Shelburne 20,
  Orangeville 20. 54 of them are on 5TH LINE E. That counts the civic-number field only:
  some of those rows hold a number in `ADDYALIAS` or `ADDYBELL`. With no leading digit in
  any of `ADDYALIAS`, `ADDYBELL`, `FULLADDY`, `CIVICFULL`: 1,196 at 5 Nov (Melancthon 271,
  Mono 264, Mulmur 207, East Garafraxa 154, Amaranth 148, Grand Valley 117, Orangeville
  20, Shelburne 15). The 5th Line point was one of these before 5 Nov, as is the one 75 m
  away.
- **707187 DUFFERIN COUNTY ROAD 21, Mulmur, 5 Nov.** New point at 44.23333, -80.13871;
  nothing was at that spot before. `ADDYBELL` reads "707187 COUNTY ROAD 21". Nearest: an
  unnumbered County Road 21 point 157 m, 718326 1st Line E 261 m, 707213 County Road 21
  273 m. Numbered neighbours either side on the road: 707134 and 707213.
- **125 DUFFERIN STREET, Orangeville, 5 Nov.** Base row on file since baseline and still
  active (parent remains). Two new rows, `UNIT` "Unit 1" (`CIVICFULL` 125-1) and "Unit 2"
  (`CIVICFULL` 125-2), both at 43.90678, -80.09289, 8.3 m from the base point. Both carry
  `FULLADDY` "125 DUFFERIN STREET UNIT 1" - the Unit 2 row's full-address string says
  Unit 1. The only such mismatch in the file (1 row). Nearest other streets: 57 Cardwell
  Street 12 m, 46 Caledonia Road 54 m.
- **Unit rows.** 88 rows carry a unit at 5 Nov (86 at 21 Oct): Orangeville 69 of its 9,495
  points, Mono 7, Shelburne 7, Melancthon 4, Mulmur 1. These two are the only unit rows on
  Dufferin Street.
- **Calendar.** Snapshots changed on 16 Oct (baseline, 28,300), 21 Oct (28,306) and 5 Nov
  (28,309); every read from 6 Nov to 3 Dec returned the 5 Nov file.

## Findings

- **877113 5th Line, Mulmur (the next number up from 877103)** - Township of Mulmur Notice
  of Passing, By-law No. 22-2026, file Z05-2026, decision 29 Jul 2026, notice 31 Jul, last
  day for appeal 21 Aug 2026. "The amendment provides relief from the setback restrictions
  for a second dwelling (30 m) to permit a detached primary dwelling that is setback 50 m
  from the accessory detached dwelling." No public comments. Roll 221600000124700, CON 6 E
  W PT LOT 12 RP 7R1941 PARTS 1 AND 2.
  https://mulmur.ca/content/build/current-proposals/z05-2026-877113-5th-line/z05-2026-notice-of-passing.pdf
  Confidence: high on the by-law (scanned PDF read by eye). **It names 877113 only.**
  Nothing read ties the 877103 point to that parcel or to the second dwelling; the two
  points are 103 m apart and the notice's map carries no civic numbers. Printed as the
  neighbouring number with a paper trail, with the gap stated.
- **Same file, draft by-law** - clause 1 names "598702 2nd Line West, CON 3 W E PT LOT 32"
  (the Z04-2026 property) while the title and Schedule A describe 877113 5th Line; exception
  A-18, maximum 50 m between the additional and principal dwellings.
  https://mulmur.ca/content/build/current-proposals/z05-2026-877113-5th-line/xx-2026-z05-2026-draft-bylaw.pdf
  Confidence: a draft with a copy-over in it. Notes only, not cited.
- **877103 5th Line itself** - search `"877103" "5th Line" Mulmur`: nothing. Listings exist
  for 876382, 877065, 877281, 877430; none for 877103. Silent.
- **707187 County Road 21** - searches `"707187" "County Road 21" Mulmur` and a Mulmur
  consent / permit search: nothing. Listings exist for 707063, 707066, 707412, 707585; the
  2026 consent files found (B01, B02, B03-2026) are on 2nd Line West and 3rd Line East.
  Mulmur's Current Proposals page lists nothing on County Road 21. Silent.
- **125 Dufferin Street, Orangeville** - **indexed, not opened.** Search results index sale
  listings for the address (MLS W13425208 and W13002642; wahi.com, getaldo.com,
  amylaytonrealestate.com, rew.ca, realtor.ca, jumprealty.ca) whose snippets mention a
  basement apartment with a separate entrance. Not one page could be read on 2026-12-03:
  getaldo 404 (both host variants), amylayton 404, wahi redirects to a brokerage homepage,
  realtor.ca and zolo 403, rew.ca an empty shell that files the address under Caledon,
  jumprealty a placeholder template ("Off Market", lorem ipsum), housesigma blank. A search
  snippet is not a source, so nothing from the listings is in the article. No municipal
  record (permit, registration, agenda item) for the address was found; Dufferin County's
  basement-apartment checklist is general guidance, not a record of this house.
  Confidence: none usable. Worth a browser check by hand if the piece is revisited.

## Dead ends, for whoever searches next

- mulmur.ca `.../z05-2026-877113-5th-line/z06-2026-notice-of-public-meeting.pdf`: 404.
- mulmur.ca/build/current-proposals does not list Z05-2026 though its PDFs sit under that path.
- Orangeville: no searchable register of additional residential units turned up.
