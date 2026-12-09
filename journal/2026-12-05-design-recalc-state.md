# Live state: §2 build and recalc (branch design-recalc)

Rewritten in place while the work ran; now final. Plan: `2026-12-04-design-recalc-plan.md`.

## Done (2026-12-09 15:30)

- Swapped on main after the 12-09 article batch (14:51):
  - Live stores of the seven recalc cities backed up to `backups/2026-12-09-design-recalc/`
    (quick_check ok). Restore = copy each `<slug>/<slug>.db` back over `data/<slug>/`,
    delete its -wal/-shm, check out the pre-merge commit 15cfd7ff8 configs.
  - The rehearsed stores (rebuilt, caught up through 12-09 from vault pulls, verified
    equal to live under the old config) copied in; `snapshots.downloaded` restored from
    the backup (the rebuild had stamped its own run times; footers read it).
  - `design-recalc` merged (228106b11), 540 tests pass, site rendered.
- Verdicts (owner 2026-12-06, 42bf8a8f0): toronto's eight ADDRESS_CLASS_DESC sweeps and
  lambton 09-15 `[full]` technical; peel-region 10-24 `[HOUSESTYLE]` and durham 08-18
  `[POSTAL_CODE]` re-ruled business (`overrode` keeps the old verdict); brampton 11-22
  `[PROP_CODE_DESC]` held until the 2027-01-04 revisit; kingston 09-13 and guelph 10-27
  stay as ruled; haliburton 11-14 stays open. toronto CLASS_FAMILY/CLASS_FAMILY_DESC
  re-ignored (store stripped).
- Site (210a3e7e9): 12 pages gone (days left with only fills or erased blinks; nothing
  links to them: grep of docs/ and articles/ for each path, 2026-12-09), 7 new (toronto class changes, burlington PROPDESC, guelph
  LANDMKNAME/ADDLOCINFO clears). Peel 10-24 now shows 111 HOUSESTYLE changes in bulk and
  quiet lines: HOUSESTYLE filled in for 48,135, WARD no longer published for 1,638.
  Durham 08-18: POSTAL_CODE filled in for 969. About 3,500 retired + new pairs read as moves.
- Final checks on main: leak check 0 over every HEAD-held city-day; toronto flags eight
  sweeps, not the rehearsal's nine (09-22 was CLASS_FAMILY_DESC alone, now ignored);
  NAR `unit_link` joins on identity_key, so the swap leaves it valid.
- `[tracked_since]` = 2026-12-09 in the seven TOMLs: flags filed on or before that day
  match rows with the newly tracked props set aside.

## Check on 2026-12-10

- The 11:00 run is the first import under the new config into the converted stores: it
  should show small, ordinary diffs for the seven cities (no all-row churn). If a city
  churns every row, restore that city from the backup and the old TOML, and re-render.

## Left over

- Worktree `.claude/worktrees/recalc` (branch merged) still holds the rehearsed stores and
  `data/_rebuild_<slug>/` fallbacks (several GB). Remove after the 12-10 run looks right.
- November articles written before the swap may quote counts the site no longer shows
  (toronto, peel, brampton, durham, hastings, brantford, ...). Not rewritten.
- The open decisions in DESIGN.md §6 "Gaps".
