# 2026-12-27: the three approved source jobs (monthly discussion)

Backups: `backups/2026-12-27-approved-repoints/` (all three stores, halton-hills' old pages; `pre-rekey/` holds the tools' own copies).

- **haliburton** (#78): key number + street + TOWNSHIP + centroid -> ARN. One ARN never carries two
  addresses in either distinct pull; 1,265 rows are further polygons of a parcel already stored, so
  33,978 -> 32,714 active rows. `rebuild_from_pulls --old-rev HEAD` refused as designed (every key
  changed); key-independent check instead: snapshot list identical, every old row's ARN + address
  kept at both distinct snapshots; then `swap()`. Verify 0/0/0. 2026-11-14 is now 5 added, 3 removed.
  Floor 25 m for redrawn parcel centroids.
- **cambridge** (#65): re-keyed on ADDRESS_POINT_ID (`recanonicalize`, verify 0/0/0), then re-pointed
  to the GeoHub AddressPoints layer. The day's skip row (id 111, old layer) was deleted so the new
  pull could import under the same filename. Switch day: 273 added, 2 removed, 15 modified; a
  constant ~1 m shift of every point is under the new 2 m floor.
- **halton-hills** (#83): re-pointed to eP, key GlobalID (same on 21,899 of 21,899 shared rows),
  fresh baseline 21,902. Gated: the hub licence is not shown to cover the viewer service.
