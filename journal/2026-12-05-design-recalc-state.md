# Live state: §2 build and recalc (branch design-recalc)

Rewritten in place while the work runs. Plan: `2026-12-04-design-recalc-plan.md`.

## Now (2026-12-04 23:30)

- Worktree `.claude/worktrees/recalc`, branch `design-recalc`. Its `data/` holds **copies**
  of the stores (taken 22:08), so nothing here touches the live stores or the site. Main
  is untouched apart from the plan commit d38d43257; the 11:00 `kk-ontario-update` run
  renders and pushes from main, so nothing reaches the site until the branch merges.
- Code built and committed on the branch (523 tests pass): change kinds, value groups,
  quiet lines, back-in-time fills, column notes, comebacks (addresses and values),
  verdict aliases, DESIGN.md §6 rewritten.
- Acceptance check against HEAD over every city-day (scratch scripts allrows.py,
  cmprows.py, leaks.py): no row that was held publishes; every new "updated" row comes
  from an addition that already published (~3,500 retire+new pairs now read as moves).
- Configs for the recalc are edited **uncommitted** in the worktree
  (`toml_recalc.py` in the session scratch dir reproduces them): brampton (groups),
  burlington, kingston, durham, guelph, peel-region, toronto.
- brampton and burlington pre-strip backups verified: stripped under HEAD they equal live
  row for row (255,230 / 64,170 rows), integrity ok.
- Rehearsal rebuilds running detached in the worktree (logs in the scratch dir,
  `rebuild-chain.log`): toronto alone; guelph, kingston (`--join NEIGHBOURHOOD`), durham,
  peel-region in sequence.

## Next

1. Rehearsal results: verify each rebuild, render the worktree with all seven stores
   swapped, read the docs diff, review new flags (expected: brampton 2026-11-22 regroups;
   lambton 2026-09-15 [full] and haliburton 2026-11-14 [location] already seen).
2. After the 11:00 run on 2026-12-05: back up the live stores to
   `backups/2026-12-05-design-recalc/`, redo the restores (brampton, burlington) and the
   rebuilds on main's stores with the same configs, merge the branch, render once, commit,
   ask the owner before pushing.

## Waiting on the owner

- Recommend keeping brampton 2026-11-22 held until the 2027-01-04 revisit, with its rule
  and note updated (its rule "ignore PROP_CODE_DESC" stops being true).
- The open decisions listed in DESIGN.md §6 "Gaps".
