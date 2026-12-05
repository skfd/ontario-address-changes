# NAR units on our address points — prototype and proposal (2026-12-05)

**Question.** Municipal layers mostly publish one point per building; the StatCan National
Address Register (NAR) lists apartments. In the 261 municipalities we cover we hold
0.75 M unit rows against the NAR's 2.13 M (`journal/2026-12-05-prior-art-gap.md`). Can the
NAR's unit rows hang off our points, so a building we hold as one point shows its units?

**Answer: yes, cleanly, wherever the municipal layer is a point layer.** A plain civic key
(municipality, number+suffix, street name, type, direction) attaches 97.5–99.7% of the
NAR's unit rows to one of our points in Toronto, Kitchener, Mississauga and London. Toronto
alone gains 849,509 units on 61,090 buildings. A parcel layer (Grey) attaches 72%.
**Proposal:** keep the NAR in its own semi-annual tier store and attach units through a
link table, never as rows in a city store. The city's own units win wherever it publishes
any. NAR unit changes are never news: they are improvements, withdrawals or
reorganisations, shown as one quiet line per vintage. Open decisions are at the end.

Prototype: [`units/units.py`](units/units.py); outputs in [`units/results/`](units/results/)
(`summary.md`, one JSON per slug). It reads the stores read-only and touches no store,
config or vault.

## Match rates (NAR 202606 against each store's last non-skipped snapshot)

| | toronto | kitchener | mississauga | london | grey |
|---|---|---|---|---|---|
| shape | building points, no units | unit-level points | unit-level points | mixed | county parcels, no units |
| store snapshot | 200, 2026-12-04 | 37, 2026-10-11 | 46, 2026-12-01 | 70, 2026-11-17 | 43, 2026-11-28 |
| our rows / our unit rows | 524,897 / 0 | 132,329 / 59,879 | 219,960 / 70,525 | 143,507 / 26,081 | 51,327 / 0 |
| NAR rows / NAR unit rows | 1,314,780 / 855,659 | 110,981 / 48,735 | 266,947 / 127,319 | 197,565 / 92,271 | 53,326 / 9,796 |
| NAR civic addresses matched | 98.5% | 99.1% | 99.0% | 99.1% | 90.9% |
| our civic addresses matched | 92.0% | 91.5% | 94.2% | 93.6% | 80.6% |
| **NAR unit rows that attach** | **99.3%** | **97.5%** | **99.5%** | **99.7%** | **71.6%** |
| units already held (same label) | 0 | 42,390 | 66,851 | 21,960 | 0 |
| units we hold, NAR lacks | 0 | 7,963 | 2,514 | 900 | 0 |
| **units gained** | **849,509** | 5,127 | 59,770 | 69,998 | 7,014 |
| … of which at a civic where we hold no unit | 849,509 | 3,276 | 56,468 | 69,880 | 7,014 |
| buildings gaining | 61,090 | 2,590 | 8,339 | 6,342 | 1,278 |
| gain per building, p50 / p90 / max | 1 / 16 / 1,012 | 1 / 3 / 100 | 1 / 4 / 524 | 2 / 23 / 610 | 2 / 10 / 187 |
| buildings gaining ≥100 units | 2,454 | 1 | 187 | 215 | 3 |
| NAR-to-our distance, exact tier, p50 / p90 | 17 / 18 m | 1 / 12 m | 25 / 71 m | 30 / 98 m | 38 / 442 m |

The NAR counts reconcile with `priorart/coverage.csv`: Toronto 855,659 unit rows here
against 855,773 there; 114 labels normalise to blank (a bare "#").

**Match tiers.** Each tier is 1:1 and runs only on what earlier tiers left; a key that is
ambiguous on either side stays unmatched rather than guessed. `exact` carries nearly
everything (Toronto 479,163 of 480,277). `bag` compares street tokens as a sorted bag, so
"Grey 13 RD" equals "GREY ROAD 13" and "9th A ST E" equals "9TH ST A EAST" (Grey: 7,357).
`name` ignores type and direction (Mississauga's canonical `street` is the bare name;
the script rebuilds it from `STNAME SUFFIX DIRECTION`). `no-muni` drops the municipality
for multi-municipality stores whose municipality field is blank or misspelt: grey's `city`
is hand-typed, with 4,473 blank and 60-odd spellings ("Haonver", "GH", "Dundalk"), giving
2,469 matches. Coordinates are kept out of the key. They are used only to audit matched
pairs, because NAR points are blockface centroids, and blank on most rural rows.

**LOC_GUID is one building = one civic address.** No NAR location spans two civic keys
in any of the five. 462 Toronto civic keys have more than one location (duplicate street
names left from amalgamation, e.g. two "16 Alexander St" 4.9 km apart), and our Toronto
layer has two points at 3,073 addresses (`Land` and `Structure`). Units at these
ambiguous civics (Toronto 27,966) need the nearest-point rule below.

## What the units are

- **Toronto's high-rises**: 251 Jarvis St 1,012 units, 386 Yonge St 827, 70 Temperance St
  798, 44 Charles St W 793, 1 Bloor St E 789. Mississauga's City Centre towers (3900
  Confederation Pkwy 524) and London's (700 King St 610) are the same story: buildings the
  city publishes as one point.
- **Secondary suites**: 34,513 Toronto houses gain exactly one unit, and 27,511 of them
  keep their base row as well. Labels: BSMT 15,506, 1 5,061, 2 4,172, A 3,087, UPPR 1,331.
  A further 9,652 gain two units (1+2, A+B, LWR+UPPR). Basement and upper flats are real
  dwellings, and a curiosity in their own right.
- **Kitchener's coordinates are its own points.** The NAR sits 1 m (median) from ours, so
  StatCan evidently took the city's layer. Toronto's 17 m is a constant setback. In rural
  Grey, blockface centroids sit up to kilometres from the parcel point.

## Where it fails, and why

- **Parcel layers (grey: 72% of NAR units attach).** Grey publishes one address per
  parcel, so a corner apartment building's second frontage (825 9th St W, 127 Alfred St W)
  is simply not in our store. 4,061 NAR civics are unmatched, 1,821 of them on a street we
  hold. A spatial tier (same number, nearest point within a few hundred metres) would
  recover some, at a real false-match risk where blockface centroids sit 400 m+ off. Not
  built.
- **Letter in the civic number, not the unit.** NAR "1425A Block Line Rd" and "460A–C
  Belmont Ave W" against a city that keys them as 1425 + unit A (Kitchener, London). A
  tier that strips a trailing letter and compares it with our unit label would close most
  of the 598 unmatched Kitchener civics.
- **Label conventions differ where both sides list units.** Mississauga "TH10" vs NAR
  "10"; Kitchener "B" vs NAR "1, 2" at 209 Breithaupt St; London "EAST" vs "5E". Merging
  the two lists would show the same flat twice. Hence the precedence rule below.
- **Our points with no NAR civic** (8–20% of our civics) are almost all baseline rows
  (first seen in each store's first month), so they are not lag behind the 202606 vintage.
  They are things the NAR does not list: Toronto address ranges ("4124-4138 Sheppard Ave
  E"), land parcels without a building, suffixed lots. Only about 160 Toronto points first
  seen after June are unmatched, which is how small the vintage lag is.
- **Blank-CSD NAR rows** (4,592 Ontario-wide) are ignored. About 235 carry a Grey mailing
  town (21 units); none Toronto or Mississauga.

## Vintage churn, 202507 → 202606, at matched civics

| | toronto | kitchener | mississauga | london | grey |
|---|---|---|---|---|---|
| unit rows added | 2,322 | 81 | 117 | 290 | 20 |
| … at a civic already in the NAR | 1,781 | 54 | 87 | 152 | 17 |
| … at a civic new in the NAR | 541 | 27 | 30 | 138 | 3 |
| civics listing units for the first time | 67 | 8 | 8 | 11 | 1 |
| unit rows removed | 3,989 | 76 | 795 | 43 | 14 |
| labels changed under one ADDR_GUID | 0 | 0 | 0 | 0 | 0 |

Half a year moves about 0.7% of Toronto's units. An ADDR_GUID never changes its label: a
relabel arrives as a removal plus an addition at the same civic.

## Proposal

### Where units live: their own tier, attached by a link table

1. **Vault: the raw vintage.** Each NAR release zip becomes a vault source (semi-annual,
   one pull per release). §1 says the vault keeps everything, and old vintages vanish
   from StatCan (ASSESSMENT: 2022-11 and 2024-06 already 404). kk-backups already copies
   the zips; the vault makes that the record.
2. **One NAR tier store, `data/nar/nar.db`.** Ontario's 6.25 M rows, identity `ADDR_GUID`,
   one snapshot per vintage, the same SCD-2 schema as the city stores. It is the "NAR
   half-yearly" tier ASSESSMENT.md proposed for uncovered municipalities. The units
   feature and the gap tier are the same store.
3. **A link table, recomputed rather than diffed**:
   `unit_link(vintage, slug, loc_guid, identity_key, tier, distance_m)`, one row per NAR
   location that attaches to a city point. A tool (`tools/nar_link.py`, built from
   `units.py match`) rebuilds it for every published city after each NAR vintage, and after
   a city re-key or re-baseline. All five test stores take under two minutes. At an ambiguous
   civic (several of our points or several NAR locations), each NAR location links to our
   nearest point, preferring a `Structure`-type point where the layer has one.
4. **Never rows in a city store.** Putting them there would break three settled rules. A
   city store is "the city's address list as published" (§2). Semi-annual data must not
   mix into daily-verified cities (ASSESSMENT caveat 1). And the daily diff would carry
   foreign rows that change twice a year. Overlapping stores (mississauga and
   peel-region, grey and grey-assigned-addresses) would each hold copies; with links, each
   slug simply has its own link rows.

**Precedence: at any civic where the city publishes at least one unit, the city's units
are the list.** NAR units there are not shown, only counted ("the NAR lists 3 more"). Where
the city publishes none, NAR units show. Kitchener shows why: 42,390 units agree, 7,963
are the city's only, 5,127 the NAR's only, and the disagreements are mostly labelling
(B vs 1/2). Under this rule Kitchener still gains 3,276 units and Mississauga 56,468, at
buildings the city lists bare. Units always sit on our building's point; NAR coordinates
are never shown.

### How a new vintage is classed under DESIGN.md §2

The NAR is a second publisher, so nothing it does is news about a city's addresses. News
stays with the city's own feed. Using §2's Unit row (filled = improvement, cleared =
withdrawal):

| NAR move at a linked building | bucket | shown as |
|---|---|---|
| first attach (the baseline vintage) | not a change | units listed, "per StatCan NAR 202606"; nothing back-dated |
| units added to a building that stood in the previous vintage | **improvement** | one quiet line per vintage: "NAR 202612: units listed for 67 buildings (1,781 units)" |
| units added to a building new in the NAR | **improvement**, attached to the city's own "new" event if there was one | no line of its own; the units appear under the address |
| units removed | **withdrawal** | the quiet line ("no longer listed in the NAR: 3,989 units"); the unit marked "no longer listed since 202612" |
| a removal and an addition at one civic in one vintage | **reorganisation** (relabel) | nothing |
| a unit removed then back in a later vintage | comeback (§2 check 3) | removal erased |

None of this flags. §3 already exempts improvements, and a vintage is reviewed as a whole
by its quiet line. A methodology lurch (ASSESSMENT: ±0.7% of rows, 4,918 CSD
reassignments in one pair) is read off that line.

### What reaches the public site

- **Units show only where the city page shows** (`publish_reports = true`). The licence
  gate is about the city's data, and the units hang off the city's points.
- **Attribution on every page that shows them**, under the Statistics Canada Open Licence,
  e.g. "Units: Statistics Canada, National Address Register, 202606, under the Statistics
  Canada Open Licence." The licence forbids implying endorsement, so the label says the
  NAR is not the city's list.
- **Not counted in the city's totals**: row counts, month totals and articles stay the
  city's. A separate "+849,509 units from the NAR" figure is fine.
- The NAR's own rows in municipalities we do not cover (the gap tier) are a separate
  decision, out of scope here.

## Open decisions for the owner

1. **Design**: NAR tier store plus link table, not rows in the city stores (above). Approve?
2. **Precedence**: city's units win at any civic where it lists one (recommended), or union
   the two lists with a dedupe rule, or NAR only where the city is a building-level layer?
3. **Classing**: NAR unit changes are never news: improvement, withdrawal or
   reorganisation, one quiet line per vintage. Agree, or should a large new building's
   units (≥100) ride the city's "new address" event visibly?
4. **Public or back-office first**: show units on city pages now, with the attribution above,
   or keep them back-office until there is a per-address view to hang them on?
5. **Parcel layers**: accept 72% in grey-type layers, or build the spatial tier (number +
   nearest point) and audit it by hand first?
6. **Totals**: keep NAR units out of the city's counts and articles (recommended)?

## Reproduce

```bash
# from a checkout whose prototype-nar/data/ holds the extracted vintages (the main checkout)
python prototype-nar/units/units.py extract --nar-dir <main>/prototype-nar/data \
    --vintage 202606 --vintage 202507 toronto kitchener mississauga grey london   # ~6 min
python prototype-nar/units/units.py match --data-dir <main>/data \
    --vintage 202606 --prev 202507 toronto kitchener mississauga london grey      # ~100 s
```

`extract` writes to `prototype-nar/units/cache/` (gitignored, ~300 MB per vintage for these
five). Which census subdivisions a slug covers comes from `priorart/coverage.csv`: those
where our rows reach 5% of the NAR's locations. A multi-municipality store needs its
municipality prop named in `SLUG_CONF` (grey: `city`, with a fix-up table), or it relies on
the `no-muni` tier.
