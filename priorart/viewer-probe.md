# Behind the viewers: address layers for the viewer / on-server gap municipalities

Probed 2026-12-05 (read-only, anonymous; no logins, no tokens, no terms accepted on the owner's
behalf). Scope: every municipality in `priorart/cache/gaps.csv` whose sibling-catalogue reach was
`viewer` or `on-server` (50, plus St Thomas and Hamilton Township, which `gaps.py` counts as
`layer`: 52 rows below), plus a cheap sweep of the 99 `none` ones as CGIS SLIMS clients,
which found six more. Journal: `journal/2026-12-05-viewer-probe.md`.

**Updated 2026-12-07** (owner's answers; `journal/2026-12-07-viewer-probe-onboarding.md`): the
21 ready CGIS clients and Huron Shores are onboarded, and so are the clean parcel fallbacks for
Essex, Espanola, Red Lake, and Deep River with Head, Clara and Maria (one county-wide
`renfrew-parcels`). Kearney and Armstrong stay queued in TODO.md §2. Belleville and Fort
Frances stay listed only.

## What the viewers turned out to be

- **CGIS "publicmaps" (SLIMS Viewer)** - 28 of the 52 point at cgis.com. The SLIMS clients
  publish a "Civic Addresses" dataset with a whole-file geobuf export on the public API
  (`/api2/public/<client>/geometry/<id>.geobuf`), which the vault's existing `slims` fetcher
  pulls (all but Kearney as is) and joins to the client's parcel dataset for the address string (the timmins /
  lanark route). 23 of the 27 are SLIMS clients with civic points; Blind River is a SLIMS client
  without one; Trent Hills, Perry, Neebing and Black River-Matheson are still on the legacy
  CommunityPAL (`cgis.com/cpal`, ASP.NET, no export) - no SLIMS client under any spelling tried.
- **Geocortex** - Lakeshore and Essex (both hosted by the County of Essex at
  gisweb.countyofessex.ca) expose their site config at `.../REST/sites/<site>/map?f=json`, which
  names the backing ArcGIS servers. Prescott-Russell (alacarte.prescott-russell.on.ca) proxies a
  token-gated map server; nothing is listed anonymously. Dead end for all 8 UCPR members.
- **VertiGIS Studio** - Renfrew County's public viewer is AGOL app b723782c..., web map
  693db19b...; its layers are on the county org already in the catalogue.
- **CartoVista** - St Thomas (cmap2.stthomas.ca). Proprietary WebPortalServices / DataServices
  calls; the one public map ("St Thomas Public") sits behind a terms-and-conditions Accept. Not
  accepted, not probed further; nothing the vault can pull either way.

Verdicts: **onboard** (done; dated 12-05 or 12-07), **ready** (point layer verified, queued in TODO.md),
**fallback** (parcels carrying civic addresses only - owner decision), **dead** (nothing
pullable), **skip** (covered elsewhere).

## Findings

Counts and edit dates as read 2026-12-05. CGIS counts are points after the vault fetcher's
MultiPoint explode; "join" is the share of civic rows that found a parcel `location`.

| Municipality | NAR rows | Viewer | Backing service / layer | Count | Edited | Licence | Verdict |
|---|---:|---|---|---:|---|---|---|
| Belleville | 26,923 | AGOL org BellevilleGIS (no public viewer of its own) | services2.arcgis.com/l8GRYtTYXpMUcOYV: no address points in 74 services. `Revised_Taxation_Rate_Areas_Parcels/FeatureServer/33` carries VADIM_STREET_NUMBER/NAME (plus VADIM_CLIENT_CODE, an owner-name-derived code); `Parcel_Year_Built_MPAC_Structure_Data/1` carries owner names | 20,765 parcels | data 2025-01-23 | Hub disclaimer: personal non-commercial use | fallback (owner-derived code in the row; frozen) |
| St Thomas | 20,169 | CartoVista cmap2.stthomas.ca/CartoVistaServer/maps/view | proprietary DataServices; map behind a terms Accept | - | - | site disclaimer | dead for the vault; lead: Thames Valley DSB `addresspoints-20220127v4` (Jan 2022 merge, no licence) |
| Lakeshore | 16,206 | Geocortex maps.lakeshore.ca -> gisweb.countyofessex.ca LakeshorePortal `Cloud_Public` | gis.lakeshore.ca/arcgis/rest/services `Fire/FireFieldMap/MapServer/10` "Address Point" (same rows: `Other/FindPollingStation/MapServer/1`; `Geocortex/GeoEss_REST_Secured/MapServer/170`, the service the public site loads, 504s on query) | 16,789 | 2026-12-04 | none published | **onboard** `lakeshore` |
| Clarence-Rockland | 11,347 | Geocortex alacarte.prescott-russell.on.ca | token-gated; public site shows parcels only | - | - | - | dead |
| Essex | 9,584 | Geocortex maps.essex.ca -> gisweb Essex `Public` | gisservices.countyofessex.ca `Essex/EssexGE/MapServer/26` "Essex Assessment_light" (ARN + CIVIC only). Points: only `Essex_Fire_Mobile/MapServer/7` trailer-park/condo (1,352). `EssexGE/25`, `Essex_Fire_Mobile/8` join owner names. `Planning/CoastalResilience/MapServer/101` "Address Pts" is a Leamington-only coastal-study geocode (10,760 there, 0 in Essex or LaSalle) | 9,682 parcels | not stamped | none published | **onboard** `essex` (parcels, 12-07) |
| Russell | 8,523 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Port Hope | 8,141 | Northumberland servers | - | - | - | - | skip: pvnc covers |
| Kenora | 7,847 | kenora.maps.arcgis.com | services1.arcgis.com/JRuvhl3gJt1CdF2J `Ownership/FeatureServer/0`: roll numbers only | 9,861 parcels | 2026-06 | none | dead (no address) |
| West Nipissing | 7,676 | CGIS publicmaps `WestNipissing` | civic 53738 joined to Parcel Boundaries 53734 | 7,933 (100% join) | 2026-08-18 | CGIS disclaimer only | **onboard** `west-nipissing` |
| Trent Hills | 7,235 | CGIS CommunityPAL (legacy) | no SLIMS client | - | - | - | skip: pvnc covers |
| Elliot Lake | 6,533 | AGOL ELITManagement | services3.arcgis.com/3oVuPoDaR22gwCRu: 3 zoning/OP services, property fabric lines only | - | - | - | dead (no address) |
| Hawkesbury | 5,771 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Brighton | 5,696 | Northumberland servers | - | - | - | - | skip: pvnc covers |
| The Nation | 5,682 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Hamilton (Township) | 4,708 | - | the `on-server,own` reach is gaps.py matching the City of Hamilton by name | - | - | - | skip: pvnc covers |
| Temiskaming Shores | 4,676 | CGIS publicmaps `TemiskamingShores` | civic 13206 ("Aims_TemiskamingShores_CivicAddresses") joined to Parcel Boundaries 99280 | 6,539 (93.1%) | 2026-10-07 | CGIS disclaimer only | **onboard** `temiskaming-shores` |
| Kirkland Lake | 4,376 | none of its own (links provincial LIO viewers) | not a CGIS SLIMS client | - | - | - | dead |
| Alfred and Plantagenet | 4,337 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Kapuskasing | 4,326 | CGIS publicmaps `Kapuskasing` | civic 103662 joined to Assessment Parcels 107064 | 3,526 (100%) | 2026-11-24 | CGIS disclaimer only | **onboard** `kapuskasing` |
| Fort Frances | 4,040 | toff.maps.arcgis.com (private org) | services3.arcgis.com/9ouU7arjjeTIH2K0 `Fort_Frances_Infrastructure/FeatureServer/13` Property_Lines, ADDRESS + STREETNAME | 3,806 parcels (3,374 numbered) | 2022-03-04 | none | fallback (frozen since 2022) |
| Champlain | 4,023 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Espanola | 2,564 | AGOL WAB espanola.maps.arcgis.com | services5.arcgis.com/hBzKXYlsDR65jdAs `parcel_3_view/FeatureServer/0`, Location only | 2,744 parcels (2,702 with Location) | 2026-07-22 | none | **onboard** `espanola` (parcels, 12-07) |
| East Ferris | 2,180 | CGIS publicmaps `EastFerris` | civic 49684 joined to Parcels 49682 | 2,962 (99.8%) | 2026-06-24 | CGIS (no disclaimer text on page) | **onboard** `east-ferris` |
| Iroquois Falls | 2,101 | CGIS publicmaps `IroquoisFalls` | civic 60404 joined to Parcels 60402 | 3,706 (83.2%) | 2026-09-01 | CGIS (no disclaimer text on page) | **onboard** `iroquois-falls` |
| Deep River | 1,983 | Renfrew VertiGIS (renfrewcounty.geocortex.com) | county `SiteStructureAddressPoint` has no Deep River rows (A3); `CountyPublic_PropertyParcelData/FeatureServer/1` roll prefix 4796 (Street_Num, Street_Name, no owner) | 2,066 parcels (1,898 numbered) | 2026-11-03 | county Hub: no redistribution without permission | **onboard** `renfrew-parcels` (county-wide, 12-07) |
| Casselman | 1,802 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Red Lake | 1,779 | gisportal.redlake.ca (0 public items) | arcgis.redlake.ca:6443 `Property` folder: token required. `Hosted/WebOwn_GeneralDispView/FeatureServer/0` addr_civic + roll + disposition | 3,284 parcels | 2026-03-17 | none | **onboard** `red-lake` (parcels, 12-07; 3,280 after 4 duplicates) |
| Callander | 1,772 | CGIS publicmaps `Callander` | civic 90348 joined to Parcel Boundaries 90332 | 2,332 (100%) | 2026-08-19 | CGIS disclaimer only | **onboard** `callander` (12-07) |
| Blind River | 1,644 | CGIS publicmaps `BlindRiver` | 10 datasets, no civic or parcel dataset | - | - | - | dead |
| Magnetawan | 1,609 | CGIS publicmaps `Magnetawan` | civic 51292 joined to Parcels 51678 | 2,454 (100%) | 2026-12-04 | CGIS | **onboard** `magnetawan` (12-07) |
| Perry | 1,568 | CGIS CommunityPAL (legacy) | no SLIMS client | - | - | - | dead |
| East Hawkesbury | 1,533 | Prescott-Russell Geocortex | token-gated | - | - | - | dead |
| Marathon | 1,528 | none (PDF maps; old viewer page redirects) | not a CGIS SLIMS client | - | - | - | dead |
| Atikokan | 1,471 | CGIS publicmaps `Atikokan` | civic 51712 joined to Parcel Boundaries 51710 | 2,115 (90.8%) | 2026-04-13 | CGIS | **onboard** `atikokan` (12-07) |
| Powassan | 1,442 | CGIS publicmaps `Powassan` | civic 85292 joined to Assessment Parcels 87132 | 1,632 (100%) | 2026-08-20 | CGIS | **onboard** `powassan` (12-07) |
| Neebing | 1,221 | CGIS CommunityPAL (legacy) | no SLIMS client | - | - | - | dead |
| Black River-Matheson | 1,172 | CGIS CommunityPAL (legacy) | no SLIMS client | - | - | - | dead |
| Bonfield | 1,122 | CGIS publicmaps `Bonfield` | civic 98102 joined to Property Boundaries 99756 | 1,390 (100%) | 2026-11-03 | CGIS | **onboard** `bonfield` (12-07) |
| Armour | 1,063 | CGIS publicmaps `Armour` | civic 43388 joined to Parcel Boundaries 90372 | 1,591 (100%) | 2026-08-20 | CGIS | **onboard** `armour` (12-07) |
| Kearney | 1,049 | CGIS publicmaps `Kearney` | civic 1632 vs Parcels 51386: **0% join** (roll formats differ); civic alone has numbers only | 2,252 | - | CGIS | queued: re-checked 12-07, both parcel exports (51386 and CPAL Address Search 51384, a polygon layer) carry no attributes, only the roll key, so no street name reaches the export |
| Strong | 889 | CGIS publicmaps `Strong` | civic 35544 joined to Parcels 94620 | 1,223 (100%) | 2026-09-03 | CGIS | **onboard** `strong` (12-07) |
| McMurrich/Monteith | 700 | CGIS publicmaps `McMurrichMonteith` | civic 92650 joined to Parcel Boundaries 94728 | 1,014 (100%) | 2026-10-27 | CGIS | **onboard** `mcmurrich-monteith` (12-07) |
| Chisholm | 614 | CGIS publicmaps `Chisholm` | civic 34702 joined to Parcel Boundaries 98464 | 787 (100%) | 2026-09-17 | CGIS | **onboard** `chisholm` (12-07) |
| Burk's Falls | 543 | CGIS publicmaps `BurksFalls` | civic 42594 joined to Parcel Boundaries 98548 | 522 (100%) | 2026-09-21 | CGIS | **onboard** `burks-falls` (12-07) |
| Ryerson | 532 | CGIS publicmaps `Ryerson` | civic 99194 joined to Parcel Boundaries 99290 | 892 (100%) | 2026-10-09 | CGIS | **onboard** `ryerson` (12-07) |
| Papineau-Cameron | 514 | CGIS publicmaps `Papineau-Cameron` | civic 90370 joined to Parcel Boundaries 90368 | 826 (99.7%) | 2026-08-20 | CGIS | **onboard** `papineau-cameron` (12-07) |
| South River | 512 | CGIS publicmaps `SouthRiver` | civic 51550 joined to Land Parcels 51542 | 764 (91.8%) | 2025-11-24 | CGIS | **onboard** `south-river` (12-07; the 42 collisions are exact duplicate unnumbered points, dropped: 722 rows) |
| Moosonee | 502 | CGIS publicmaps `Moosonee` | civic 39122 joined to Parcel Boundaries 94614 | 698 (100%) | 2026-09-01 | CGIS | **onboard** `moosonee` (12-07) |
| Sundridge | 465 | CGIS publicmaps `Sundridge` | civic 45414 joined to Parcel Boundaries 98470 | 667 (100%) | 2026-09-18 | CGIS | **onboard** `sundridge` (12-07) |
| Chapple | 300 | CGIS publicmaps `Chapple` | civic 58542 joined to Parcels Boundaries 95070 | 415 (100%) | 2026-09-17 | CGIS | **onboard** `chapple` (12-07) |
| Calvin | 287 | CGIS publicmaps `Calvin` | civic 103788 joined to Parcel Boundaries 103786 | 396 (100%) | 2026-11-26 | CGIS | **onboard** `calvin` (12-07) |
| Head, Clara and Maria | 169 | Renfrew VertiGIS | county points hold 3 rows; `CountyPublic_PropertyParcelData/1` roll prefix 4798 | 602 parcels (336 numbered) | 2026-11-03 | county Hub: no redistribution | **onboard** `renfrew-parcels` (county-wide, 12-07) |

### Found by the CGIS sweep of the `none` municipalities

| Municipality | NAR rows | Client | Datasets | Count | Edited | Verdict |
|---|---:|---|---|---:|---|---|
| Cochrane | 2,843 | `Cochrane` | civic 59764 joined to Assessment Parcels 59768 | 2,600 (99.1%) | 2026-07-30 | **onboard** `cochrane` (12-07) |
| Huron Shores | 1,215 | `HuronShores` | civic 40892 (`street_number` empty; number in `address_with_qualifier`) joined to Parcels 71394 | 1,736 (100%) | 2026-12-01 | **onboard** `huron-shores` (12-07, number = `address_with_qualifier`) |
| Mattawa | 992 | `Mattawa` | civic 79288 joined to Parcel Boundaries 79290 | 872 (100%) | 2026-05-13 | **onboard** `mattawa` (12-07) |
| Smooth Rock Falls | 634 | `SmoothRockFalls` | civic 79296 joined to Parcel Boundaries 79294 | 727 (100%) | 2026-08-11 | **onboard** `smooth-rock-falls` (12-07) |
| Armstrong | 425 | `Armstrong` | "Address" 11116 (`address_street_number`) + Assessment Parcels 87154 (`address_formatted`) | - | - | queued: the vault fetcher wants `street_number` / `location`; needs a column-name option in address-vault |
| Joly | 158 | `Joly` | civic 95120 joined to Parcel Boundaries 98082 | 313 (100%) | 2026-11-24 | **onboard** `joly` (12-07) |

## Licences

None of the onboarded layers carries a licence. Lakeshore's server has no copyrightText and
the Geocortex landing page is a liability disclaimer. The CGIS clients show CGIS's standard
viewer disclaimer ("CGIS conducts reasonable ..."; four slightly different wordings across the
21 read on 2026-12-07); East Ferris, Iroquois Falls, Cochrane, Magnetawan, Mattawa, Smooth Rock
Falls and Huron Shores show none; the only OGL-Ontario line on those
pages is the attribution of the LIO basemap tiles, not the municipal data. All onboarded
datasets are `publish_reports = false`, `osm_compatible = "unknown-review"`, except
`renfrew-parcels`, which carries the county's restrictive disclaimer like `renfrew` (`red-review`).

## Privacy note on parcel fallbacks

The vault's arcgis fetcher asks for `outFields=*`, so pulling a parcel layer archives every
column. Belleville's MPAC layer and Essex's assessment layers 25 / Fire_Mobile 8 carry owner
names; they are listed for completeness, not as candidates. The clean ones (Essex
`_light`, Espanola, Red Lake GeneralDispView, Renfrew county parcels for Deep River and HCM)
carry no personal data; their full field lists were re-read on 2026-12-07 before onboarding.
They are marked `nar_units = false`, the existing parcel-layer flag the NAR unit build skips
(src/registry.py, as on grey and windsor). CGIS pulls archive only the civic points plus the joined `location`;
the parcels' other columns never reach the vault.
