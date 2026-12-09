# Research notes — County of Hastings, 2026-11

Raw findings behind `articles/researched/hastings-2026-11.md`. Notes, not prose.
Window: snapshots 2026-10-31 → 2026-11-25 (9 snapshots inside the month, 11-04 .. 11-25;
30 pull days, 0 failed). No open flags for hastings. Research done 2026-12-05.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found. **DROPPED** = found but failed a check.

Source caveat, as in September and October: hastings publishes no stable row id, so
`datasets/hastings.toml` synthesizes the identity key from number + street + unit + rounded
lon/lat. A point moved by more than about a metre reads as one retirement and one addition.

---

## 0. Store-side findings (this repo, not the web)

Brief: rows 31,357 → 31,363 (+6); net added 53, removed 47, 1 split event, no
modifications. Gross = net. All 7 genuinely new labels still on file at the 2026-12-05
snapshot.

Pairing added and removed rows by identical label (full + unit + unit type), nearest first:
- **46 pairs**: same address, point moved. Median 35 m, max 324 m (233 Neilson Ln, ELZE,
  11-21). 7 over 100 m (233 and 232 Neilson, 76 and 54 Lake Rd, 1994B Flinton Rd,
  118 Burlanyett Rd, 694 Beaver Creek Rd).
- By code: HERS 20, ELZE 9, MONT 8, MARM 3, WICK 3, MAYO 2, MADV 1.
- By day: 11-04 1; **11-05 28** (Glory 5, Ponacka 5, Ray 3, Brethour 2, Devenish, Duncan, Fell,
  North Baptiste Lake, Old Diamond Lake — all HERS; Burlanyett 3 WICK; Lake 2, Hickey,
  McDonald Mine MONT; Mallard Lake MAYO); 11-06 3 (Beaver Creek, MARM); 11-19 7 (Highway 37 2,
  Cottage ELZE; Macrea 2, Horseshoe, Maynooth Station MONT); 11-21 5 (Neilson 2, Varty 2,
  Nicholson, ELZE); 11-24 1 (167 Durham St South, MADV); 11-25 1 (1994B Flinton, ELZE).
- 38 of 46 kept their roll number (RnoTXT2). The 8 that didn't: 7 ELZE rows went from a
  `1231328…` roll to `1231132…` with the same trailing digits (Elzevir's active rows carry
  both prefixes, 501 and 151); 964 Bessemer Ln's roll changed outright. The file does not
  say why. Roll is an ignored field, so this is a side note.
- **No overlap with September or October**: none of the 46 labels was added between
  2026-08-31 and 2026-10-31.
- Left over: **7 additions, 1 retirement** = +6.

The 7 new labels (first snapshot):
- 29 Spring St (WOLL), 11-04, own roll.
- 1648 O'Hara Rd (MADO), 11-10, roll `UNK` (shared placeholder with hundreds of rows).
- 30737 Highway 62 (MONT), 11-18, own roll.
- **73A and 73B Livingstone Ave East (MADV), 11-19**, both on roll 123013801528100, the roll
  of the old 73. 6 m apart; 14 m and 20 m from the old point.
- 496 Wadsworth Lake Ln (TUDO), 11-19, own roll.
- 1525 Queensborough Rd (ELZE), 11-21, own roll.

The 1 retirement: **73 Livingstone Ave East**, on file 2026-06-11 .. 2026-11-18, gone 11-19.
Brief's split line `73 LIVINGSTONE suffix retired 73A, 73B` is correct (checked in store).
`--near 73A`: 6 Richardson Ln 80 m, 7 Mac Nab St 97 m, 56 Baldwin St 179 m (Madoc).

## 1. Web

- **73 Livingstone Ave E, Madoc** — FACT. Hastings County Land Division notice, consent file
  **B24/26**, dated **June 24, 2026**:
  https://hastingscounty.com/sites/default/files/2026-06/B24_26%20Fulton.Clarke%2073%20Livingstone%20Ave%20E%20CENTRE%20HASTINGS%20Notice%20of%20Application.pdf
  "The applicants propose to create a new lot for residential development, with the intent of
  constructing a duplex." Severed lot 17.68 m frontage / 788.17 m²; retained 22.3 m / 671.2 m²,
  "built out with a dwelling and accessory structure". South side of Livingstone Ave East,
  urban area of Madoc, Centre Hastings. Needs a site-specific R2-X rezoning (18 m minimum
  frontage for duplexes); municipality "supportive in principle". Owners are private
  individuals — not named in the article. Confidence: high (read the PDF itself).
  - Decision: EMPTY. hastingscounty.com returns 403 to automated fetches; no decision notice
    found by search. Whether consent was granted is unknown.
  - INFERENCE, not printed as fact: 73A/73B could be the two lots or the two halves of a
    duplex. The file keeps both on the old single roll. The article says the file doesn't say.
- **Glory Road** — FACT (listing only): realtor listings place Glory Road in Hastings
  Highlands, Herschel Ward, e.g. https://realtor-pr.realtor.ca/real-estate/28045000/0-glory-road-hastings-highlands-herschel-ward-herschel-ward (ward in the listing URL).
  Consistent with code HERS. Confidence: medium (sales listing). Nothing about point moves.
- **Glory + Ponacka Rd together** — EMPTY.
- **Why points moved** — EMPTY for November. Context only, as in October: the County's
  9-1-1 Sub-Committee agenda of 4 Feb 2026 on NG9-1-1 GIS work (report approved 26 Jan 2026, per the October notes),
  https://opencouncil.ca/wp-content/uploads/2025/06/HC-9-1-1-Sub-committee-04-Feb-2026-Agenda-Pdf.pdf
  (no later 2026 agenda found).
- **30737 Highway 62** — EMPTY (Maynooth-area listings show other numbers only).
- **496 Wadsworth Lake Ln** — EMPTY (Wadsworth Lake is in Tudor and Cashel per listings; no
  hit for 496).
- **1648 O'Hara Rd, 1525 Queensborough Rd, 29 Spring St** — EMPTY.
