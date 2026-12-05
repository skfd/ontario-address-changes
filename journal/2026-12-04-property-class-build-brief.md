# Brief: build the property-class ruling (brampton groups, burlington address type)

Handed over 2026-12-04 from the scope-principles session. The owner wants to continue the
work here. **Start by showing the owner the group table below and asking for a go. Don't
change stores, configs or code before they answer.** It's late evening for them; if the work
can't finish by about midnight, stop and pick it up the next evening (before the 11:00
`kk-ontario-update` run, the store and TOML must agree, or the import re-hashes the city).

Read first: DESIGN.md §2 (the principles settled today) and §6 "Gaps", where the
property-class ruling is (commit 421ea175e). TODO.md §4 has the 2027-01-04 revisit item.

## The ruling (owner, 2026-12-04)

- **burlington `PROPDESC`** (Property 56,922 · Tenant 1,977 · Address 769 · Tenant Non-Res
  253 · Secondary Building 241 · Park 138 · Creek Block 41 · Block 16 · Road 2 · School
  Lease 2) is not property class. It is the kind of address record, an address type, so it
  is an **ordinary compared field**. `PROPCODE` is its 1:1 code twin: keep it ignored as a
  duplicate. Do NOT put either back into `[classes] status` (status is lifecycle only,
  commit 8e9db459f).
- **brampton `PROP_CODE_DESC`** (assessment property class, 59 values) is **tracked with
  exact value groups**: a change between groups is news, a change within a group is not a
  change. A value not in any group counts as its own group, so a move into it is news until
  reviewed. (Fill = improvement and clear = withdrawal are §2 rules that aren't built yet;
  until then fills/clears behave as today. Say so; don't build them here.)
- The owner said "agree with both. let's do exact groups and revisit this question in a
  month". The open question is whether residential -> commercial condo inside a
  reassessment batch is news or a recode. Leave it to the 2027-01-04 revisit.

## Draft groups (owner has NOT confirmed yet: show them, ask)

| Group | Values (rows in the 2026-12-04 pull) |
|---|---|
| Houses | Single Family Detached 128,976 · Semi Detached 34,076 · Freehold Townhouse 16,005 · Condo Townhouse 10,122 · Link Home 3,014 · Stacked Townhouse 1,785 · Condo Single Family Detached 497 · Condo Semi Detached 115 |
| Apartments | High Rise MultiResidential Apt 10,536 · Condo Apartment 10,472 · Low Rise MultiResidential Apt 3,628 · Low Rise Condo Apartment 887 |
| Retirement & care | Low Rise Retirement 713 · High Rise Retirement 632 · Group Home 17 |
| Live/work | Live/Work Residential 243 · Live/Work 218 · Live/Work Commercial 172 |
| Commercial & office | Commercial 5,928 · Commercial Condo 1,449 · Office 549 · High Rise Office 22 · Day Care 15 |
| Industrial | Industrial 3,461 · Industrial Condo 1,044 |
| Public & institutional | School 282 · Place Of Worship 150 · Government 55 · Recreation (non commercial) 49 · Institutional 38 · Fire Station 18 · Police Station 10 · Ambulance Station 9 · Hospital 3 |
| Vacant land | Non - Buildable Land 2,176 · Vacant Residential 328 · Vacant Commercial 70 · Vacant Industrial 57 · Vacant Institutional 26 · Vacant - Other 13 |
| Farm | Farm 338 |
| Parks & open space | Municipal Park 1,576 · Open Space 796 · Stormwater Management Pond 179 · Cemetery 31 · Conservation Authority Land 30 |
| Roads & reserves | Road Parcel 7,117 · One Foot Reserve 4,039 · Road Widening 1,956 · Easement 19 · Transit Shelter 5 · Buffer 1 |
| Utilities & rail | Railway 145 · Communication Tower/Building 66 · Hydro Corridor 29 · Hydro Transformer Station 20 |
| Other | Residential - Other 134 · Other 36 · Condo Common Elements 11 |

Judgement calls to point out: Residential - Other in Other (not Houses); Day Care commercial
(not public); Live/work its own group; Retirement separate from Apartments; Non-Buildable
Land vacant (not parks); Cemetery a park (not public). Spellings above are exact, including
"Non - Buildable Land" and "Vacant - Other".

Under this table the brampton 2026-11-22 flag batch reads: Industrial -> Commercial Condo
(146) news, Low Rise MultiResidential Apt -> Commercial Condo (68) news, Condo Apartment ->
High Rise MultiResidential Apt (144) not a change.

## Build plan, once the owner says go

1. **Back up the live stores** (`data/brampton/brampton.db`, `data/burlington/burlington.db`)
   to `backups/2026-12-04-property-class/`.
2. **Restore the pre-strip stores** saved earlier today:
   `backups/2026-12-04-flag-rules/brampton.db` (before cd1b17c80 stripped PROP_CODE_DESC)
   and `backups/2026-12-04-status/burlington.db` (before 8e9db459f stripped PROPCODE/PROPDESC).
   Both have the same snapshots as live (brampton 164 snapshots, 250,727 keys; burlington 94,
   60,402 keys; only span counts differ). Counts aren't proof: before swapping, project the
   un-ignored field(s) out of each backup, re-hash, and compare span-for-span with live (as
   `tools/rebuild_from_pulls.py` does), plus `PRAGMA integrity_check`. Burlington: since
   PROPCODE stays ignored, the restored store must have it stripped
   (`tools/backfill_props_hash.py --reapply-ignore --city burlington`). If the restore route
   fails a check, fall back to `tools/rebuild_from_pulls.py --city <slug> --old-rev HEAD`
   (kingston's 108 pulls took ~17 min today; brampton has 164 and ~29 GB of history: run it
   detached with Start-Process and its own log, per the long-migrations note).
3. **Configs**: brampton.toml: drop PROP_CODE_DESC from `ignore_fields`, add the groups, and
   update the comment block (it says "ruled technical"). burlington.toml: drop PROPDESC from
   `ignore_fields` (PROPCODE stays), fix its comment.
4. **Code**: a value-groups setting in `src/registry.py` (validated: each value in one group
   only) and in `src/diff.py` `field_changes` (old and new both non-blank and in the same
   group -> skip). Tests next to the existing diff tests. Consider documenting the key in the
   city-tune skill's references.
5. **Flag 2026-11-22 brampton [PROP_CODE_DESC]** is filed `technical` with rule "ignore
   PROP_CODE_DESC", which becomes false. Recommend to the owner: keep the day held until the
   2027-01-04 revisit, and update the flag's rule/note to say so. Their call. Expect a
   regrouped flag after the re-render (the field set's row count shrinks): review it too.
6. **Re-render** (`python run.py report`) and **read the `docs/` diff before committing**:
   smaller property-class changes across both cities' histories will publish at once (only
   mass events are held). Report what appeared.
7. Update DESIGN.md §6 "Gaps" (property class built), commit each working step, and tell
   the owner when it's done. Ask before pushing.

Measured facts behind this, if needed: the value tallies come from the vault's latest pulls
(`C:\Users\kk\Code\.address-cache\brampton-2026-12-04.geojson`,
`burlington-2026-12-02.geojson`); the 11-22 batch details are in flags.toml.
