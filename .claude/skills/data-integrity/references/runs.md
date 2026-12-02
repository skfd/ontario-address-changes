# Run-log triage

`health.py --runs`, read next to `addressvault report`. The job is to report only what
needs a human, which means knowing which failures are expected.

## Not failures

- **`offline`** — `daily-update.ps1` probes anchor IPs over TCP 443, no DNS involved, so
  this means the machine had no internet, not that a source was down. Exits 0 on purpose.
- **`metered`** — Windows reported a metered connection (cellular, tethering). Skipped
  deliberately; detection fails open, so an unmetered run is never blocked by a broken
  API.
- **`attempts` > 1** — the script retried itself. Task Scheduler's `RestartCount` never
  fires on a nonzero exit (it only covers launch failures), so the retry loop lives in
  `daily-update.ps1`. A run that succeeded on attempt 2 succeeded. Since 2026-12-02 there
  is at most one retry (`$maxAttempts = 2`): attempt 3 had not turned a run green since
  2026-10-16. A vault certificate failure (`CERTIFICATE_VERIFY_FAILED`) is no longer
  waited out either (address-vault fb60873).
- **A day with no run at all** — the laptop was off. Expected on this setup; only a long
  run of them is news.
- **ottawa fetch errors** — the city sits behind an F5 that rate-limits by connection.
  Intermittent, self-clearing.
- **`outage`** (since 2026-10-16) — every city that failed has failed
  `run.py KNOWN_OUTAGE_DAYS` (3) pull days running. Not retried, exits 0. Those cities
  are not forgotten: each has a `source-down` GitHub issue from `tools/source_alerts.py`
  (hourly, from `review-flags.ps1`) and a `down:` line in the daily commit message.
  `python tools/source_alerts.py status` lists them with their streaks.
  Since 2026-12-01 a city the import guard has refused on 3 distinct days counts too
  (the `blocks` table, `active_block()["days"]`). Its vault pulls were all `done`, so it
  has **no** source-down issue: `health.py` (blocks section) is the only place it shows.
- **Flake lines in `update.log`** — `retrying in 30s (flake 1/4)` and the like. The
  vault's fetcher gives HTTP 5xx, ArcGIS error bodies, broken reads and an empty first
  page four short tries before failing the city. A pull that healed this way succeeded.
- **`QUICK-PROBE <slug>`** (since 2026-12-02) — the city's vault streak was already a
  known outage before this pull, so it got one try and one 30 s retry
  (`src/fetch.PROBE_TIERS`) instead of the flake ladder and the 3 x 15 min
  connection-block waits. It still goes through the vault, so the streak keeps counting.
  The cost: the day it comes back, its pull is weaker too — a mid-pull block fails at
  once instead of resuming, and the count probe falls back to "unverified" after one
  flake (the import guards still catch a short pull). `run.py update --city X --probe
  full` gives it the full ladder by hand.
- **`SHORT-PROBE <slug>`** (since 2026-12-02) — attempt 2 or 3, and a pull of this city
  already failed today: one 30 s flake retry instead of the 7.5 min ladder, since the
  15 min sleep between attempts was its wait. The connection-block tier is kept.
- **`NO-RETRY ... reason=refused`** (since 2026-12-02) — the only fresh failures were
  import refusals (`db.DegradedPull`; `run.py` exits 4). The vault does not re-pull a
  slug the same day, so a retry would refuse the same file again. The run is **still a
  failure** (exit 1 in `runs.csv`), just without the two 15 min sleeps.
  `reason=budget` is the older gate: another attempt would not fit before the render.

## Are failures

- A **numeric nonzero** exit in `runs.csv`. Since 2026-10-16 this means a *fresh*
  failure: a city failing on its first or second day. Long outages show as `outage`.
- `publish-failed` — the site build or push broke. The update itself may have been fine;
  the public site is what is stale.
- A city appearing in `update.log` as `ERROR (<slug>)` on consecutive runs. One run is
  usually transport.

`update.log` is rewritten each run, so its ERROR lines only describe the last one. For
anything historical, `runs.csv` and the per-city logs are what survive.

## What runs.csv cannot show, and what to read instead

`runs.csv` has one row per **run**, with one exit code. It cannot express "41 cities
verified, 1 not," so a single city whose source is down looks identical to the pipeline
breaking. It also under-records: on 2026-08-06 and 2026-08-08 the vault logged checks for
every city on days `runs.csv` has no row for at all.

Worse, this repo's store cannot fill the gap, because it records only *changes*. A city
verified daily that never moves writes nothing, so counting snapshot ages here flags
cities that are perfectly healthy. A `--stale` section that did this reported 21 of 42
STALE against a true count of 1; it was deleted on 2026-08-10.

**`addressvault report` is the per-city-per-day ledger.** One row per city per day —
`new`, `unchanged` (verified, did not move), `failed`, `refused`, or no attempt — with the
cause on every failure. Two things to read off it:

- **A gap with no row** — nobody checked that day. Laptop off, `offline`, `metered`.
- **A run of `failed` on one city** — the source is down and it is theirs, not ours.
  Kingston 2026-08-08 and 08-09, seven attempts, all `arcgis error 500: Error invoking
  service`. Neither day appeared as a Kingston-shaped problem in `runs.csv`; one of them
  had no `runs.csv` row at all.

`--drift` is the quickest confirmation for a single city: a layer that answers `?f=json`
normally is publishing fine, so the break is between the source and us.
