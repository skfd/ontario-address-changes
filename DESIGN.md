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

### 2. What we track, and what counts as a change

Principles settled with the owner on 2026-12-04. Where today's code does not follow them
yet, §6 "Gaps" says so.

**We report the city's address list as published, dated when we first saw it.** We would
like it to match real life, but all we know is what the city publishes, and when. History
is not fixed: when a later pull shows an earlier reading was wrong, the site's history is
rewritten silently.

#### Tracked information

- **The address**: identity (number, unit, street, full address), position, and whether it
  is valid (lifecycle status).
- **Its curiosities**: facts about the place that a reader would find interesting to see
  change. Areas (ward, neighbourhood, community, hamlet, postal code), names (place,
  building, business), designations (heritage) and property class. The list is open:
  anything newsworthy belongs here.
- **Not tracked**: the city's bookkeeping (ids, roll and parcel numbers, edit dates and
  editors) and its operations (garbage and recycling day). The vault keeps them anyway.
- **A new field is tracked until reviewed.** Dropping one needs a verdict, so a gold vein is
  never lost by default.

#### What counts as a change

Tell the object (the address, the building, the business at it) apart from the data about it:

| | Object | Data about it |
|---|---|---|
| comes into being | **new** address: news | **improvement** |
| goes away | **retired**: news | **withdrawal** |
| changes | renamed, redrawn, designated: news | **reorganisation**: not a change |

- **News** is shown as an event on the day we saw it.
- **Improvement**: the city published something that was already true. A blank filled in,
  units listed for a building that already stood, a point corrected. Shown back in time in
  the address's history ("filled in later, <date>"), as one quiet line on the daily report
  ("postal codes filled in for 212 addresses"), and it never flags.
- **Withdrawal**: the city stopped publishing a fact, and the object is still there. Units
  folded back into the building (kingston, 186 Trailblazers Lane); fringe addresses dropped
  from 15 hamlets on one day (oxford 2026-11-11, no public notice). One quiet line on the
  daily report; the history marks the value "no longer published since <date>".
- **Reorganisation**: the same addresses and facts, stored differently. Renamed columns
  (lambton 2026-09-16), a value moved into the address text (renfrew "89 Unit 2C Edey
  Street"), unit de-stacking (mississauga), a new id scheme. Not a change.
- **Noise**: movement with no meaning, such as geocode jitter under the city's floor. Not
  a change.

Three checks run before any field's own rule:

1. **Moved elsewhere** → reorganisation.
2. **Gone from every row at once** (windsor `Ward` and `Zoning`, 2026-11-26) → a small note
   on the city page ("Windsor stopped publishing wards on 2026-11-26"), not a change to any
   address. It is a fact about the dataset, like the licence badge.
3. **Came back** → the earlier removal or clear was a bug and is erased silently. Judge a
   return by the address (number, street, unit), not the city's id: kingston hands old ids
   to different addresses. A return reads normally: barrie's Pending → gone → Current is a
   status change, with no retirement in between.

Every field has a meaning for each of its three moves:

| Field kind | Filled in | Value changes | Cleared |
|---|---|---|---|
| Unit | improvement | news | withdrawal |
| Postal code | improvement | news (code reassigned) | withdrawal |
| Ward, neighbourhood | improvement | news (boundary redrawn) | withdrawal |
| Community, hamlet | improvement | news | withdrawal |
| Property class | improvement | news (land use) | withdrawal |
| Heritage | news (designated) | news | news (designation lifted) |
| Place, building or business name | news (named) | news (renamed) | news (tenant gone: sudbury "Shell" at 391 Lorne St) |
| Lifecycle status | news | news | withdrawal |

A field nobody has given meanings to yet treats every move as news until reviewed.

- **An address that vanishes is shown at once as retired.** If it comes back, check 3 erases
  the retirement. A 2026-12-04 scan of every store found 89 returns in six months against
  about 17,000 disappearances: mostly identical rows blinking out for days or weeks (sdg,
  brampton), plus barrie's status steps and kingston's id reuse.
- **Position is open.** The working rule: jitter under the city's floor is noise, a
  correction is an improvement, a real move is news, and a move defaults to improvement
  unless the address itself also changed. The owner wants a stronger principle here.
- Mass events still flag (§3) whatever their bucket, except improvements.

#### How the code drops things today

These never reach the tracker, so never the site:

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
- **Verdicts follow §2's buckets** (owner, 2026-12-04): **news / improvement / not a
  change / bug**, replacing business / technical / bug. Units listed and points corrected,
  first ruled business, are improvements. Bookkeeping attached to an address (roll
  numbers, parcel ids) is not a change. A licence-blocked city is read the same way as a
  published one. `flags.toml`, `standing.toml` and `auto_business.py` still use the old
  words (§6 "Gaps").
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

#### Gaps between §2 and today's code

Written 2026-12-04, when §2 was settled; the code above predates it. Nothing here is built yet.

- **Property class: ruled, not built** (owner, 2026-12-04, settling the conflict with
  commit 8e9db459f and the brampton 2026-11-22 technical verdict). Both fields are still
  in `ignore_fields`.
  - burlington `PROPDESC` (Property, Tenant, Secondary Building, Park, Creek Block, …) is
    not property class. It is the kind of address record, an address type, so it is an
    ordinary compared field.
  - brampton `PROP_CODE_DESC` (59 values: Single Family Detached, Condo Apartment, Road
    Parcel, Industrial, Farm, …) is property class, tracked as a curiosity. A change
    between value groups is news, a change within one group is not a change, a fill is an
    improvement and a clear is a withdrawal. The exact groups are listed per value in
    `brampton.toml`. Undecided: whether a residential -> commercial condo move inside a
    reassessment batch is news or a recode. Revisit around 2027-01-04 (TODO.md §4).
- **Neighbourhood** is still ignored (kingston). §2 tracks it; the kingston churn that got it
  ignored is the blank -> value fill that §2 counts as an improvement.
- **Ignored curiosities come back in one recalc** (owner, 2026-12-04 evening): kingston
  `NEIGHBOURHOOD`, durham `POSTAL_CODE`, guelph `NAME` / `LANDMKNAME` / `ADDLOCINFO`, peel-region
  `HOUSESTYLE`, toronto `ADDRESS_CLASS_DESC` / `CLASS_FAMILY_DESC`, with brampton
  `PROP_CODE_DESC` and burlington `PROPDESC` above. thunder-bay `CTB_TYPE` (land inventory)
  stays ignored as bookkeeping. Most were ignored for fill batches, so the code for the gaps
  below (fills, clears, value groups, gone-from-every-row, comeback) is built first; then
  every affected store is rebuilt from the vault and the site re-rendered once.
- **Fills**: a fill in a class field shows nothing, and a postal code arriving still reports
  as a change. §2 wants both as improvements: back in time, with one quiet line.
- **Clears**: a boundary field cleared alone shows nothing; cleared together with an address
  change it reports (oxford). §2 wants a withdrawal line either way.
- **Columns gone from every row**, the city-page note and the **comeback rule** (erase a
  removal or clear when the address returns) are not built.
- **Verdict words**: flags still take business / technical / bug.

### 7. NAR units on our points

Owner, 2026-12-06, on `prototype-nar/UNITS.md` (match rates and reasoning there). Built
back-office the same day: `tools/nar_import.py` loads a release into `data/nar/nar.db`,
`tools/nar_link.py` rebuilds its `unit_link` table and writes `logs/nar-units.md`; rules in
`src/nar.py`; a parcel layer carries `nar_units = false` in its TOML. The quiet line and the
improvement/withdrawal display are not built (they come with the §6 gaps).

- **A separate tier.** Each NAR release goes into the vault; the NAR lives in its own store
  (`data/nar/nar.db`, identity `ADDR_GUID`, one snapshot per vintage) and attaches to our
  points through a recomputed link table. NAR rows are never written into a city store.
- **The city's units win.** At any civic where any store covering the municipality lists a
  unit, the city's units are the list and the NAR's are only counted. NAR units show only
  where the city lists none, always on our building's point; NAR coordinates are never shown.
- **Never news.** A NAR release's unit changes are improvements, withdrawals or
  reorganisations under §2, shown as one quiet line per release. A large new building gets
  no special treatment.
- **Back-office first.** Units stay off the public site until there is a per-address view
  to hang them on. When they go public: only on published cities, with StatCan's
  attribution line.
- **Point layers only.** Parcel layers (grey-type: 72% attach, half the NAR's rural
  locations lack a building point) get no NAR units until a better match exists.
- **Kept out of the city's numbers.** Row counts, month totals and articles stay the
  city's; a separate "+N units from the NAR" figure is allowed.
