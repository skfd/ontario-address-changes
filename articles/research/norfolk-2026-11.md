# Research notes: Norfolk County, 2026-11

Window 2026-10-23 -> 2026-11-22 (snapshots 2026-11-05 and 2026-11-22). Net +38 / -30,
35,251 -> 35,259. No open flags for norfolk in the month. The 2026-11-22 ROLLNUM re-roll
(Wild Rose Lane, issue #89) is an ignored field since 2026-12-04, so it is not in any number
and is not news.

## What the store shows (verified 2026-12-07)

- **Amber Street, 28 "retired" + 28 "new"**: the same 28 odd numbers, 27-51 and 55-135,
  re-appear on 2026-11-22 with identical properties (same CityViewID, NGIS_RD_ID,
  COMMENTS "VILLAGES OF WATERFORD") and points moved 2.4-7.4 m. The synthetic identity
  key includes rounded coordinates, so each move reads as one retirement plus one
  addition. No address actually changed.
- **53 Amber Street** (2026-11-22) is new, filling the gap between 51 and 55. Unlike its
  38 neighbours it has no CityViewID and no COMMENTS tag, and its abbreviated street
  fields read Bell_Name "MAIN" / Bell_Dir "N" rather than AMBER. Nearest addresses
  on other streets are 1 Beemer St (33 m), 2 Hare St (49 m), 159 Main St N (60 m).
- **4110 Highway 24** (2026-11-05): an address-less point with empty properties, on file
  since tracking began, is retired and 4110 appears at the identical coordinates. That
  accounts for the brief's "(no address)" retirement. The number sits between 4108 and 4148.
- **22 3rd Concession Road NTR** (2026-11-22): the same address, point moved 3.9 m.
  Re-keyed, not new.
- All 28 Amber pairs checked: properties identical. Active Amber rows: 38 Bell_Name AMBER,
  1 (53) MAIN / ST / N.
- **Genuinely new numbers (9)**, net +8 because 4110 replaced the blank point: 4110 Highway 24, 185 Windham Road 20 (between 155 and
  195), 146 New Lakeshore Road (between 145B and 147; 79 m from 10 Regatta Dr) on
  2026-11-05; 82 Park Road (between 79 and 88), 1000 Norfolk County Road 19 West (between
  972 and 1043), 218 St Andrew Street (between 216 and 219; 74 m from 100 Nelson St E,
  117 m from 416 Main St), 80 and 84 La Salette Road (between 77 and 88), 53 Amber Street
  on 2026-11-22. None carries a CityViewID.

## Outside record

- **Villages of Waterford / Amber Street**: Livabl lists "Villages of Waterford" in
  Waterford, ON as a community with a sales centre at 111 Amber Street.
  https://www.livabl.com/waterford-on/villages-of-waterford. A realtor.ca listing for
  63 Amber Street gives a 2022 build date. https://www.realtor.ca/real-estate/30491790/63-amber-street
  Both pages return HTTP 403 to automated fetches, so they were seen only as search
  snippets and are NOT used in the article. The article names the subdivision from the
  file's own COMMENTS field. Nothing found on
  why the points moved.
- **53 Amber Street**: no listing or record found. Listings exist for 51 and 55
  (e.g. https://wahi.com/ca/en/real-estate/on/norfolk/norfolk-county/55-amber-st-waterford-n0e1y0-ontario).
  Silent.
- **La Salette Road 80/84**: only a 2018 zoning application for 159/165 La Salette Rd
  turned up (https://devapps.norfolkcounty.ca/ZNPL2018112.pdf), which places the road in the
  hamlet of La Salette. That is a different property with named private owners, so it is not
  linked; the article uses the store's cross-street (Council St, about 200 m). Nothing on
  80 or 84. Silent.
- **146 New Lakeshore Road**: listings for the neighbouring 145 New Lakeshore Rd give Port
  Dover (https://www.c21.ca/listing/ON/Port-Dover/145-New-Lakeshore-Road-N0A-1N3/210010719).
  Nothing on 146. Silent.
- **218 St Andrew Street**: St Andrew St listings around it are Port Dover
  (https://www.zoocasa.com/port-dover-on-real-estate/209-st-andrew-st). Nothing on 218. Silent.
- **4110 Highway 24, 185 Windham Road 20, 1000 Norfolk County Road 19 West, 82 Park Road**:
  searched by address, and Park Road also through the county devapps / Committee of
  Adjustment results. Nothing found. Silent. Park Road is not placed in a town, because
  the store gives no cross-street for it.
