# 2026-12-07 — viewer-probe queue worked: 22 CGIS clients and four parcel layers

Follow-up to `journal/2026-12-05-viewer-probe.md`, on the owner's answers relayed by the parent
session: check how the daily run hits cgis.com first; then onboard the 21 ready CGIS clients
(Cochrane first) and the three not-ready ones if the fixes stay small; add the clean parcel
fallbacks (Essex, Espanola, Red Lake, Renfrew for Deep River and Head, Clara & Maria) as
vault-only datasets marked for the NAR unit build to skip; re-measure.

## cgis.com load (b7e58fd61)

`run.py update --all` runs a size-ordered queue on six workers. The CGIS stores are all small,
so they sorted together to the tail, where up to six could be in flight against www.cgis.com at
once. Now `SERIAL_HOSTS` (cgis.com) datasets run as one chain on one worker, 5 s apart, and
everything else stays parallel (`tests/test_serial_hosts.py`: peak cgis concurrency 1, overall
> 1). One catch, accepted: a chain's lines print when the whole chain is done. With 29 cgis.com
sources the chain costs a few minutes of one worker's time; a pull here took 3-10 s.

## The 21 ready CGIS clients (3b0b35f58)

Generated from the east-ferris shape by a scratch script that pulled the numbers from the
12-05 measurement files (`cgis_dl/<client>/`, `summary.json`, `cgis_measure.log`) and the terms
read today. Baselined one at a time with a 5 s pause, `--no-report`, then one render:

| slug | rows | | slug | rows | | slug | rows |
|---|---:|---|---|---:|---|---|---:|
| cochrane | 2,600 | | armour | 1,591 | | ryerson | 892 |
| magnetawan | 2,454 | | bonfield | 1,390 | | mattawa | 872 |
| callander | 2,332 | | strong | 1,223 | | papineau-cameron | 826 |
| atikokan | 2,115 | | mcmurrich-monteith | 1,014 | | chisholm | 787 |
| powassan | 1,632 | | smooth-rock-falls | 727 | | south-river | 722 |
| moosonee | 698 | | sundridge | 667 | | burks-falls | 522 |
| chapple | 415 | | calvin | 396 | | joly | 313 |

24,188 rows (the 3b0b35f58 commit message says 26,226: a slip, this is the sum). South River's 42 "collisions" from the 12-05 measure are exact duplicate
unnumbered points (same roll, same position, e.g. roll 495400000100100 twice at -79.35498,
45.83228): the import drops them, 764 -> 722. Nothing to tell them apart, so no identity change.

Terms: the 12-05 note called the disclaimer one text, quoting "Users Should Confirm
Information". Re-read: the 17 clients that show one all carry CGIS's standard sentence
("CGIS conducts reasonable ..."), in four slightly different wordings (md5 prefixes 05471660, 69c07edd,
e26f09f4, 885dabb7; none lacks the standard sentence). Cochrane, Magnetawan, Mattawa and Smooth
Rock Falls show none. The TOMLs say "standard viewer disclaimer, wording varies".

## The three not-ready ones

- **Huron Shores, onboarded** (2e20930ed). The export carries no `street_number` values, but
  `address_with_qualifier` is never blank (digits plus an optional letter, 179 suffixed), and
  `location` starts with it on 1,725 of 1,736 points. So `number = "address_with_qualifier"`
  is enough. 1,736 rows, street derived cleanly ("104 ANSONIA RD" -> "ANSONIA RD"); ranges
  such as "161-165 STATION RD" keep their own number.
- **Kearney, queued.** Re-checked: Parcels 51386 and CPAL Address Search 51384 are both
  polygon layers, and both geobuf exports carry only `__key__` / `__map_key__` (the roll),
  with no attribute columns at all. `location` is listed in the viewer config, but no value
  reaches the export, so the fetcher reports "0 parcels with a location" whichever partner it
  uses. 51384 can't serve as the civic layer either: it is MultiPolygon. Not a small fix;
  TODO §2 lists the options. (Kearney's "Town Owned Lands" 51390 carries owner and mailing
  columns; not touched.)
- **Armstrong, queued.** Its columns are `address_street_number` / `address_formatted`, and
  address-vault's `fetch/slims.py` hard-codes `street_number` / `location`. That needs a
  column-name option in another repo, so it stays out of this session's scope.

## Parcel layers (7ffc8b82b)

**Marker.** The NAR unit build already has a parcel flag: `nar_units = false` (src/registry.py,
"a parcel layer -- no NAR unit links (DESIGN.md §7, tools/nar_link.py)"), set on grey, windsor,
haliburton, gorham-ware and oliver-paipoonge. I used it rather than inventing `layer_kind`.

**Fields.** The full field lists were re-read before onboarding; none has an owner or mailing
field:
- Essex `_light`: ARN, CIVIC.
- Espanola: OBJECTID_12, OBJECTID_1, Location.
- Red Lake: roll_vadim, addr_civic, globalid_1, disposition. `disposition` is an ownership
  category such as "Private - Developed".
- Renfrew: PROPNUM, Qualifier, Street_Num, Street_Name, LandUse.

| slug | rows | identity | notes |
|---|---:|---|---|
| essex | 9,682 | full + ARN + centroid | ARN repeats on 14 values; 974 without a number |
| espanola | 2,744 | full + centroid | OBJECTID_1 repeats on 75; 476 without a number |
| red-lake | 3,280 | full + roll_vadim + centroid | 4 duplicate parcels dropped (one pair identical but for globalid_1); globalid_1 not trusted as a key (a copied column on a hosted view) |
| renfrew-parcels | 56,674 | number + street + PROPNUM + Qualifier + centroid | county-wide; Qualifier is a house-number suffix (13 + A), so it is in the basis, not in `unit` |

Essex, Espanola and Red Lake publish only a full-address column. Each uses
`number_from_full` + `street_from_full`, as hastings and thunder-bay do. For a row with no
leading number both come out empty and `full` keeps the text.

**Renfrew is county-wide on purpose.** The vault's arcgis fetch always asks `where=1=1`, and
the tracker has no row filter. A Deep River dataset and a Head, Clara & Maria dataset would
each pull the same 56,674 polygons, 86 MB a day. One dataset pulls it once, and
`measure.py ours` assigns rows spatially:
- Deep River: 2,069 parcels against 1,758 NAR locations.
- Head, Clara & Maria: 601 against 168.

It overlaps `renfrew` everywhere else, which the "vault tracks everything" rule allows. This
departs from the ask (two town datasets, licence none), so it is parked as an owner check in
TODO §2. The card says "County of Renfrew (property parcels)" to keep it apart from `renfrew`. Its
licence line is the county's restrictive disclaimer, the same as `renfrew`.

Classes are deferred on red-lake and renfrew-parcels. `disposition` and `LandUse` are land-use
categories, not address statuses, and with no history there is nothing to class.

## Gap figures after (`measure.py ours render`, `gaps.py`; 397d40925)

| | after 12-05 | after 12-07 |
|---|---|---|
| municipalities covered (≥1 row) | 290 | 312 |
| gap municipalities (ours < 5 % NAR locations) | 141 | 113 |
| NAR rows in gap municipalities | 230,474 | 193,391 |
| reach of the gap rows: viewer / on-server (gaps.py's printed tally) | 36 / 5 | 16 / 3 |

28 left the list, 37,083 NAR rows: the 26 onboarded municipalities plus **Machar** (825). Machar
leaves on spillover only: 51 South River points fall inside its boundary, which clears 5 % of its
812 locations. It is still uncovered in substance; the 5 % line is a coarse filter.

## Side notes

- skipped.toml's Essex County entry now says Essex is tracked from its parcels.
- A read-only sqlite check opened the wrong path (`data/huron-shores.db` instead of
  `data/huron-shores/huron-shores.db`) and created an empty file there. Deleted it; the real
  store was untouched.
- Commits: b7e58fd61 (serial hosts), 3b0b35f58 (21 CGIS), 2e20930ed (huron-shores), 7ffc8b82b
  (parcels), 397d40925 (re-measure), then the docs commit. Not pushed.
