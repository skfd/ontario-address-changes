# Plan: build every §2 gap, then one recalc (supersedes the property-class brief)

Settled with the owner 2026-12-04 ~22:00. Replaces the build order in
`2026-12-04-property-class-build-brief.md`. Its group table is still the one to use: the owner
approved it "as drafted", with all six judgement calls. Its store-restore notes still apply to
brampton and burlington.

## Decisions

- Brampton `PROP_CODE_DESC` groups: approved as drafted (13 groups, see the brief).
- Fields coming back (owner picked all four candidates): kingston `NEIGHBOURHOOD`, durham
  `POSTAL_CODE`, guelph `NAME`/`LANDMKNAME`/`ADDLOCINFO`, peel-region `HOUSESTYLE`, toronto
  `ADDRESS_CLASS_DESC` + `CLASS_FAMILY_DESC`, plus brampton `PROP_CODE_DESC` and burlington
  `PROPDESC` (`PROPCODE` stays ignored as its 1:1 twin). Toronto: measure the churn that got
  them ignored before rebuilding. Was it real reclassification or flapping?
- thunder-bay `CTB_TYPE` stays ignored (land-inventory bookkeeping).
- Garbage, recycling and collection fields stay ignored (§2: vault only).
- Sequence: **code first, one recalc**. Most of these fields were ignored for fill batches
  (durham postal backfill, peel 46k HOUSESTYLE fills, kingston neighbourhood fills), so
  bringing them back before fill = improvement exists would publish those fills as news.

## Build order

1. Code, all report-time, safe against the 11:00 run while the TOMLs are unchanged:
   - value groups (registry + `diff.field_changes`), brampton groups in the TOML;
   - field profiles: fill = improvement, clear = withdrawal, per §2's table (a profile per
     field kind; an unprofiled field = news);
   - improvements shown back in time in address history + one quiet daily line; never flag;
   - withdrawal quiet line + "no longer published since <date>";
   - gone-from-every-row → city-page note (guelph names 2026-10-27, windsor Ward/Zoning
     2026-11-26);
   - comeback rule: a returning address (judged by number/street/unit) erases the removal;
   - units listed and point corrections → improvements (auto_business);
   - verdict words news / improvement / not a change / bug (flags.toml, standing.toml,
     auto_business, review-flags skill, FLAGS-GUIDE.md).
2. Recalc: back up the stores to `backups/<date>-design-recalc/`; brampton and burlington from
   the pre-strip backups (verified span for span) or `tools/rebuild_from_pulls.py --old-rev
   HEAD`; the other five via rebuild_from_pulls (long ones detached, per the long-migrations
   note). The TOML edit and the store rebuild for a city land together, before the next 11:00
   run.
3. Re-render once, read the `docs/` diff, review the regrouped flags (brampton 2026-11-22: keep
   it held until the 2027-01-04 revisit is the recommendation), update DESIGN.md §6.

Nothing was changed tonight beyond docs.
