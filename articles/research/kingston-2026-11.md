# Research notes - City of Kingston, 2026-11

Window: 2026-10-31 -> 2026-11-28 (16 snapshots). Net +221 rows (77,705 -> 77,926).
Brief: 329 added / 108 removed / 37 significant / 3 location, 114 split events. Gross significant 39.
29 pull days, 1 failed. Flags: `run.py flags` shows nothing open for kingston; nothing HELD.

## From the store (net diff snapshot 109 -> 136 on data/kingston/kingston.db, by ADDRESS_ID)

- **Unit wave.** 325 of the 329 additions carry a unit; the other 4 are 4000 Hwy 2 (11-02),
  72 Isle of Man Lane (11-13), 947 Old Kingston Mills Rd (11-14), 312 Bagot St (11-27).
  The 325 units hang off 127 existing addresses (every base still on file); 105 of them had
  no unit record at all before. Group sizes: 13 got one unit, 41 got two, 62 got three,
  11 got four. Units by first day: 11-26 50, 11-27 161, 11-28 81 (292 of 325, on 110 of the
  127 addresses: 19 + 62 + 29 bases first seen on those days); the rest trickle in from 11-02. New IDs run 110068-110402, issued in
  street-alphabetical runs (e.g. Collingwood 110154 ... Union 110319 published 11-27,
  Victoria 110320 ... Yonge 110339 then Aberdeen 110340 onward published 11-28), so they
  were numbered as one batch and published over three days. Max ID on file at open was 110067.
  Confidence: high.
- **Where.** The file's ELECTORAL_DISTRICT_NAME on the new units: Williamsville 94,
  King's Town 74, Sydenham 66, Kingscourt-Rideau 36, Portsmouth 30,
  Meadowbrook-Strathcona 15, Loyalist-Cataraqui 6, Collins-Bayridge 2, Lakeside 2.
  Streets: Johnson 16, Patrick 14, King St W 13, Montreal 10, Victoria 10 (brief).
- **Four-unit houses (all base remains):** 136 Joseph, 188 Ordnance, 354 Brock, 40 Connaught,
  477 King W, 480 Johnson, 503 Barrie, 66 and 74 Patrick, 780 Montreal (Units 1-4);
  318 University Ave (Units A-D). 11-26: 503 Barrie, 354 Brock; 11-27: 477 King W,
  780 Montreal; 11-28: the rest.
- **Retirements: 97 of 108 are duplicates.** Each removed record had a twin still on file with
  the same full address and identical attributes apart from the ID; 88 on the same point,
  the other 9 2-406 m off (1472 Hwy 2 345 m, 3942 Brewers Mills Rd 406 m). 1050 Front Rd
  carried four copies and lost three. Last seen: 25 on 11-21 (gone by the 11-24 snapshot),
  64 on 11-24 (gone 11-25), the rest scattered 11-12 to 11-27. None back by 12-04.
  So Princess St's "-10" and Bagot's "-7" in the brief are mostly duplicates leaving.
- **9 unit records retired with base kept:** GRNDF unit records at 304/306/308 Bagot (last seen
  11-26, gone in the 11-27 snapshot, the same one in which 312 Bagot appears, ID 42201, an old number never seen on file before);
  PKNG - 65 Princess; Unit 1 of 394 Brock, 169 Raglan, 294 William, 49 York; Unit 1 of
  359 Nelson replaced by a new Unit 1 and 2 on the same point.
- **Two actually gone.** 909 Old Kingston Mills Rd (ID 19990) last on 11-13; on 11-14
  947 Old Kingston Mills Rd (ID 110089) appears about 4 m away. Different IDs, so the brief
  counts no renumber; the file shows one point changing number. 250 Adelaide St (ID 52453,
  K7K 1Y8) last on 11-14, gone in the 11-16 snapshot (the timeline's 1 removal); in that same
  snapshot 497 Alfred St, about 20 m away, had a duplicate record that became
  "1 - 497 Alfred St" on 11-16 alongside a new Unit 2. The file does not link the two.
- **Label tidying (37 net modifications).** Free-text unit labels become numbers: FRONT - 305
  Alfred -> Unit 1; 1 FLR / 2 FL(R) at 319 and 321 University -> 1, 2; BSMT - 87 Colborne
  -> Unit 4; APT 2 - 234 Johnson -> 2; 1651-1..3 Sandy Beach Lane -> 1..3. Renumbered units:
  432 Princess 2,3,4 -> 1,2,3; 290 Palace Unit 3 -> 2; 284 Division: plain -> Unit 2,
  284B -> Unit 1, Unit 5 -> Unit 3. Suffixes dropped: 86A Main -> 86 Main. Odd one:
  325 Johnson gains the unit label "1&2". Several duplicate records gained a unit label
  instead of leaving (173 Carruthers -> Units 1 and 2; 208 Alfred, 434 Brock likewise).
- **80 Queen St Unit 202** arrived 11-06, as noted in October's piece.
- **Location: 3** moves on Hwy 2 (1472 384 m, 1466 195 m, 1482 29 m).

## From outside

- **City rule for unit numbers.** "If there are multiple, independently used spaces on a
  property, unit numbers will be assigned (for example additional residential units,
  apartment buildings, commercial plazas and malls)." and "Any units at a civic address
  will have their unit number posted outside the door".
  https://www.cityofkingston.ca/planning-and-development/civic-addressing/ Confidence: high.
- **ARUs.** The City assigns a new unit number to each additional residential unit during
  the permit and zoning review, for emergency services, delivery and mail.
  https://www.cityofkingston.ca/building-and-renovating/building-permits/additional-residential-units-arus/
  Confidence: high. Does not say anything about a batch in November 2026.
- **Rental licensing pilot.** Page quote: "Council approved Residential Rental Licensing, as Amended by
  Administrative Policies Committee" (Feb. 8, 2024 update); the amendment's content was not
  read (minutes of 6 Feb 2024 linked there); the pilot was
  proposed for 1-4 rental units per lot in Sydenham and Kingscourt-Rideau.
  https://getinvolved.cityofkingston.ca/residential-rental-licensing
  No launch date or application window found anywhere. The November units are mostly in
  Williamsville and King's Town, outside that proposed area, so nothing links them.
  Confidence: high on the page, none on any connection; used only as "nothing connects".
- **Searched, nothing found:** any 2025-2026 civic-address cleanup, duplicate removal or
  unit-numbering campaign by the City; any news on the 26-28 November batch;
  909/947 Old Kingston Mills Rd; 250 Adelaide St. The public record is silent.
