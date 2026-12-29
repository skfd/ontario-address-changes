---
name: review-flags
description: Review the flagged change events holding content off the public site - triage each open flag in flags.toml as a business change (publish), a technical feed change (suppress + config rule), or a data bug (suppress + vault verdict/repair), file the verdict with a date, and re-render. Use when the user asks to review flags, work through the flag queue, or asks why a day's changes are missing from a city's public report; also when the daily run prints FLAGGED lines or logs/flags.html shows open entries.
---

# Review flags

The editorial half of the flag pipeline. `src/flags.py` holds any homogeneous
mass event (mass add, mass removal, same-field sweep) off the public site until
a verdict lands in `flags.toml`. This skill is how verdicts land. The goal of
the site is to show **business changes only** — what actually happened in the
city — never feed mechanics and never data bugs.

Every review must end in one of exactly three verdicts, and the queue must
shrink permanently: a `technical` or `bug` verdict without a rule that stops
the same flag recurring is an unfinished review.

## Workflow

1. **List the queue** (oldest first — age is content held off the site):

   ```
   python .claude/skills/review-flags/brief.py
   ```

2. **Brief one flag**: `brief.py <slug> <date>`. It prints sample rows with
   old->new values, the full value-transition distribution, street spread for
   adds/removals, this city's past flags with the same signature, and the
   vault's day verdict. If the brief is not enough to decide, escalate the
   diagnosis — `data-integrity` for "is this pull trustworthy", `city-tune`
   for "is this config right" — then come back here to file.

3. **Decide.** The discriminator is homogeneity and reader-relevance:

   | Verdict | It means | Tell-tales |
   |---|---|---|
   | `business` | The city really changed; a reader should see it. | Heterogeneous rows; adds clustered on few streets (subdivision); a rename/renumber a municipality would announce; vault verdict `real`. |
   | `technical` | The feed changed, the city didn't. | One field recoded 1:1 across the sweep; value-preserving restyles (case/whitespace/token order); uniform coordinate shifts; field appearing/vanishing everywhere; vault verdict `schema`. |
   | `bug` | The data is not true of the world. | Replayed/duplicated batches (adds spread evenly citywide, often removed again next day); truncation just under the guards; stripped values; vault verdict `artifact`. |

   Unsure? Leave it open with a `note` saying what is missing. Open holds; an
   unreviewed flag is never a clean bill of health.

4. **File the verdict** by editing the entry in `flags.toml` in place (never
   delete entries; never touch other entries):

   ```toml
   status = "reviewed"
   verdict = "technical"
   reviewed = "<today YYYY-MM-DD>"
   rule = "datasets/<slug>.toml: ignore_fields += STREET_TYPE"
   note = "1:1 recode AVE->Avenue on all 83 rows; full echoes it; no address moved."
   ```

5. **Make the rule real** — the verdict alone only hides one day:
   - `technical` → the config change that prevents the recurrence, via
     `city-tune` conventions (`ignore_fields` for noise, a `[classes]` entry
     if it should publish humanized instead of suppressed). `rule` names the
     edit. If a `[classes]` entry is the fix, the event will publish under
     that class — that is a business reclassification, not a suppression.
   - `bug` → the vault verdict (`addressvault review`) and, if the bad
     snapshot is in this repo's store, the repair path in
     `data-integrity/references/repair.md`. `rule` names both.
   - `business` → no rule (`rule = ""`); a one-off publish needs none. If the
     vault flagged the same day, file its verdict as `real` so the two
     ledgers agree.
     **Exception, a lasting class rule:** when the owner rules `business` on a
     `mass-modified` day whose field set is one non-identity field `F`
     (optionally plus `full`) — a hamlet, community or ward sweep — add `F` to
     the city's `[classes]` boundary entry in `datasets/<slug>.toml`
     (`boundary = [..., "F"]`, creating the entry if there is none; a comment
     with the field's sampled values and the verdict date, per `city-tune`).
     Later sweeps of `F` alone are then class-exempt (`_class_exempt` in
     `src/flags.py`) and publish as Boundary Changes. A `[F, full]` sweep still
     flags (the subset rule), and that is fine: the full address changed too.
     Check `registry.load('<slug>')` still loads and name the edit in `rule`.
     Do this in an interactive or monthly session, or headless right after
     filing the owner's verdict. It only follows an owner `business`; it is
     never an automatic path, and the auto pass never files these days.
     Example: oxford `Community`, after the owner's 2026-11-11 verdict.

   If any rule edited `ignore_fields` or `keep_fields`, finish the job in the
   store before that city's next import — back the DB up, then
   `python tools/backfill_props_hash.py --reapply-ignore --city <slug>` — or
   the change is half-applied and the next import re-hashes the whole city
   (city-tune step 6; the 2026-08-20 review missed this for 8 cities).

6. **Re-render and verify**: `python run.py report --city <slug>`, then check
   the console — a `business` verdict must stop printing `held ...` for that
   day, a `technical`/`bug` one must keep holding without the FLAGGED line
   reappearing. `logs/flags.html` is the human view of the queue.

7. **Commit** the ledger edit, any config edits, and the re-rendered docs
   together, one commit per review session, message like
   `Review flags: brant 2026-06-17 technical (STREET_TYPE restyle)`.

## The GitHub queue

Every open flag-day is also a GitHub issue (label `flag`) on
skfd/ontario-address-changes, opened by `tools/flag_issues.py open` with the
brief inside it, so the operator can review from a phone. The pass
`review-flags.ps1` (daily 07:00 and 17:00) runs `open`, files the operator's
comments (`apply`), launches this skill headless for what is left (`inbox`),
then `publish` renders, commits, pushes and closes what is answered.

**Late entries.** Re-measuring an old day can record a new entry on a day whose
issue is already answered. `open` compares the day's open entries with the
issue's body; for one the body does not show, it rewrites title and body, names
the entry in a comment, reopens the issue if closed, drops the old `verdict:*`
label and puts `needs-triage` back, so it reaches `inbox` like a new day.
Verdicts already filed stand: read and answer only what is open.

The words the operator can answer with are explained once, in
`FLAGS-GUIDE.md` at the repo root (each issue's footer links there): the
verdicts, `vault:`, `rule:`, `standing business|technical [until ...]` (files
the day and rules on the same city + signature + field set for 90 days, 180
at most), `go` (approves Claude's latest proposal on the issue), and, on
source-alert issues, `discover`. **`go` is not headless work**: `apply`
labels the issue `go` and replies with the next monthly discussion date;
`inbox` leaves `go` answers out; never carry out what one approves from the
scheduled pass. `python tools/flag_issues.py approved` lists the open `go`
issues for the interactive session that does them. When proposing a fix that
needs the owner's approval, end with a "Say go and I'll ..." sentence: that is
the line the `go` reply quotes. `refresh-bodies [--dry-run]` rewrites the
open issues' bodies to the current text.

**Notifications are mentions only** (2026-12-04): the owner watches the repo
at "participating and @mentions", and each pass runs `quiet` after `auto` to
re-mute the threads their own comments re-subscribed them to. So a bot
comment reaches them only if it starts with `@skfd`. Post through
`comment(n, body, mention=True)` when a decision waits on them (a proposal
ending "Say go and I'll ...", a vault question) or when answering their
question; plain `comment(n, body)` for "filed", "published", near-miss notes
and other bookkeeping.

When you are working the inbox, **file through the tool, not by hand**:

```
python tools/flag_issues.py inbox                 # what is waiting, and why
python tools/flag_issues.py file <n> --verdict technical --rule "..." --note "..."
python tools/flag_issues.py file <n> --verdict bug --rule "..." --note "..." --vault artifact
python tools/flag_issues.py propose <n> --verdict business --note "evidence; what would settle it"
```

`file` edits flags.toml in place (step 4), calls `addressvault review` for
`--vault`, posts what it did on the issue and relabels it. It refuses
`business` and vault `real` unless `--from-comment <id>` names the owner's
comment saying so: those two verdicts publish a claim, and they are the
operator's. When the operator has ruled `technical`/`bug` on the issue, the
inbox item carries their note and `comment_id`; make the rule real (step 5)
and file with `--from-comment`. Write every `propose` note so it can stand as
the record: an owner who answers with the bare verdict word agrees with your
reading, and its reasoning is filed as the note ("Owner agreed with Claude's
reading: ..."). In headless mode skip steps 6-7: the wrapper
renders, commits and closes.

### The owner's questions

An owner comment that is no command word is a question. `issue_questions.py
mark` labels the issue `question` at the start of the pass, and after publish
a separate read-only run answers it per `answer-question.md` (in this folder);
`issue_questions.py post` puts the answer on the issue. They are not in
`inbox`: when triaging, leave them alone. In an interactive session, answer
with `issue_questions.py post <n> <file>`, which also clears the label.

### Standing rulings

A campaign that flags almost daily (simcoe's Orillia point correction, york's
Markham point clean-up) can be answered once. The owner comments on one of
its issues:

```
standing business [until YYYY-MM-DD]
where MUNI=ORILLIA          (zero or more where FIELD=VALUE lines)
The Orillia address-point correction, street by street.
```

`apply` files that issue's day as a plain verdict comment would (`standing
technical` goes to you for the rule, as `technical` does; file it with
`--from-comment` as usual) and appends a ruling to **`standing.toml`** at the
repo root, one per signature and field set the day carries: id, slug,
signature, fields, verdict, where, until, note, created, from_issue,
from_date, from_comment_id, comment_url. `until` defaults to 90 days and may
not pass 180, or lie in the past; `apply` refuses those with a reply, as it
does a ruling with no note. Only the owner's comments make rulings.

`flag_issues.py standing` runs in `review-flags.ps1` right after `apply`, so
it files before you triage. For each open issue dated on or after a ruling's
origin day, with no owner comment waiting, whose every open entry a ruling
covers (same slug, signature and field set, not expired, not revoked), it
measures the day (tools/standing.py):

- the vault has no unanswered anomaly row for the day;
- each `where` matches at least 95% of the flagged rows (props or canonical
  fields, case-insensitive);
- a business ruling on `location`: the moves are not one uniform shift
  (resultant of the unit move vectors / moves < 0.5), and under 5% of the
  keys moved location-only in the previous 30 snapshots;
- the day is at most 3x the largest day already ruled business for that slug,
  signature and field set.

When no single ruling fits, rulings with a `where` and the same verdict are
tried together (york days with both Vaughan and Markham moves): 95% of the
rows must fall under one or another of them, and the uniform-shift check also
runs on each ruling's own rows (from 10 distinct moves). The filing names every
ruling used.

All pass: it files the day as "the operator's standing ruling S-<id>", with
the ruling's note and the measured values as the note (a technical ruling
reuses the rule its origin day was filed with). `_file` re-reads the ruling
from standing.toml and checks it still traces to the owner's `standing`
comment; nothing else lets anyone file `business` without a comment. One
fails: one reply naming the check and its numbers (marked
`<!-- standing-check -->`), and the issue stays for normal triage: triage it
as you would any other, and never re-file it under the ruling. A day it
cannot measure (vault down, no store) is skipped and retried next pass.
Issues labelled `on-hold` or `go` are left alone.

**To revoke a ruling**, edit standing.toml by hand: add `revoked =
"YYYY-MM-DD"` to its block. Never delete or rewrite an entry; the file is
append-only, like flags.toml's history. Commit it with the next publish (it
is staged with flags.toml).

### Automatic business (owner's decision, 2026-12-04)

`flag_issues.py auto [--dry-run]` runs after `standing`, before you. It
files `business` itself on three classes of day (`tools/auto_business.py`,
thresholds at its top): **point corrections** (`mass-modified [location]`),
**units listed** and **subdivision adds** (`mass-added`). Every open entry of
the day must fall in one class and pass all its checks; a mixed day, a
`mass-removed`, or any failed check is not filed. Area sweeps
(`mass-modified [F]`) are not a class: after an owner `business` they get a
boundary class rule instead (step 5). It skips issues with an
owner comment waiting, labelled `on-hold`/`go`/`vault-only`, covered by a
standing ruling, or already answered once by it or by `standing`.

- Filed: the ledger note starts `[auto:<class>]` with the measured values;
  labels `auto-business` and `verdict:business`; one comment with the
  numbers. An unanswered vault row blocks it, except pure growth on an add
  day (vault `features`, net within 5% of the adds, under 2% rewritten),
  which is answered `real` with it.
- Near miss (every entry has a class's shape, but a check failed): one
  comment `auto: not filed: <checks, numbers>` (marked `<!-- auto-check -->`,
  never repeated), and the day is yours to triage as usual.
- No shape (some entry fits no class: a mass removal, a field recode): no
  comment, not measured; triage as usual.
- `_file_auto` is the only path: it measures the day itself and takes no
  verdict or result from a caller. `file` has no flag for it.

**Undo.** The owner reverses an automatic filing on the issue:

- `hold`: `apply` calls `flags.override(slug, date, "open")`; the day is
  open and held again, labelled `on-hold`.
- `technical` / `bug`: the inbox item carries `override: true`. Make the
  rule real as usual and file with `file <n> --from-comment <id> ...`; on an
  `auto-business` issue `file` uses `flags.override`, which rewrites only
  entries whose verdict is business and whose note starts `[auto:`, and keeps
  `overrode = "business [auto:<class>] <date>"`. It refuses without the
  owner's comment saying that word.
- `business`: a confirmation; the issue closes at the next publish.

An override removes `auto-business` and `verdict:business`. `publish`
re-renders any city whose ledger changed, so the events leave the site, and
keeps an `auto-business` issue open 7 days after its filing.

## Hard rules


- Headless Claude never files `business` by hand. The only automatic
  `business` comes from the `auto` step's own checks; never run it to get a
  day filed, never edit flags.toml to the same effect, and never copy an
  `[auto:` note into a filing of your own.
- Never delete or rewrite a ledger entry's identity fields; reviewed history
  is the calibration record for the signatures.
- Never weaken thresholds in `src/flags.py` to make a queue go away; a city
  that flags weekly has a config problem — fix it with `city-tune`.
- A verdict changes what the public site shows. When genuinely torn between
  `business` and anything else, hold (leave open) — a real story delayed
  beats a fabricated story published; every mass event reviewed before this
  system existed (51 of them) turned out to be a non-story.
