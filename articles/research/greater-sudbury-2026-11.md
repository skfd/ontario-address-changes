# Research notes: Greater Sudbury, November 2026

Window 2026-10-24 -> 2026-11-28 (net), 13 snapshots, 30 pull days, none failed.
Store facts below were read from `data/greater-sudbury/greater-sudbury.db` (net diff of
snapshot 125 vs 159, plus per-row spans).

## Store findings (verified)

- **Wanapitei Lake Island, 28 Nov.** Nine numbered points arrive (16, 70, 132, 173, 213, 239,
  363, 413, 431), with an empty community field. The same snapshot retires five unnumbered
  points on the same street, also emptying their community ("Sudbury"). Nearest retired point to
  each new number: 431 -> 5 m, 173 -> 9 m, 363 -> 10 m, 413 -> 13 m, 239 -> 16 m; 16, 70, 132
  and 213 have no unnumbered point within 50 m. All in one cluster around 46.694 N, 80.707 W.
  Identity keys 112841-112849 consecutive. The street's other ~30 unnumbered points, elsewhere
  on the lake, are untouched. (After the window, 1 Dec: four of the new numbers move onto the
  retired points' exact coordinates and six "Suite" points are retired as unit points under
  173, 239, 363 and 431 appear - December's story, not November's.)
- **495 O'Neil Drive West, Garson.** Unnumbered "O'Neil Drive West" point retired 20 Nov; 495
  arrives the same day at the same coordinates.
- **Val Caron, 27 Nov.** A record with no number, no street and no status arrives about 24 m
  from 595 Dominion Drive, which arrives the same day.
- **304 Caroline Street / 304 Axeli Road, Wanup.** 304 Caroline Street appears 19 Nov
  (Active), is Retired on 25 Nov as 304 Axeli Road appears 26 m away. Every other Caroline
  Street number on file (1, 10, 14, 17, 18) is in Whitefish; Axeli Road's are in Wanup. On
  1 Dec, 304 Axeli moves onto Caroline's exact point. Counts as 2 of the 33 additions.
- **450 Notre Dame Avenue, 4 Nov.** 3 new named points (Community Living, Canada Post
  [Government], Exploration Services); 8 existing points renamed (e.g. Canada Post ->
  Rehoboth Beauty Supplies, Laurentian Business Products -> Rush Fitness, Domino's Pizza ->
  The Salvation Army, Afro-Caribbean Food Store -> Domino's, Exploration Services -> Subway,
  Be-You-Tiful You -> Pop's Cannabis Co., Pita Land / Milkcow Cafe -> Innov8 Office Solutions,
  Pawsitive Grooming -> Pita Land); one retired point revived as Cut N Shine. 14 points at 450
  at month end. Same day 1159 Kingsway: The Leprechaun Ltd. -> Remax Crown.
- **Regent/Paris/Long Lake, 25-26 Nov.** 20 points relabelled in two snapshots: 1650-1788
  Regent St, 1755-1877 Paris St, 2015 B-2031 Long Lake Rd. Freshii leaves 2015 B Long Lake and
  takes 2031 (was Purifiner) on 26 Nov. 1935 Paris Street (CML Health Care) retired 26 Nov.
  Rush Fitness also replaces 24 Hour Fitness Centre at 1652 Regent.
- **370 Lorne Street, 5 Nov.** Both named points, Auto Boss and U-Haul Rental Office, retired.
  391 Lorne loses Shell and Sudbury Auto Glass; 633 Lorne loses Auto Body, Central Printers
  -> Mike's Countertop Shop (7 Nov).
- **375 Regent Street, 5 Nov.** "Cemetery" -> "Eyre Cemetery".
- **Doubles resolved.** 84 Hennessey Road (Whitefish) had two Active records; one retired
  4 Nov, the other moved 26 m. 4548 Notre Dame Avenue (Hanmer) had two; one retired 28 Nov.
- **Status.** 11 records went Active -> Retired (5 island, 84 Hennessey, 2 x 370 Lorne, O'Neil
  Dr W, 1935 Paris, 4548 Notre Dame), 1 Retired -> Active (450 Notre Dame, Cut N Shine).
  The brief's `status: 5` counts only rows where status was the sole significant change
  class; the 11 is from the store.
- **Units.** 11 unit records: Apartments at 512 White Ave, 657 Jupiter Crt, 2106 South Shore
  Rd, 1616 Fourth St (Val Caron), 1320 Hawthorne Dr (4 Nov); 4085 Municipal Road 80,
  1920 Gravel Dr, 1462 Urbandale St (Val Therese), 131 Black Lake Rd (Lively) (28 Nov); a Suite
  at 1736 Grassy Lake Rd (Whitefish) and a Mobile Home at 105 Gibson Rd (Lively), 28 Nov.
  No unit numbers on any.
- **Moves.** 4671 Lammi's Road (on file since 16 Oct) moved 253 m on 28 Nov. 20 location
  changes over the 10 m floor (`location_min_move_m = 10`).

## Outside sources

| Entity | Found | URL | Confidence |
|---|---|---|---|
| Wanapitei Lake Island | Nothing on these numbers or on why. City page on the lake exists; nothing on island addressing. | https://www.greatersudbury.ca/play/beaches-and-lakes/lakes/local-lake-descriptions/lake-wanapitei/maps-of-lake-wanapitei/ | Silent on the event |
| Island addressing in general | Provincial best-practice guide (via search summary) recommends shore numbers for water-access islands; not confirmed that Sudbury follows it. 2005 Sudbury street-naming presentation sets odd/even sides. | https://www.grandsudbury.ca/content/div_councilagendas/documents/Street%20Naming%20Committee%20Presentation%20-%20Nov%2021-05_rev.pdf | Not used: doesn't explain the event |
| Paul Ayotte Insurance -> Westland Insurance (1788 Regent) | Westland acquired Paul Ayotte Insurance Brokers effective 1 Aug 2025, Sudbury branch included. | https://www.westlandinsurance.ca/news/westland-insurance-acquires-paul-ayotte-insurance-brokers-ltd/ | High; label trailed ~16 months |
| Canna Cabana (2019 Long Lake Rd) | Leafly lists Canna Cabana Sudbury at 2019 Long Lake Rd Unit B. | https://www.leafly.ca/dispensary-info/canna-cabana---sudbury | Medium (directory); no opening date |
| Eyre Cemetery (375 Regent) | City cemetery page exists; Find a Grave gives 385 Regent St. | https://www.greatersudbury.ca/live/cemetery-services/eyre-cemetery/ | High that it is the City's Eyre Cemetery |
| Morcom / NetCentral (1760 Regent) | Nothing linking them. | - | Silent |
| Rush Fitness (450 Notre Dame, 1652 Regent) | Nothing found in Sudbury. | - | Silent |
| 370 Lorne St (Auto Boss, U-Haul) | Nothing. | - | Silent |
| 450 Notre Dame Ave plaza / Canada Post | Nothing on the plaza or the post office there. | - | Silent |
| 304 Caroline / Axeli, 495 O'Neil Dr W, 4671 Lammi's Rd | Not searched beyond the store; small rural numbers. | - | - |
