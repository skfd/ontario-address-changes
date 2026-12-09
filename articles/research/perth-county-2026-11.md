# Research notes — County of Perth, 2026-11

Raw findings behind `articles/researched/perth-county-2026-11.md`. Notes, not prose.
Window: snapshots 2026-10-07 (id 7) → 2026-11-03 (id 33), one snapshot inside the month.
30 pull days in November, 0 failed. Research done 2026-12-08.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found.

No open flag for perth-county (`python run.py flags`, 2026-12-08); nothing HELD in the brief.

---

## 0. Store-side findings

Net 10-07 → 11-03: added 24, removed 7, no modifications (Property_Number is ignored);
gross = net; rows 18,717 → 18,734 (+17). No other snapshot in November.

Identity is synthesized from Full_Add + rounded lon/lat, so a moved point is one removal
plus one addition. Pairing added/removed by full address and roll:

- **6 re-keys** (same address text or range, same roll, point moved):
  - 34 NAPIER STREET (West Perth) 17 m, roll 313026000514400.
  - 4300 LINE 61 (Perth East) ~230 m, roll 311032000208200.
  - 6433 ROAD 124 (Perth East) 28 m, roll 311032000208800.
  - 655 LOUISE AVENUE NORTH (North Perth) ~238 m, roll 314042001009000.
  - 700 ALBERT AVENUE NORTH (North Perth) ~273 m, roll 314042001001100.
  - 6375-6377 APPLE BLOSSOM WAY → 6377 APPLE BLOSSOM WAY (Perth East), 22 m, same roll
    311032000106421. The range narrowed to one number. Other points on the street are
    still ranges (6354-6360, 6362-6380, 6369-6373, 6379-6389).
- **1 readdress-and-split**: 510 WALLACE AVENUE NORTH (North Perth, roll
  314042000111800, on file since 08-20) retired; 105 CAMPBELL STREET EAST UNITS 1–4
  appeared at the identical coordinates (43.73591, -80.94929) on the same roll. No plain
  105 Campbell St E ever on file (brief: parent none). 105 is now the lowest number on
  Campbell St E (next is 185). `--near`: 526 Wallace Ave N 22 m, 505 York Ave N 40 m,
  520 Argyle Ave N 101 m, 195 Campbell St W 105 m. 505, 525, 526 Wallace Ave N untouched.
- So **18 numbers new to the file**, **1 gone** (510 Wallace Ave N): 18 − 1 = 17 ✓.

New 18 by township (`Inc_Muni`):
- West Perth 9: 32 Napier St Units 1–8, 5294 Line 29.
- North Perth 6: 105 Campbell St E Units 1–4, 200 Hutton St E, 460 Krotz St W.
- Perth East 2: 6434A, 6434B Road 124.
- Perth South 1: 2192 Perth Road 163.
Net by township: West Perth +9, North Perth +5 (6 − 510 Wallace), Perth East +2,
Perth South +1 = +17 ✓.

Splits (store):
- **32 Napier St Units 1–8** (West Perth): all on roll 313026000514403, a new roll next
  to 34 Napier's 313026000514400. No plain 32 Napier ever on file. The eight points run
  ~40 m in a line, Unit 8 9 m from 34 Napier's old point; 34 Napier's point moved 17 m
  the same day. `--near 32 NAPIER STREET UNIT 1`: 57 Clayton St 38 m, 60 Kenton St 84 m,
  34 Arend St 92 m, 30 Nelson St 188 m. Napier St numbers before this: 7–29 odd with
  Units A/B (September), 28, 34, 48.
  INFERENCE: roll ...514403 next to 34's ...514400 reads like a parcel split off 34's
  lot. Not stated by any source; don't print it as fact.
  INFERENCE: this is close to September's Frank–Napier–Clayton–Nelson block (Arend St,
  the 7–29 Napier units, StratfordToday 1 Jun 2023), but that block's rolls are
  3130260005053xx; 32 Napier's roll is in a different series. Don't tie the two.
- **105 Campbell St E Units 1–4**: see above.
- **6434A/B Road 124** (Perth East): both at one point (43.54086, -80.88957), on roll
  311032000208200, which is **4300 Line 61's** roll; 4300 Line 61's point moved ~230 m
  the same day. No plain 6434 ever on file. Nearest other-street address 4246 Line 61,
  355 m. 6433 Road 124 (its own roll) moved 28 m. Road 124 numbers on file: 6400, 6433,
  6434A/B, 6479, 6497.

Single new numbers (no source found, see §5): 200 Hutton St E (`--near`: 810 Baker Ave
S 26 m, 49 Forbes Cres 48 m), 460 Krotz St W (1065 Adams Ave S 51 m, 430 Armstrong St W
104 m), 5294 Line 29 and 2192 Perth Road 163 (no other address within the lookup radius).

## 1. 510 Wallace Avenue North → 105 Campbell Street East Units 1–4 (North Perth)

- **EMPTY** — "105 Campbell Street East" Listowel: web search, no listing or notice
  (results only for Campbell St W).
- **EMPTY** — "510 Wallace Avenue North" Listowel: no listing or notice (neighbours
  415, 454, 459, 505, 610 Wallace N listed).
- **EMPTY** — North Perth zoning notices checked (fetched 2026-12-08): ZN 16-2025
  (fourplex, "Lots 3-5, Reg. Plan 290, Listowel Ward, Walton Ave", Joseph Wagler Homes),
  ZN 1-2025 (615 Wallace Ave S), ZN 17-2025 (535 Main St E). None is this property.
  https://www.northperth.ca/news/posts/notice-of-complete-application-for-a-proposed-zoning-by-law-amendment-4/
  Not used.

## 2. 32 Napier Street Units 1–8 (West Perth)

- **EMPTY** — "32 Napier Street" Mitchell: no listing, consent or site plan found
  (other Napier numbers listed: 67, 69, 87, 136, 186).
- **EMPTY** — West Perth / Perth County consent or site plan for Napier St: search
  returned only West Perth, Western Australia. Not used.
- Place: September's notes place this block in Mitchell (StratfordToday 2023 on the
  Frank–Napier–Clayton–Nelson lot). The article says "Mitchell" for Napier St on that
  basis plus listings of Napier St, Mitchell (e.g.
  https://www.realtor.ca/real-estate/30140121/136-napier-street-west-perth-mitchell).

## 3. 6434A/B Road 124 and 4300 Line 61 (Perth East)

- **EMPTY** — "6434 Road 124" / "4300 Line 61": nothing (results all Perth, WA).

## 4. Hutton St E, Krotz St W (North Perth)

- **EMPTY** — no severance or new lot found for 200 Hutton St E or 460 Krotz St W.
  Listings exist for 242, 300, 320 Hutton St E; nothing on 200.

## 4b. Second pass (bounded, domain-restricted) — 2026-12-08

What really ran: the first-pass searches for "32 Napier Street" Mitchell, "105 Campbell
Street East", "510 Wallace Avenue North", Hutton/Krotz ran on the right places; the
Napier consent/site-plan query and the "6434 Road 124" query came back polluted with
Western Australia (West Perth, WA). So a second pass, restricted by domain:

- `perthcounty.ca` + `westperth.com`, Napier / Mitchell / consent / site plan / zoning:
  only hit is West Perth's zoning by-law's site-specific frontage rule for **190**
  Napier St (not 32). **EMPTY** for 32 Napier.
- `northperth.ca` + `perthcounty.ca`, "Campbell Street East" / "510 Wallace": no
  application. **FACT (place)** — North Perth's parks page puts Davidson Optimist Park
  at "370 Campbell Street East, Listowel":
  https://www.northperth.ca/recreation-culture-community/parks-pavilions-and-trails/
  (search summary; 370 Campbell St E is on file). Used only to say Campbell St E is in
  Listowel.
- **Perth County current planning applications** page, fetched in full 2026-12-08
  (11 applications): https://www.perthcounty.ca/doing-business/planning/current-planning-applications/
  None mentions Napier St, Campbell St E, Wallace Ave N, Road 124, Line 61, Hutton,
  Krotz or Apple Blossom Way. Perth East section empty.
  - OPA 003, **2162 Road 163**, Perth South (Mapleview Congregation; severance in Rural
    Cluster designation), Active. Store: 2162 Perth Road 163 is on roll 312014000400910;
    the new 2192 is ~300 m north on roll 312014000400800, shared with 2184, 2190, 2206.
    Different parcel → **not tied**. Not used in the article.
  - B12-26, 4261 Line 29, is Perth South; the new 5294 Line 29 is West Perth, ~far
    along the line. Not the same place. Not used.
- Mitchell for Napier St: StratfordToday 1 Jun 2023 names "the streets of Frank,
  Napier, Clayton and Nelson" in Mitchell:
  https://www.stratfordtoday.ca/local-news/61-new-homes-coming-to-mitchell-7085455
  Used only to place Napier and Clayton Streets in Mitchell, not to explain 32 Napier.

Result: the public record is silent on all three splits.

## 5. Not searched further

5294 Line 29, 2192 Perth Road 163, the five moved points, Apple Blossom Way range
narrowing — single rural numbers and re-keys; record treated as silent.
