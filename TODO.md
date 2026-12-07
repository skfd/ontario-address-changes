# Operator TODO — ontario-address-changes

Tasks for the human operator, **open items only**, as of the last full update (2026-10-31)
unless an item says otherwise. Finished items, history and the full text of shortened items
live in [TODO-archive/](TODO-archive/), one file per section, linked under each heading.
When an item is done, move it there verbatim; don't leave it here ticked. The old
field-coverage appendix is [TODO-archive/field-coverage-appendix.md](TODO-archive/field-coverage-appendix.md).

## 1. Complete field selection for tracked cities

Closed (waterloo, lennox-addington, hastings, thunder-bay, brantford and leamington field maps;
the 2026-08-10 full/unit checks; elgin StrNum2; frontenac):
[TODO-archive/2026-11-27-s1-field-selection.md](TODO-archive/2026-11-27-s1-field-selection.md).

These cities are imported and tracking, but their field maps need a human decision:

- [ ] **waterloo — the key_field only covers 29% of the city.** Found 2026-08-10 while
  ignoring its coordinate duplicate. `ADDRESS_ID` is populated on 15,861 of 55,541 rows;
  the other 39,680 fall through to `synth_fields = ["full"]`, so the city runs on two
  identity regimes at once (`95099.0` vs `syn:d19669…`). Nothing is wrong today — 55,541
  distinct keys, zero collisions — but the day the city backfills `ADDRESS_ID` on the
  rest, all 39,680 switch key form and report as retired + re-added on one day. Two
  choices, both re-keying and neither retroactive: leave it and accept the risk, or set
  `key_field = ""` so the whole city synthesizes (uniform and immune, but it re-keys the
  15,861 today and gives up a stable id where the source does provide one). Note also the
  ids are stored float-formatted (`95099.0`, out of the shapefile), so a source switch to
  integer formatting re-keys those 15,861 by itself.
- [ ] **dufferin — `FULLADDY` disagrees with its own components on 857 rows (3.2%).**
  Found 2026-08-10. It is the mapped `full`, so it is what the reports display, and it is
  hand-maintained rather than derived: 359 rows carry a *different house number* than
  `STREETNUM` (many in runs where `FULLADDY` holds the neighbour's number — 713051 shown
  as 713053, 713053 as 713055, 713055 as 713057, the signature of a spreadsheet fill off
  by one row), 466 disagree on the street text (mostly styling — "30 SIDEROAD" vs "30TH
  SIDE ROAD" — but some name a different road outright: "10 SIDEROAD" vs "10TH LINE"),
  and 4 lost the separating space ("58744810 SIDEROAD"). The remaining 26,214 match.
  Re-measured 2026-08-20: grown slightly to 873 disagreeing / 363 number mismatches —
  the county is still hand-maintaining it, and the drift direction is worse, not better.
  Decide whether to keep publishing the county's string as-is, or unmap `full` and let
  reports compose "number street" from the cleaner components. Not urgent and not an
  identity risk (`key_field = "ID"`, and `full` is not in `synth_fields`), but it means
  ~1.3% of displayed dufferin addresses show a number that belongs to a neighbour.
- [ ] Spot-check low coverage — open a handful of the blank rows and judge: wrong
  column selected, or genuinely unaddressed points (towers, outbuildings)? Note the
  verdict in each TOML:
  All four listed (dufferin, elgin, brant, windsor) were checked 2026-08-10/08-20 and the
  verdicts are in the archive; the item itself was never ticked.

## 1b. Fields the sources have added since we last looked

All closed 2026-08-08 to 2026-10-16 (every new field was handled or an empty schema slot):
[TODO-archive/2026-11-27-s1-field-selection.md](TODO-archive/2026-11-27-s1-field-selection.md), §1b.

## 2. Find data sources for uncovered cities

**Places queue, consolidated 2026-10-16** (detail for each in the items below; this is
the order to work them):

| # | place | what | why now |
|---|---|---|---|
| 5 | Grey County | **tracked 2026-10-16** (grey 51k parcels, blue-mountains 10.5k pts, grey-assigned-addresses 1.7k), gated; licence ask still open | publish if the county grants one |
| 10 | Oxford, North Bay, Haliburton, Sault Ste. Marie, City of Peterborough | **tracked 2026-10-16, publish_reports = false**; licence asks still open | the gate holds publishing only now |
| — | Belleville, Northumberland, Kenora | still no machine-readable layer (re-probed 2026-10-30, unchanged) | quarterly re-probe, next ~2027-01-30 |

**Viewer-probe queue, 2026-12-05** ([priorart/viewer-probe.md](priorart/viewer-probe.md) has the
evidence; six onboarded that day: lakeshore, west-nipissing, temiskaming-shores, kapuskasing,
east-ferris, iroquois-falls). Every ready row is a CGIS SLIMS client the vault's `slims` access
pulls as is: clone `datasets/east-ferris.toml`, swap client, ids, counts and terms, baseline.
- [ ] Licence asks for the six (LICENSING.md, 2026-12-05 section): Lakeshore GIS, and the five
      CGIS municipalities (the lanark / timmins ask, same wording).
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

Closed rows, closed items and the August probe notes:
[TODO-archive/2026-11-27-s2-data-sources.md](TODO-archive/2026-11-27-s2-data-sources.md).
Still open inside them (as of 2026-10-31):
- [ ] Licence asks for the cities tracked gated at the end of October: Lanark County and
      Timmins (tracked 2026-10-31), Kingsville (tracked 2026-10-30, ask drafted 2026-10-31).
- [ ] west-parry-sound: the info@wpsgn.ca licence-scope question (§3) is open; NG911
      publishes no licence either.
- [ ] Watches from the 10-23 queue rows: leamington's layer was last edited 2025-07-08
      (watch that it moves); cambridge is also covered by waterloo-region (compare once
      that has a few weeks); haldimand's ADDR_PT holds house suffixes on 19 of 25 filled
      rows (a cleanup would be ~50 retire+add pairs).

**NAR units on our points: built back-office 2026-12-06 (DESIGN.md §7).** The build item is in
[TODO-archive/2026-12-06-nar-units.md](TODO-archive/2026-12-06-nar-units.md); the report is
`logs/nar-units.md` (`tools/nar_link.py`).
- [ ] **NAR releases as vault sources: parked.** address-vault's `Source` takes only
      GeoJSON/shapefile (`addressvault/sources.py` `_VALID_FORMAT`), and a release is a zip of
      CSVs, so this needs address-vault code (a CSV-zip format, a semi-annual schedule). Not
      widened into that repo. Meanwhile the zips are safe: `~/Code/postal-codes/data/raw/nar`
      holds all seven releases (2022 to 2026-06) and kk-backups copies them to R2 daily.
- [ ] **On each new NAR release** (semi-annual; next expected ~2026-12/2027-01): put the zip
      in `~/Code/postal-codes/data/raw/nar`, then `python tools/nar_import.py <zip>` and
      `python tools/nar_link.py`. Re-run `nar_link.py` after any city re-key or re-baseline.
      Not scheduled.
- [ ] **Decision: load the older releases?** `data/nar/nar.db` starts at 202412 (202412,
      202507, 202512, 202606; 202512 came from postal-codes, prototype-nar/data lacked it).
      2022, 2023 and 202406 are also in postal-codes and read fine; loading them means
      rebuilding the store from 2022 (`nar_import.py` refuses an older release): about 5 min
      a release (the four took 19 min on 2026-12-06), then `nar_link.py`.
- [ ] **Offsite backup grows by `data/nar/nar.db`** (several GB): `backup-offsite.ps1` sends all
      of `data\` to restic. The store is rebuildable from the release zips, which kk-backups
      already holds, so excluding `data/nar` would be reasonable. Owner's call; not changed.
- [ ] **Low NAR match rates (below 75%, 2026-12-06 run):** hastings 62%, kingsville 70%, lanark 71%,
      blue-mountains 72%, sdg 73%, prince-edward-county 74%, wellington 74% (grey-assigned-addresses
      4% is a partial layer). All are point layers, so `nar_units` stays true; likely street-name
      spelling gaps between their streets and the NAR's. Sample the NAR unit rows in their
      municipalities that have no `unit_link` row (nar.db) before adding vocabulary to `src/nar.py`.
- [ ] **The NAR stopped publishing ~18% of building points from 202507** (blank `BG_*`; 202412's
      `REPPOINT_*` covered all). At those buildings the nearest-point tie-break falls back to
      Structure. 202606's blockface point `BF_REPPOINT_*` could stand in for linking only. Not done.
- [ ] Toronto store sits ~17 m off the NAR in a constant direction (ours 6 m N, 16 m E,
      median over 1:1 pairs; kitchener 0 m). Check toronto's source CRS handling.

**2026-10-16 sweep onboarding, follow-ups** (24 datasets added, dufferin re-pointed to its address layer, LICENSING.md has the table):
- [ ] Confirmation asks, publishing already: ajax (does the site-wide OGL cover Civic
      Addresses item e48315e9?), tecumseh (may the County of Essex OGL license the Town's points?).
- [ ] Gated for no licence text, worth an ask: caledon, dryden, oshawa ("reference use only"
      claim unverified), vaughan, vaughan-ng911, grey x3, gorham-ware, oliver-paipoonge.
      **Asks drafted 2026-10-23** for all of these plus the gated five from August and
      leamington, with contacts off official pages: address-importer-friend
      `future-work/multi-city/license-contacts-todo.md` section E. New there: ajax's hub
      settings say "CC-BY-SA", not the OGL clone read on 10-16 - ask which applies.
- [ ] city-tune audit for each new city after two changed snapshots (classes, ignore_fields).
  The 2026-10-23 first pass (proposals for tecumseh, middlesex, west-parry-sound, all since
  applied in their TOMLs; a grey watch) and the look at four frozen sources (norfolk re-pointed 2026-10-23) are in the
  archive. Frozen sources still open:
  - [ ] **halton-hills: one-shot export** (all 21,900 rows created 2025-10-17). The town's
    `https://map.haltonhills.ca/awse/rest/services/eP/MapServer/0` has 21,902 and ~20
    differences, but no date fields to prove it is live itself. Re-probe its count and max
    OBJECTID (888,739 on 10-23) around **2026-11-06**; if it moved, re-point (street becomes
    `STR_FULL`, no unit column - parse from `ADDR_FULL`, `unit_from_full` precedent;
    GlobalID shared with the current layer, a key candidate). Ask gis@haltonhills.ca to
    refresh the (od) item meanwhile.
    **Re-probed 2026-10-30 (a week early): neither layer moved.** Candidate still 21,902 /
    max OBJECTID 888,739; AGOL item still 21,900, its editingInfo stamp 2025-11-28 (an
    overwrite, before tracking began). Draft map if it ever moves: number=STR_NUM,
    street=STR_FULL, unit parsed from ADDR_FULL, full=ADDR_FULL, classes status=ADDR_STAT /
    boundary=ADDR_COMM, ignore Latitude/Longitude. Next look: **2026-12-01** with cobourg.
  - [ ] **cobourg** — re-pointed 2026-10-31 (owner's call) to the town's live MapServer as a
    continuation, history kept. Left open: STATUS is a class candidate once a transition is
    seen; Roll_Num/RoutingStreetExtKey are ignore candidates once they churn. Never ticked;
    full text in the archive.
  - [ ] **amherstburg: unknown, likely batch-fed.** Its own edit layer; `Type` tags show
    monthly loads Sep 2024-Feb 2025, nothing tagged 2026; no alternative anywhere (Essex has
    no points). Watch to **2026-12-31**, then ask building@amherstburg.ca whether it still
    gets batches. Re-probed 2026-10-30: still 10,925, Type tags unchanged (newest Feb 2025),
    no editingInfo and no date-typed field, so liveness cannot be shown; date stands.
    north-bay re-read the same day: data stamp still 2023-04-24, frozen, 1 distinct pull.

**From the ontario-osm-data-sources portal sweep, 2026-10-16.** That repo graded every
address layer on every Ontario portal (`catalogue/layers/*.csv`, theme `addresses`); these
are the ones that change something here. Counts and dates probed live 2026-10-16.

All its items are closed (west-parry-sound, middlesex and elgin re-pointed 2026-10-16; Essex,
Grey and the member layers tracked) except two that came out of the elgin re-point:
  - [ ] **Elgin's OGL: take it to the wiki** (licence verdict agreed 2026-10-16). The OSMF
        self-service route, as for the six self-listed 2026-10-12: diff the hub's "Open
        Government Licence - County of Elgin" against the Ottawa Open Data Licence 2.0 into
        `ontario-osm-data-sources/licences/elgin/verdict.md`; if the only differences are
        locality, venue, PII or records definitions, add an OSM wiki Contributors entry,
        email legal-questions@osmfoundation.org, and move the toml to `green-self`
        (LICENSING.md and the import queue's parked list follow). If not a pure variant, it
        goes in the LWG follow-up instead. Cite the hub site item (`5fa753ff…`) as the
        licence source - the layer's own item carries no licenseInfo.
  - [ ] **Watch for an `Elgin_Civic_Numbers_2027`.** The service is named for the year; if
        the county publishes next year's as a new service and freezes this one, the 90-day
        source-stale issue is the signal, and the fix is another re-point (this time with
        history, so a flagged switch day as for lambton 2026-09-15, not a fresh baseline).

Cities/counties with no working source (full reasons in `skipped.toml`, shown on the
landing page). ArcGIS Online search is exhausted for all of these — next steps are
human ones: browse each municipality's own open-data/GIS page, check provincial
portals (geohub.lio.gov.on.ca), or email the GIS department.

- [ ] Dead endpoints — re-probed 2026-08-20, and the picture flipped: **6 of 8 have a
  live, verified address layer again** (every URL below probed with a field-list read
  and a returnCountOnly count). Each recovered one is now an onboarding decision
  (licence + city-tune pass), not a search problem:
  - Closed, in the archive: simcoe, oxford, haldimand, middlesex, cobourg, west-parry-sound.
  - [ ] Belleville — **still no points** (re-probed 2026-12-05: 74 services; the only civic
        addresses are on `Revised_Taxation_Rate_Areas_Parcels/33`, frozen 2025-01, with an
        owner-derived code - see the viewer-probe queue). Old server's services root is empty (and its
        TLS cert is broken); the city now has an AGOL org (`BellevilleGIS`, hub
        `opendata-bellevillegis.hub.arcgis.com`, ~60 public services) but no address
        layer in it. Hastings County's `CivicAddresses` does NOT cover Belleville
        (separated city; its MUNICIPALI codes are all rural townships).
  - [ ] Northumberland County — server back (`/arcgis` moved to `/server`) but the full
        service sweep shows roads/parks/wards only — **no address layer.** (Cobourg
        below now partially covers the county.) Re-probed 2026-10-30: unchanged; the AGOL
        org's `Parcel_Fabric_2025` (6,437 polygons, one lower tier, STREET_NUM/STREET_NAM)
        is the only fallback and not worth it.
- [ ] No public address layer found at all — hunted again 2026-08-20 (muni portals,
  hubs, org sweeps, Ontario GeoHub), and **8 of the 14 now have a verified source**
  (each probed live: field list read + returnCountOnly). One provincial fact settled
  on the way: LIO's Address Point data class is NOT on the open GeoHub (only ORN
  road ranges); it sits behind OGDE licensing, so no provincial layer can cover
  these municipalities.
  - Closed, in the archive: perth, halton-hills, prince-edward-county, innisfil/collingwood,
    north-bay, stratford, amherstburg, haliburton, lanark, timmins, grey, owen sound,
    brockville, and the CGIS SLIMS source type (built 2026-10-31).
  - [ ] Essex County — still nothing county-wide (re-probed 2026-10-30: hub 120 datasets,
        cwserver OpenData 5 services). Amherstburg, tecumseh and leamington are tracked.
        **Kingsville tracked 2026-10-30, gated (10,269 rows); ask drafted 10-31.** Was: the county org's `MESH_WFL1/FeatureServer/0`
        "KingAddress_Sep25" (item 72dcf35a…, owner rpalmini_kingsville, public): 10,270
        points, CIVIC/HOUSE_NO/STREET, last edited 2025-10-28, no licence - a dated
        snapshot inside a staff working map, so a vault-only onboarding (it would sit
        frozen until the next drop) or an ask to Kingsville for the live layer. **Lakeshore
        tracked 2026-12-05** (its own server, behind the county-hosted Geocortex viewer).
        Essex has a clean parcel fallback (viewer-probe queue above). LaSalle and Pelee:
        nothing.
  - [ ] Kenora — still nothing: city org live (13 public services), no address or
        parcel-address layer. Re-probed 2026-10-30: unchanged.
- [ ] Special cases — need a decision, not a search:
  - Closed, in the archive: norfolk, sault-ste-marie, amherstburg.
  - [ ] **City of Peterborough** — licence CHANGED (checked 2026-08-20): the Address
        item now carries custom "Open Data Terms of Use" instead of the old blanket
        proprietary label — but the grant is to "copy and use the **unmodified** Open
        Datasets"; no modification right, so publishing *derived* diff reports is
        still not clearly licensed. Keeping it skipped is defensible; skipped.toml
        detail updated. Ask the city if it ever matters — the County layer's own terms
        turned out restrictive too (§3), so "leave it to the County layer" is no
        longer the easy answer it was.

## 3. Licence review

Closed: the 2026-08-20 hunt of all 15 unidentified licences (open, none, and the restrictive
sdg / renfrew / peterborough-county gate) and the custom-terms read:
[TODO-archive/2026-11-27-s3-licence-review.md](TODO-archive/2026-11-27-s3-licence-review.md).

- [ ] NEW follow-ups out of the review: ~~decide the sdg / renfrew /
  peterborough-county publishing question~~ (decided + implemented 2026-08-20 —
  gated, see above); optionally send permission asks to those three counties so the
  gates can lift; ~~add the five newly-found OGL variants (frontenac, leeds-grenville,
  lennox-addington, milton, windsor) to the drafted LWG variant-review email
  (gist in LICENSING.md) and send it~~ (2026-10-11: the email went out covering
  the original six — date not recorded, no reply yet; these five and the rest
  are being evaluated for the OSMF self-service route, see LICENSING.md Yellow);
  optionally add the burlington/london terms-URL
  pass-through to their report pages; ~~optionally re-point milton and windsor at
  the URLs their open licences literally cover~~ (2026-10-12: windsor re-pointed,
  with barrie and leeds-grenville; milton deferred, reasons in milton.toml).

## 3b. Monthly articles

September 2026 is written for all 44 publishable city-months (11 quiet, 33 researched)
and live, unlisted, at <https://skfd.github.io/ontario-address-changes/articles/>. The
two items after the review wait on it: a style change found there should land before
70 more pieces are written in the old style, and before the pieces get a public link.

- [ ] **Review the style of the September pieces.** Compare the two batches, which
  were written by different models. Barrie, Brampton, Brant, Brantford, Bruce and
  Burlington (and Toronto) came from the default model, which fanned out parallel
  research agents: longer, 10-28 sources in each research note. Cornwall through York came from Opus 5.5
  after the default model ran out of usage credits on 2026-10-23: one research pass,
  shorter, mostly 1-10 sources (York 14). Quiet months (e.g. Amherstburg, Windsor) use a fixed
  shape from `tools/article_quiet.py`. House style lives in
  `.claude/skills/monthly-article/references/house-style.md`; changes go there so
  every later run picks them up.
- [ ] **After the review: decide on backfilling July and August 2026** for the cities
  other than Toronto — about 36 city-months each, 5 quiet each, so roughly 70
  researched pieces at 2-25 min apiece. Each plan session window allowed 1-6 before
  the limit stopped the batch, so this is several days of plan usage competing with
  every other session. Run one month at a time:
  `.\monthly-article.ps1 -Month 2026-08 -MaxClaude 40 -BudgetMinutes 420` (add
  `-Model claude-opus-5-5` if the default model is out of credits). The batch stops
  cleanly at a limit and resumes where it left off on the next run.
- [ ] **Re-check three September pieces after the 2026-10-24 render.** The dedupe tie-break
  and muskoka's key change moved their numbers: greater-sudbury "54 location edits" -> 7
  (gross significant 47 -> 18, net 17 -> 16), muskoka "95 location edits against 87 net" ->
  87/87, brampton net significant 29 -> 33, gross 59 -> 63 (agent's estimates; take the
  numbers from the re-rendered pages). The monthly-article skill covers "update an article
  after a re-render changed the numbers".
- [ ] **After the review: link the articles from the landing page.** The link belongs
  in `templates/cities.html` (`docs/index.html` is regenerated every render), the way
  the prior-art comparison is linked; it shows on the next daily render. Until then the
  pages are reachable only by URL.

## 4. Periodic / ops chores

Closed and history (backups deleted 2026-10-23, the flaky-sources plan built 2026-10-16,
kingston, the retracted frozen list, the 2026-08-20 tuning pass, the 2026-09-08 render fix):
[TODO-archive/2026-11-27-s4-ops.md](TODO-archive/2026-11-27-s4-ops.md).

- [ ] **Brampton property class: revisit around 2027-01-04 (decided 2026-12-04).**
  `PROP_CODE_DESC` is tracked with value groups (DESIGN.md §6 "Gaps"): a change between
  groups is news, a change within a group is not. Look at a month of cross-group moves and
  decide whether residential -> commercial condo inside a reassessment batch (2026-11-22:
  Low Rise MultiResidential Apt -> Commercial Condo, 68 rows; Industrial -> Commercial
  Condo, 146) is news or a recode, then adjust the groups.

- [ ] **Wellington: revisit around 2026-12-10 (decided 2026-12-03: wait).** On 2026-11-30
  13:59 the county's `Wellington_County_Base_Data_view` dropped every street field
  (`WC_FullNam`, `WC_Number`, `WC_Name`, `WC_Dir`, `WC_Prefix`, `WC_Suffix`, `WC_Sign`,
  `RoadClass`, `UrbanCentre`); it serves only `Address` (the number), `Unit`,
  `Municipality`, `OBJECTID`. The schema was edited again 2026-12-02 14:13, so the county
  may still be mid-change. No other layer in the org has street names (`Address_Points`:
  number only, last edited 2025-12-31). The guard refuses every pull, so the store is
  intact at snapshot 147 and the run is not slowed (known outage from 2026-12-03). GitHub
  #102. If the names are back, nothing to do: the block clears by itself. If not, the
  options were: pause (`enabled = false`), a numbers-only re-baseline, or attach street
  names from `Non_Segmented_Roads` by nearest segment.
- [ ] **Middlesex: county notified 2026-12-03 (contact form, to A. Colesberry); revisit around 2026-12-10 (decided
  2026-12-03).** Down since 2026-11-23 (GitHub #92). Not the source: the utility.arcgis.com
  proxy behind `data_url` (AGOL item f4dd79bdd35a456c87c0c20668138c05) answers "Unable to
  generate token with the credentials provided with username: acolesberry" for
  gis.middlesex.ca, and all five municipal Address Points proxies (owner cstavina2) fail
  the same way. gis.middlesex.ca itself is token-only (499), so there is no public way
  around it; the 2023 hosted export is frozen. A credentials fix on their side. Contact: the
  form at https://www.middlesex.ca/departments/planning-development/contact-planning,
  recipient Alexandra Colesberry (GIS Specialist, owns the items). Costs the run ~35 s/day
  (quick probe); #92 closes by itself on the first good pull, which catches up everything
  changed meanwhile. If still down by mid-December: pause (`enabled = false`).
- [ ] **Leftover store backups in the home folder** (as of 2026-10-23):
  `ontario-db-backup-2026-10-16-*`, `-2026-10-20-*` and `-2026-10-23-*`, droppable once a few
  clean imports land on top. The list and the restore note are in the archive.
- [ ] **Source reliability review 2026-10-16** — every failed vault pull over 90 days,
  bucketed (down, chronic, one-offs, frozen). Never ticked; the one bucket needing a hand was
  west-parry-sound, re-pointed 2026-10-16 (§2). Buckets in the archive.
- [ ] **Observe the failure-reporting split — review 2026-08-17.** Never ticked; its open
  question (escalate a city failing N days?) was decided and built 2026-10-16: N = 3, then
  a `source-down` issue. The checklist is in the archive.
- [ ] **Re-probe `skipped.toml` quarterly** — endpoints come back or migrate
  (5 of 5 originally-dead cities were eventually recovered via ArcGIS Online).
- [ ] **Revisit Orangeville and Hanover as their own datasets, around 2027-10.** Both
  publish live layers that OpenAddresses reads (Orangeville `gis.orangeville.ca/arcgis/
  rest/services/Location/SiteAddress/MapServer/0`, OGL-Orangeville; Hanover
  `gis.grey.ca/server/rest/services/Public/Service_HanoverAssets/FeatureServer/16`).
  Declined 2026-10-22 because our county layers already hold them in full (dufferin 106%,
  grey 109% of the NAR's locations; `priorart/report.html`). Re-check two things: whether
  the municipal layer moves on a different **cadence** than the county's (it may be the
  upstream the county copies from, so changes would show here first), and whether its
  **data differs** (rows, units, suffixes, fields) from the county's rows inside the town.
  A one-off pull of each into a scratch store and a diff against the county rows covers both.
- [ ] **Import refusals never escalate (found 2026-10-23).** Peterborough's pull was
  refused all three attempts on 10-23 (29,062 of 34,096: a publisher-side partial reload,
  whole again by 20:00 the same day; vault verdict `artifact`, signature added to the
  data-integrity skill's `corrupt-pulls.md`). It fixes itself on the next pull. The gap it
  showed does not: `failure_streaks()` counts only vault jobs `failed`/`refused`, and the
  vault logged this pull `done`; the refusal lives only in this repo's `blocks` table, and
  `run.py` `_split_known_outages` treats an import refusal as having no streak. So a layer
  that stayed short would fail the run every day forever and never open a `source-down`
  issue: the west-parry-sound blind spot again, through a different door. Fix: count
  consecutive pull days with an active block toward the same N = 3. Also, `active_block`'s
  docstring and `corrupt-pulls.md` call the block's "3 attempt(s)" days; it is three tries
  inside one run. Check 10-24: `health.py --blocks --city peterborough` should be empty.
- [ ] **Watch the daily scheduled task** — check `logs/` and that the site commit/push
  ran. `addressvault report` is the first command (per-city-per-day: checked, unchanged,
  failed, or no attempt); `health.py --blocks --runs` is the project-side second.
  Older status notes (2026-07-31, 2026-10-16) are in the archive.
- [ ] **A Windows Update restart skips the day silently — diagnosed 2026-08-12, left
  unfixed by choice.** Found while checking why 08-12 had no run at all: no `runs.csv`
  row, zero lines in `update.log`, no vault snapshots pulled, and the task itself
  reporting `LastRunTime = 08-11 12:00` with `NextRunTime = 08-13 12:00`.
  The cause (`LogonType: Interactive`) and the fix options that don't wake the machine are
  in the archive.
- [ ] **Watch for more `index.lock` publish failures — observing, deliberately not fixed.**
  The manually-triggered 08-12 run updated all 42 cities cleanly and then lost the publish
  to a 0-byte `.git/index.lock`: `git add docs` failed, so nothing was staged, committed or
  pushed, and the run ended `publish-failed` with the site a day stale. Recovered by hand
  the same evening (`e22515ad`) — the lock was removed and the run's own `docs/` output
  committed unmodified.
  Unchanged until there are more cases (someone was running git in the repo during that one
  run). The reasoning is in the archive.

## 5. Hand to coding agent when convenient

Closed (the diff-boundary render fix 2026-10-19, streaming import, null literals, touching
spans, lambton era replay, the August normalize fixes and pull guards):
[TODO-archive/2026-11-27-s5-code-fixes.md](TODO-archive/2026-11-27-s5-code-fixes.md); the
vault TLS-certificate wait (2026-12-02): [TODO-archive/2026-12-02-vault-tls-wait.md](TODO-archive/2026-12-02-vault-tls-wait.md).

Code fixes found during the audits. Every one of them changes payload hashes → a
one-time "modified" spike, so batch them:

- [ ] **Audit what the importer's dedupe drops, per city (found 2026-10-20).** Never ticked.
  All 78 pulls swept 2026-10-23. sdg, windsor and ajax were fixed, and the deterministic
  tie-break and muskoka's key change landed 2026-10-24. Left open: durham's 11 hidden
  addresses (MXADDRESSCODE shared by unit/suffix siblings), to report upstream rather than
  re-key 253k rows. The full item is in the archive.
- Parked: an incremental render (only the pages whose content changed). Nothing forces it
  since the 2026-10-19 diff fix brought the render under two minutes (archive §4 and §5).
