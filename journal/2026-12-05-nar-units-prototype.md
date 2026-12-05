# 2026-12-05 — NAR units on our points: prototype

Asked (from the prior-art session): design and prototype how the NAR's unit rows attach to
our municipal points, so a building we hold as one point shows its units. Close the ~0.7 M
unit gap found in `2026-12-05-prior-art-gap.md`. No stores, TOMLs, vault or design-recalc
branch touched; no recalc.

## State

- Branch `claude/nar-units-946348` (worktree `.claude/worktrees/nar-units-946348`), not
  merged, not pushed.
- `prototype-nar/units/units.py`: `extract` (NAR CSVs filtered per slug into the gitignored
  `prototype-nar/units/cache/`) and `match` (stores opened `mode=ro`, results to
  `prototype-nar/units/results/`). Run against the main checkout's `prototype-nar/data/`
  and `data/`, since the worktree has neither.
- `prototype-nar/UNITS.md`: match rates, failure modes, vintage churn, the proposal and
  six open decisions. TODO.md §2 has the pending-decision line.

## Numbers (NAR 202606)

| | NAR units attach | units gained | buildings gaining |
|---|---|---|---|
| toronto | 99.3% | 849,509 | 61,090 |
| kitchener | 97.5% | 5,127 (3,276 where we list none) | 2,590 |
| mississauga | 99.5% | 59,770 (56,468 where we list none) | 8,339 |
| london | 99.7% | 69,998 | 6,342 |
| grey (parcels) | 71.6% | 7,014 | 1,278 |

202507 → 202606 moved 0.7% of Toronto's units; no ADDR_GUID ever changed label.

## How it got there

- First pass on grey matched 72% of civics. Its `city` prop is hand-typed: 4,473 blank and
  60-odd spellings. The NAR also puts types inside names ("Concession 2 WGR" with no type)
  and orders words differently ("Grey 13 RD" vs "GREY ROAD 13"). A sorted-token "bag" tier,
  a fix-up table for `city`, a no-municipality tier, leading zeros ("046365") and ordinals
  took it to 91%. Its residual unit gap is addresses absent from the parcel layer
  (second frontages, a guess), not matching.
- Toronto went from 98.2% to 99.3% of units once its own abbreviations were mapped (Crcl,
  Crct, Laneway).
- Mississauga's canonical `street` is the bare name; the script rebuilds it from props.
- Kitchener's NAR points sit 1 m from ours: StatCan took the city's layer.

## Corrections after review (same day)

- Mississauga is held twice: peel-region lists 115,898 of its units. Matched too
  (`SLUG_CONF` peel-region), the NAR adds 23,982 there, 14,799 at civics Peel lists bare,
  not the 59,770 the mississauga store alone suggests. Precedence must be per municipality
  across stores.
- NAR `BG_` coordinates are building points (1 m from kitchener's own). `BF_REPPOINT_*`
  is the blockface point (~40 m off). The prior-art journal's "blockface centroids" line
  and the memory note were wrong about BG; memory corrected.
- Toronto: constant ~17 m offset (ours 6 m N, 16 m E of the NAR); TODO.md follow-up.
  1,463 pairs over 500 m carry 3,554 units (0.4%); 140 are not explained by duplicate
  points and are likely wrong attachments.
- Kitchener letter-suffix tier would close 139 of 598 unmatched civics. Toronto's 114
  blank-normalised labels are bare "APT".
- Attribution: the licence's value-added wording ("Adapted from Statistics Canada, …
  This does not constitute an endorsement …").
- Only the store and link table are independent of the design-recalc. The quiet line and
  the improvement/withdrawal display are what that branch builds.

## Next

Owner decisions in UNITS.md. If approved: a NAR vault source, `data/nar/nar.db`, and
`tools/nar_link.py` from `units.py match` (nearest-point rule at ambiguous civics, the
suffix-letter tier), then the site view once the design-recalc has built the improvement/withdrawal display.
