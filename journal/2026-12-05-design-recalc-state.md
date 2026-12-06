# Live state: §2 build and recalc (branch design-recalc)

Rewritten in place while the work runs. Plan: `2026-12-04-design-recalc-plan.md`.

## Now (2026-12-06 17:00)

- Worktree `.claude/worktrees/recalc`, branch `design-recalc`. Its `data/` holds the
  **rehearsed stores** (copies taken 2026-12-04 22:08, through the 12-04 snapshot, then
  rebuilt). Main, the live stores and the site are untouched; nothing is merged or pushed.
- **Merging is publishing**: the 11:00 `kk-ontario-update` run renders, commits and
  pushes main, so the merge waits for the owner's go.
- Branch holds code + configs (526 tests pass): change kinds, value groups, quiet lines,
  back-in-time fills, column notes, comebacks, verdict aliases, `[tracked_since]` hold
  matching, held fills not shown back in time, column notes held with the flag naming
  their column (lambton's 22 schema-switch columns stay off the city page; windsor keeps
  one "stopped publishing Legal2"), the seven recalc TOMLs, docs.
- Rehearsal rebuilds all passed (`tools/rebuild_from_pulls.py --old-rev <pre-TOML rev>
  --join FIELD`, each log ends "every other old active row kept at every snapshot"):

  | city | joined | rows | minutes |
  |---|---|---|---|
  | guelph | NAME, LANDMKNAME, ADDLOCINFO | 56,916 -> 57,579 | 14 |
  | kingston | NEIGHBOURHOOD | 80,778 -> 80,778 | 26 |
  | durham | POSTAL_CODE | 253,860 -> 254,819 | 32 |
  | peel-region | HOUSESTYLE | 508,439 -> 555,073 | 48 |
  | toronto | ADDRESS_CLASS_DESC, CLASS_FAMILY_DESC | 540,614 -> 559,298 | 277 |

  brampton and burlington: restored from their pre-strip backups (verified row for row).
- Checks on the rehearsal (scratch dir scripts):
  - `heldkeys.py` + `leakcheck.py`: of the 239,315 rows HEAD holds on 32 city-days, none
    publishes (first run found 265 toronto rows on technical `[location]` days; fixed by
    `[tracked_since]`).
  - `allrows.py` + `cmprows.py` + `leaks.py`/`leaks_recalc.py`: every newly published
    "updated" row is a comeback of an addition that already published, or shows a newly
    tracked field. 3,216 outside the recalc cities; toronto 3,940 class changes.
  - Real pulls (`catchup.py`, `hashcheck.py`): the seven rehearsed stores took the
    archived 12-05 and 12-06 pulls through the normal importer; brampton +7 / 12
    updated, the rest unchanged, and for each of the six others every row of the 12-06
    pull hashes equal to the store (0 differ, 0 new or gone keys): no churn after the
    swap. The rehearsed stores now run through 12-06.
  - Final leak check at e9ad7f4d8: 0. No business verdict lets a 50+ group carrying a
    tracked prop skip detection (`detect_skip.py`).
  - Ground truth: guelph's 10-27 "NAME gone" note is held with its technical NAME flag; toronto 12-04 shows 7
    ADDRESS_CLASS_DESC / 15 CLASS_FAMILY_DESC changes; peel 10-24's 49,747 HOUSESTYLE
    fills stay held (technical flag) and are no longer shown back in time.
  - New open flags (they hold): toronto x9 class sweeps (oscillation, reversed on the next
    swing: 02-12 -> 03-17 reverses 3,331 of 3,335), lambton 09-15 `[full]` (re-reading of
    the reviewed schema switch), haliburton 11-14 `[location]` (day already open).

## Next (after the owner's go)

1. Right after an 11:00 run: back up the live stores to `backups/<date>-design-recalc/`.
2. Bring the seven stores to the new config: `catchup.py` the rehearsed stores up to the
   live ones (minutes), verify each against live (stripped under the old config they must
   equal it; `verify_restore.py`), copy them in. Fallback: full rebuilds on the live
   stores (toronto ~4.6 h, the others ~2 h in sequence).
3. Set `[tracked_since]` in the seven TOMLs to the swap day (scratch `tracked_since.py
   REPO DATE`), merge the branch, render once, read the docs diff, commit.
4. All before the next 11:00 run: the old config importing into a converted store churns
   every row.

## Waiting on the owner

- Go for the merge (= publication) and the live swap.
- toronto CLASS_FAMILY_DESC: 2,211 of the 3,940 class changes are it alone (a sibling
  point changed class; it oscillates with the export). Recommend re-ignoring it (a strip
  of the toronto store, not rehearsed yet) and keeping ADDRESS_CLASS_DESC: off the
  oscillation days 1,704 of its changes stay and only 99 reverse.
- Old technical verdicts on now-tracked fields still hold what the recalc was meant to
  show (`tracked_flags.py`): peel-region 10-24 `[HOUSESTYLE]` 48,135 fills + 111 value
  changes; durham 08-18 `[POSTAL_CODE]` 969 fills; brampton 11-22 `[PROP_CODE_DESC]` 299
  class changes; kingston 09-13 6 refills; guelph 10-27 `[NAME]` its column note.
  Re-rule (by hand) or keep held.
- Verdicts on the 11 new flags (toronto oscillation reads technical).
- The open decisions in DESIGN.md §6 "Gaps".
