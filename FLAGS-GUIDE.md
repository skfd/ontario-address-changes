# Answering flag issues

How to answer the GitHub issues the flag bot opens. Written to be read on a
phone. Every issue has a short footer listing these words and linking here.

## What a flag is

When a city's data changes a lot in one day, in one uniform way (thousands
of addresses added, removed, or all changing the same field), the site holds
that day's change off the public pages. It waits for a verdict. The bot opens
one issue per city-day, with the evidence inside.

You decide what kind of change it was:

- **business**: the city really changed. A reader should see it.
- **technical**: the feed changed, the city did not.
- **bug**: the data is not true of the world.

DESIGN.md §2's words work too: `news` files as business and `not a change` as
technical. The ledger, labels and standing rulings keep the old words. There is no
`improvement` verdict yet: improvements (fills, values coming back) no longer flag,
and units listed or points corrected still go through business.

How to tell business from technical:

- **Business** is anything a reader would see as an address change. That
  includes the register getting more exact: units listed for the first time,
  points moved onto the right building.
- **Technical** is bookkeeping attached to an address: roll numbers, parcel
  ids, property class.

## What the vault question is

The address vault keeps every raw pull and runs its own checks. When it also
flagged the day, the issue shows a **Vault** section with its own question:
did the addresses really move?

- `real`: yes, the world changed.
- `schema`: the source changed what it publishes, not the addresses.
- `artifact`: what arrived is not true of the world (a broken or replayed pull).

An issue flagged by the vault alone ("vault-only") takes only these words,
plus `hold` and `go`. An issue flagged by both stays open until both
questions have an answer.

## How to answer

Comment on the issue. The **first line** starts with one word. Bold or
italics are fine. Put your reasoning after the word or on the next lines.
That note is the record.

One word per comment. `hold` and `go` are two comments: in one comment, the
second word is only read as part of the note.

Only the repository owner's comments are read. Anyone else's are ignored:
the repo is public.

**When things happen:** a pass runs every day at **07:00 and 17:00**. It
reads what you wrote since its last reply, files it, re-renders the city,
pushes, and replies on the issue. Expect a reply by the next pass.

**Notifications:** you watch this repo at "participating and @mentions", and
each pass mutes the issue threads again after reading your comments. So
GitHub notifies you only when a bot reply starts with **@skfd**, which it
does when:

- a decision is waiting on you (a proposal, a vault question still open, a
  stale-source alert, a discovery report);
- it answers your comment and could not do what you asked (a note missing,
  a standing ruling refused, an undo that failed);
- it answers a question you asked (see [Asking a question](#asking-a-question)).

"Filed", "published", "closed" and near-miss notes stay silent. They are on
the issue if you look.

## A new entry on a day you already answered

Measuring an old day again can turn up a change that was not flagged the first
time. The issue then reopens with a comment naming the new entry, and its title
and text are rewritten to match. Your earlier verdict stands; only the new
entry needs one. The next pass posts a reading, and mentions you if it is yours
to answer.

## Asking a question

A comment that does not start with one of the words below is a question. Ask
in your own words: "can this be closed?", "please advise on the vault
question". Works on open flag issues and source alerts.

Next pass: a read-only Claude run looks into it (the thread, the ledger, the
city's data) and replies on the issue with an answer and, where one fits, the
word it recommends. Up to three questions a pass; the rest wait for the next.
**An answer files nothing.** Reply with the bare word to agree with it.

Leave a verdict and a question between two passes and both are handled, the
verdict first. Put the question in a comment of its own, with a question mark:
under a verdict word it is read as part of the note.

## The words

### `business` [note]

The city really changed; publish it. **Owner only**: Claude can never file
it by hand, even when it is sure. The one exception is the pass's own checks
on three kinds of day (see [Claude files some business days
itself](#claude-files-some-business-days-itself)).

On an issue labelled `auto-business`, `business` just confirms the automatic
filing: the issue closes at the next pass instead of waiting 7 days.

Next pass: filed in `flags.toml`, the city's pages re-render with the day
shown, the bot pushes and replies with the commit. The issue closes once the
vault question, if any, is answered too.

### `technical` [note]

The feed changed, not the city. The day stays hidden.

A technical verdict is only finished with a config rule that stops the same
flag coming back. Next pass: headless Claude (up to four issues a pass)
writes that rule, files the verdict and says what it changed. Add a line
`rule: ...` to tell it what you have in mind.

Claude may also file `technical` on its own when a day is plainly technical.

### `bug` [note]

The data is not true of the world. It stays hidden, and the vault is told
(`artifact`). Next pass: Claude files it and repairs the store if needed,
the same way as `technical`.

### `hold` [note]

Keep the issue open. Say what is missing, or what is real. Nothing is filed.
Next pass: the bot acknowledges and labels the issue `on-hold`.

### `vault: real|schema|artifact` [note]

The answer to the vault's question. Under a verdict, put it on the second
line: `vault: schema ...`. As a comment of its own, `vault: schema ...` or
just `schema ...` both work. A bare `vault: real` with no note is enough when
it matches Claude's reading (business pairs with real, technical with schema,
bug with artifact) or the verdict you already filed on that day. `real` is
**owner only**. Next pass: filed in the vault.

### `rule: ...`

A line under `technical` or `bug`: the config change you want. Claude makes
it real.

### `standing business|technical [until YYYY-MM-DD]`

A ruling that lasts. It does two things:

1. **Files this day** with that verdict, as a normal verdict would.
   `standing technical` still goes to Claude for the rule.
2. **Records a standing ruling** for future flags of **the same city**, with
   **the same signature and field set** (for example `mass-modified
   [location]`). Until the date, such a flag is filed with this verdict by the
   pass, without asking you.

The date is optional. The default is **90 days** from today, and it can be at
most **180 days** ahead.

Narrow it with optional lines `where FIELD=VALUE` (zero or more), then a note:

```
standing technical until 2027-03-01
where FIELD=VALUE
roll numbers re-issued every month; not a reader's change
```

(`FIELD` and `VALUE` stand for a real field of that city and its value.)

Some days look the same but are not routine. Those days fall back to normal
triage and are not filed by the ruling:

- the vault flagged the same day and its question is still open;
- less than 95% of the flagged rows match a `where` line. Two rulings for the
  same city can cover a day together (Vaughan and Markham points moved on one
  day), as long as neither town's points all moved the same way;
- for a `location` flag: the points all moved the same way (a uniform shift,
  seen in the resultant of the move vectors), or they moved back and forth
  (oscillation). Either one means something other than routine point edits;
- the day is more than 3 times the biggest day you already ruled the same way,
  or it also carries a different signature (a location ruling never files a
  day that also has a mass add).

When a day falls back, the bot says so once on that issue, with the numbers,
and leaves it for you.

A note is required: a bare `standing business` is refused. The ruling covers
days from its own issue's date onward, so it does not sweep up older open
days; answer those one by one. To end a ruling early, ask a session to revoke
it (`standing.toml` keeps every ruling; revoking adds a date).

Use it for a city that flags the same way every week or month, once you have
seen a few of them and they were all the same.

### `go` [note]

Approves what Claude last proposed on the issue: a re-key, a re-point, a row
filter, a floor, an address-vault fix. **It files nothing.**

Next pass: the issue is labelled `go`. The bot replies once, quoting what
was approved, and names the next monthly discussion: **the last Sunday of the
month, at 18:30**. The work is done in an interactive session, at the latest
then. Headless Claude never acts on `go`.

Works the same on source-alert issues, for example to approve a re-point
that a discovery recommended.

### `discover` [note] (source-alert issues)

Source alerts are issues about a source that has stopped working ("source
down") or has not changed in months ("source stale").

`discover` asks for a search. Next pass: headless Claude looks for where
that city's data went and posts its report on the issue (label
`discovered`). At most two per pass; the rest wait for the next one.

On a source alert, `hold` just acknowledges (label `on-hold`), and `go`
approves what the report recommends.

### A bare word

A word on its own (`technical`, nothing else) **agrees with Claude's
reading**. It files that verdict with Claude's reasoning as the note.

It is refused if the word differs from Claude's reading, or if Claude has
not posted a reading yet. Then give your own note.

## Claude files some business days itself

Since 2026-12-04, three kinds of day are filed `business` by the pass
itself: **publish now, undo after**. The checks are plain arithmetic in
`tools/auto_business.py`, never a model's judgement. The day must pass
**every** check of one kind, and **every** held event of the day must be of
that kind. Anything else is triaged as before: Claude proposes, you decide.

- **Point corrections** (`mass-modified [location]`): points re-placed lot
  by lot.
  - The moves do not all point one way (resultant under 0.5, buildings'
    unit rows counted once).
  - Under 5% of the points also moved in the previous 30 snapshots.
  - At most 3x the biggest location day you already ruled business here. A
    city's **first** business location day is always yours.
  - No location day here was ever ruled technical or bug.
  - Under 80% of the rows are units spread out from one shared point (that
    is unit de-stacking, which you ruled technical for mississauga).
- **Units listed** (`mass-added`): the register listing units.
  - At least 90% of the added rows carry a unit.
  - Every one of them sits on a number and street already listed.
  - Removals that day are under 10% of the adds.
  - Under 5% of the adds reappear among the removals (that would be a
    re-key, not new addresses).
- **Subdivision adds** (`mass-added`): a new subdivision.
  - Few streets: at most 5, or one per 20 adds.
  - At least half the adds are on streets that were new, or had at most 10
    addresses.
  - The same removals and re-key limits as units listed.

**Area reassignment is not one of them.** A sweep of one area field
(hamlet, community, ward; `mass-modified [FIELD]` or `[FIELD, full]`) looks
the same as a land-use or service-zone recode, so it stays yours. Once you
rule one `business`, Claude makes it lasting instead: the field goes into the
city's `[classes]` boundary entry in `datasets/<slug>.toml`. Later sweeps of
that field alone are then not flagged; they publish as **Boundary Changes**.
A sweep that also changes `full` still flags, because the full address
changed too. Example: oxford `Community` (hamlets), after 2026-11-11.

The vault: an answered vault question is fine, and an unanswered one blocks
the filing, with one exception. On an add day, a vault `features` row that
shows the same growth (within 5% of the site's adds, under 2% rewritten) is
answered `real` along with it.

**What you see.** The issue gets the labels `auto-business` and
`verdict:business` and one comment with the measured numbers. The day
publishes at that pass. A near miss, a day shaped like one of the three
kinds that failed a check, gets one comment, `auto: not filed: ...`, naming
the checks that failed, and goes on to normal triage. It is never retried. A
day that fits none of the kinds (a mass removal, a field recode) gets no
comment at all.

**To undo**, comment on the issue within 7 days (it stays open that long):

- `hold` + note: the day is held off the site again from that pass, and the
  issue stays open, on hold.
- `technical` or `bug` + note: as usual; Claude writes the rule and the
  automatic filing is replaced. The day leaves the site at the next render.
- `business`: confirms it; the issue closes at the next pass.

The ledger keeps the reversed filing as `overrode = "business [auto:<class>]
<date>"`. A reversed day is never filed automatically again. The monthly
discussion reports filings and reversals per kind, and proposes dropping a
kind that you reverse more than 1 time in 20.

## A verdict covers the whole city-day

One verdict lands on every held event of that city on that day. It cannot
be split. What each held event covers:

- **mass-added** holds *all* of the day's added addresses, not just the
  uniform ones.
- **mass-removed** holds *all* of the day's removals.
- **mass-modified [fields]** holds every row whose changed fields are exactly
  that set. For `[location]`, that is every row that only moved.

So `business` publishes everything those events hold, and `technical` or
`bug` hides all of it.

## Mixed days

Sometimes real changes ride along with noise on the same day. `technical`
would hide the real ones. `business` would publish the noise.

**Answer `hold`, and say what is real.** The lasting fix is not a split
verdict. It is a config change or a re-key that stops the noise from
happening. Claude proposes it on the issue; reply `go` to approve it. Once
the noise is gone, the real rows publish without a flag.

**Example: haliburton 2026-11-14.** About 1,750 adds and 1,750 removals.
Haliburton's identity key is number + street + township + coordinates, so
any respelling or parcel-centroid edit retires one row and adds another:

- 925 were the same address with the apostrophe dropped from the street
  (Trapper's Trail Rd to Trappers Trail Rd);
- 417 + 249 were parcel centroids that moved a few metres;
- about 150 were real: 82 parcels gained a civic address, 62 changed
  address, and a few came and went.

The proposal: re-key haliburton on the roll number (ARN) with a full-history
replay. Then the apostrophes become one-time street modifications, the
centroid moves become location modifications a floor can absorb, and the
~150 real changes would publish unflagged. (It is licence-blocked, which
does not change how the day is read.) The answer to give: a `hold` comment,
then a separate `go` comment to approve the re-key.
