# Research notes - waterloo 2026-11

Window 2026-10-16 -> 2026-11-04 (one snapshot in the month, 4 November; 30 pull days,
none failed, every later November read matched 4 Nov; next change on file is 2 Dec).
Net -11 (55,845 -> 55,834); brief says 0 added, 11 removed, gross = net. No waterloo flag in
`run.py flags`. The store starts at the 2026-10-16 re-point baseline (datasets/waterloo.toml),
so there is no October Waterloo article and no month-over-month comparison.

## From the store (data/waterloo/waterloo.db)

Store snapshot ids: 1 = 16 Oct (baseline), 19 = 4 Nov, 47 = 2 Dec (last non-skipped).

- **580 Beaver Creek Rd, units 85, 86, 108, 111, 112, 113, 114, 115, 117, 118, 119** - all on
  file since the first read (span 1..1), gone on the 4 Nov snapshot, none back by 2 Dec. Ward 3,
  segment 25459. Confidence: high (store).
- Each unit number has its own point. Units at 580 Beaver Creek Rd (excluding the plain 580):
  340 on 16 Oct, 329 on 4 Nov. The plain 580 Beaver Creek Rd stays. Numbers run 1-364 with gaps;
  87-103 and 116 (and 75, 143, 297, 307, 310, 311) were already absent on 16 Oct, so the removed
  set is not one clean run.
- Geometry (haversine): 108 -> 119 is 81 m end to end; neighbour steps 108-111-112-113-114-115-
  117-118-119 are 17, 10, 9, 25, 8, 9, 8, 11 m - one line of points. 85 and 86 are 24 m apart and
  63 m from 108, a separate pair. Neighbours 84, 104-107, 109, 110, 120-125 stay.
- Removed rows carry `syn:` identity keys (no ADDRESS_ID), so the consecutive-id test in
  verifying.md cannot be run.
- Not to be confused with 580 BEAVER CREEK CRES, a separate street, untouched.

## Searches

- `"580 Beaver Creek Road" Waterloo` - almost all resale listings for numbered units at the
  address (remax, realtor.ca, rew.ca, kijiji). realtor.ca and remax unreadable (403 / empty).
- **Campendium** (read; redirected to the final URL)
  https://maps.campendium.com/ca/on/camping-rv/green-acre-park-campground - names "Green Acre
  Park Campground", 580 Beaver Creek Rd, ON N2J 3Z4; "Open seasonally"; "Full-time residents
  present"; "Number of sites 90". Used for the park's name and seasonal status. The 90 sites is
  NOT used: set beside the file's 329 unit numbers it invites a guess about what the rest are.
  Confidence: medium (directory site, but names the exact address and postal code).
- **REW listing, unit 243** (read) https://www.rew.ca/properties/243-580-beaver-creek-road-waterloo-on
  - "243 - 580 Beaver Creek Road, Waterloo", a 2-bed mobile home, $89,000, MLS X13143198;
  amenities "heated pool, two hot tubs, playground, mini golf, recreation hall, games room,
  fishing pond". Does not name the park. Used to say the unit numbers are homes in a park.
- Search summaries only, page unreadable (403), NOT used: closed January-February, not a primary
  residence, 2026 season fee $10,190 + HST (realtor.ca, goodsam); "operating since 1974"
  (directory); 2007 Waterloo Chronicle pages on ourontario.ca saying council required residents
  to vacate for 60 consecutive days each winter from 31 Oct 2007 and that 95 campsites were
  being used permanently, and that the park was zoned as a seasonal trailer park
  (images.ourontario.ca/waterloo/3550437/page/6, 3550461/page/2, 3550570/page/5,
  news.ourontario.ca/3550599/page/6 - which page carries which claim not confirmed).
- `"Green Acre Park" OR "Beaver Creek Road" site:waterloo.ca` - two City PDFs: a Dec 2015 Class
  EA for Beaver Creek Road and Conservation Drive servicing, and the Jan 2015 Beaver Creek
  Meadows district plan. Both about roads and servicing a decade ago; nothing about these sites
  in 2026. Not used.
- `Green Acre Park Waterloo news 2025 OR 2026` - nothing current; only the 2007-era items above.

**Result:** the public record is silent on why these eleven unit numbers left the file.
