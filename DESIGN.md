# Design decisions

Settled decisions, one section each. Open items live in TODO.md; history in git and
`TODO-archive/`.

## What shows where

Reviewed 2026-12-04. **The public site shows what positively happened to addresses, in
cities whose licence allows republication.** Everything else is back-office.

Three places information can live:

| Place | What it is | Audience |
|---|---|---|
| **Site** | `docs/`, served by GitHub Pages | readers |
| **Public repo** | issues, `flags.toml`, `standing.toml`, `skipped.toml`, guides | the owner; public, but not written for readers |
| **Back-office** | address-vault (raw pulls, `catalog.db`, `report`), `logs/`, `data/` | the operator |

### 1. The vault keeps everything

Every live address layer is pulled and every raw pull kept, whatever its licence or
overlap with another tracked layer. Nothing below removes anything from the vault.

### 2. What counts as a change (dropped from the tracker, so never on the site)

- Housekeeping keys: OBJECTID/FID and numbered spellings, GlobalID, shape fields
  (`src/normalize.py` `_VOLATILE_KEYS`).
- Edit metadata: edit/creation dates and editor names, in every dataset
  (`src/normalize.py` `EDIT_METADATA_FIELDS`).
- Per-city `ignore_fields`: service overlays and bookkeeping a technical verdict ruled out.
  They are stripped from the store too; bringing one back means a rebuild from the vault.
- Per-city `location_min_move_m`: location-only moves under the floor are not changes.
  They are dropped, not held.

`[classes]` hides nothing: it files a change under a readable heading (boundary, status,
place name) and exempts it from mass flags.

### 3. What reaches the site

- **Licence gate.** `publish_reports = false`: no city pages, no articles. Tracking, flag
  detection and the vault carry on. The landing card keeps name, provider, licence, row
  count, last date and map outline, with a red "licence not compatible" badge (owner,
  2026-12-04: facts about the dataset, not the data).
- **Publish on positive identification.** A homogeneous mass event (`src/flags.py`) is held
  off the site until something identifies it as a real change. One verdict covers every held
  event of that city-day; it cannot be split. Three things can identify a day:
  1. the owner's `business` verdict on its flag issue;
  2. a standing ruling the owner made for that city, signature and field set
     (`standing.toml`), within its safety checks;
  3. the arithmetic checks in `tools/auto_business.py` (point corrections, units listed,
     subdivision adds): published at once, reversible by the owner within 7 days.

  `technical` and `bug` keep the day off for good, and a config rule must stop it recurring.
  An open flag is held: unreviewed is not innocent. FLAGS-GUIDE.md has the owner's side.
- **What counts as business** (owner, 2026-12-04): anything a reader would see as an address
  change, including the register getting more exact (units listed, points corrected).
  Bookkeeping attached to an address (roll numbers, parcel ids, property class) is technical.
  A licence-blocked city is read the same way as a published one.
- **Presentation only, nothing withheld:** uniform sweeps collapse to one line with a count;
  tables stop at 1,000 rows with true counts shown; a day left empty by holds or ignores has
  no page, and its old page is deleted.

### 4. Failures never reach the site

Every city, every day: fresh data or confirmed unchanged, else red, whatever the cause. Red
lives in the vault report and `logs/`. The site shows the data it has; the one trace is the
"checked" date from `docs/status.json`, the date of the newest pull, so a reader can tell a
quiet source from a stopped one without any failure being named.

### 5. The public repo is back-office

Owner, 2026-12-04: flag issues, source-down and stale alerts, and the ledgers are
back-office even though the repo is public. Flag briefs carry full rows (addresses,
coordinates, ids), including for licence-blocked cities; that is accepted.

### 6. Fields

- Tracked and shown: number, street, unit, full address, location, postal code, heritage
  status, status fields, place names, and area fields as boundary changes: municipality,
  community, hamlet and **ward** (owner, 2026-12-04: always include ward; a ward change is
  a new councillor).
- Ignored: garbage day, recycling day, neighbourhood, collection type, property class.
- **`[classes] status` is lifecycle only** (owner, 2026-12-04): Active / Retired /
  Proposed / Pending / Reserved, and ottawa's SUBORD -> MAIN promotions. Type vocabularies
  (address, point or site type) are ordinary compared fields, so a mass recode flags for
  review instead of publishing as status changes.
- **Retired counts as removed** (owner, 2026-12-04). A feed that keeps retired rows
  (greater-sudbury, renfrew: top-level `retired_values`) reports Active -> Retired with the
  removals, marked "marked retired in the source", and month totals count it. Going live
  stays a status change, labelled in plain words ("went live", "back to pending"), not
  counted as new. Reversals (Retired -> Active, "un-retired") stay status changes too.
- **A blank -> value fill in a `[classes]` boundary or status field is not a change** (`diff.class_fields`,
  2026-12-04). Publishers join the ward or place name onto a new street's points days or
  weeks later; the street showed when it was added, and the fill shows nothing. A value
  replaced or cleared still reports. Place names are not covered: a landmark name
  attached to an address (toronto "St. Clair Ravine") still reports, and so does a postal
  code arriving.
- **A boundary field going blank, with nothing else on the row changing, is not a change**
  (`diff.area_fields`): a ward blanked alone is a record mid-edit (kingston, Aug 2026).
  A clear that comes with the address changing still reports (oxford's hamlets leaving
  the full address, 2026-11-11).
- Ward was ignored in caledon, kingston, mississauga, newmarket and windsor until
  2026-12-04; their stores were rebuilt from the vault's pulls with ward tracked
  (`tools/rebuild_from_pulls.py`, un-ignored fields), so their history reads as if it
  always had been.
