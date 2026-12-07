# TODO §2 - viewer-probe queue items closed 2026-12-07

Moved verbatim from TODO.md §2 ("Viewer-probe queue, 2026-12-05"). Outcome, 2026-12-07:

- cgis.com same-host check: the parallel daily run could have had several cgis.com pulls in
  flight at once; run.py now chains SERIAL_HOSTS (cgis.com) into one worker with a 5 s pause
  between pulls (b7e58fd61, tests/test_serial_hosts.py).
- Ready rows: all 21 onboarded (3b0b35f58); South River's 42 collisions are exact duplicate
  unnumbered points, dropped at import (764 -> 722).
- Not ready: Huron Shores onboarded with number = `address_with_qualifier` (2e20930ed).
  Kearney and Armstrong stay open in TODO.md §2 with what is wrong.
- Parcel fallbacks: owner said onboard; essex, espanola, red-lake and a county-wide
  renfrew-parcels (for Deep River and Head, Clara & Maria) tracked vault-only with
  nar_units = false (7ffc8b82b). Belleville and Fort Frances stay listed only.

Journal: journal/2026-12-07-viewer-probe-onboarding.md.

---

- [ ] **Before working the ready rows:** cgis.com now serves 7 tracked sources and would serve 28.
      Check whether the daily run's parallel workers can hit one host at once (each CGIS pull is
      a ~1 MB viewer page plus two exports) and serialise same-host pulls if so.
- [ ] **Ready, biggest first** (client: civic id / parcel id, points, join): Cochrane 59764/59768
      2,600 99.1%; Callander 90348/90332 2,332; Magnetawan 51292/51678 2,454; Atikokan
      51712/51710 2,115 90.8%; Powassan 85292/87132 1,632; Bonfield 98102/99756 1,390; Armour
      43388/90372 1,591; Mattawa 79288/79290 872; Strong 35544/94620 1,223; McMurrichMonteith
      92650/94728 1,014; SmoothRockFalls 79296/79294 727; Chisholm 34702/98464 787; BurksFalls
      42594/98548 522; Ryerson 99194/99290 892; Papineau-Cameron 90370/90368 826; SouthRiver
      51550/51542 764 (42 synth collisions - check identity first); Moosonee 39122/94614 698;
      Sundridge 45414/98470 667; Chapple 58542/95070 415; Calvin 103788/103786 396; Joly
      95120/98082 313.
- [ ] **Not ready, small code or config first:** Kearney (civic 1632 joins 0% to Parcels 51386 -
      try CPAL Address Search 51384); Huron Shores (number is in `address_with_qualifier`, not
      `street_number`); Armstrong (columns `address_street_number` / `address_formatted` - the
      fetcher needs a column-name option).
- [ ] **Parcel fallbacks, owner decision** (no point layer exists; parcels carry the civic
      address). Clean, no personal data: Essex `EssexGE/MapServer/26` (9,682), Espanola
      `parcel_3_view` (2,744), Red Lake `WebOwn_GeneralDispView` (3,284), Deep River and Head,
      Clara & Maria from Renfrew `CountyPublic_PropertyParcelData` (roll prefixes 4796 / 4798).
      Not candidates as they stand, because a pull archives every column: Belleville (owner-
      derived VADIM code, frozen 2025-01), Fort Frances (frozen 2022-03).
