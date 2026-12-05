# Research notes - haldimand 2026-11

Window 2026-10-22 -> 2026-11-18 (snapshots in the month: 4 and 18 November; 30 pull days,
none failed, every later read matched 18 Nov). Net -1 (26,601 -> 26,600); brief says 0 added,
1 removed, 1 status change, gross = net. No flag for haldimand in `run.py flags`. The entities
checklist was empty, so the searches were about the two individual points.

## From the store (data/haldimand/haldimand.db)

Store snapshot ids: 26 = 22 Oct, 38 = 4 Nov, 52 = 18 Nov (the last non-skipped).

- **Street-only point on North Shore Drive, Moulton** - on file since the first read (span 1..26),
  props: ADDR_SN NORTH SHORE, ADDR_ST DRIVE, FullAddress "NORTH SHORE DRIVE", no number,
  RANK Primary, Status Existing, ZONE_MUN MOULTON, at -79.56462, 42.89246. Gone on the 4 Nov
  snapshot; did not come back by 18 Nov. Nearest active: 1206 North Shore 53 m, another
  street-only North Shore point 176 m, 1172 North Shore 196 m, 1176 North Shore 198 m. After it
  left, 18 active records on street NORTH SHORE still have no number (357 records on that street).
  Confidence: high (store).
- **"0 Hutchinson Road", Moulton** - on file since the first read with no number, IssCivic
  "0 Hutchinson Road", no FullAddress, Status Proposed (span 1..38). On 18 Nov the same point
  (same identity, same coordinates -79.54162, 42.95202) became Status Existing; nothing else
  changed. Nearest active: 1644 Hutchinson Rd 150 m, an unlabelled point 226 m, 1673 Hutchinson
  370 m, 1573 Hutchinson 491 m. 13 points on Hutchinson have no number. Confidence: high (store).
- **File-wide at 18 Nov:** Status Existing 26,387, Proposed 176 (mostly numbered points on new
  streets: Castro Lane, Pike Creek Drive, Gabriel Court...), plus stray spellings (EXISTING 22,
  Exsiting 1, Active 1, blank 13). 46 records carry an IssCivic starting "0 ". 2,424 records have
  no number (2,425 in October; the North Shore point is the difference).
- Roll numbers (PCL_RN, ignored in the store) were not read: dumping the raw vault pull was not
  available in this session.

## Searches

- `"North Shore Drive" Dunnville Haldimand 2026` - listings for numbered houses (2421, 2689,
  2738, 2801, 2952...) and the County's
  [capital projects page](https://www.haldimandcounty.ca/business-building-development/haldimand-county-construction-projects/capital-projects/),
  which lists Mumby Road from North Shore Drive to Bird Road (ENG-22-2026, May-Oct 2026) without
  saying what the work is. Nothing ties either to a numberless point near 1206. Not used. Silent.
- `"Hutchinson Road" Dunnville Haldimand County` - listings (940, 1357, 1969 Hutchinson) and a
  vacant-land listing "PT LT 16 Hutchinson Road", Dunnville
  (https://maxhahne.evrealestate.com/listing-detail/1154317745/Collingwood-Muskoka-Owen Sound--REAL ESTATE).
  No way to place PT LT 16 against the point at 42.95202, -79.54162 without the listing's map;
  not used. Silent.
- Civic Addressing By-law 2414/23 (read for October,
  https://www.haldimandcounty.ca/government-administration/by-laws-and-policies/by-law-directory/civic-addressing-by-law/)
  was not re-checked for the meaning of Proposed vs Existing; the field's values are not defined
  in anything found. Not used.
