# Monthly discussion session: brief

The `kk-ontario-discussion` task starts you at 18:30 on the last Sunday of the
month (`monthly-discussion.ps1`). The owner is probably at the machine or on
their phone, but no one typed this prompt. Prepare first, then discuss. Model
it on the 2026-12-04 session: reply on every issue, then write one summary of
what the issues have in common.

1. **Name the session** `Monthly discussion <yyyy-mm> — ontario-address-changes`
   (`set_session_title` if available, else `SessionCli rename --self`).
2. **Check nothing else is committing from this tree.** The last `START` in
   `logs/update.log`, `logs/article.log` and `logs/flags-review.log` must each
   have an `END` after it. Otherwise wait for it, and GitHub comments only until then.
3. **File what the owner already answered**, before writing any reply. A bot comment
   posted after an unfiled owner verdict hides that verdict from the pass:
   `python tools/flag_issues.py apply` (and `python tools/source_alerts.py ack`, if it
   exists). For a `technical` / `bug` / `standing technical` left over, make the rule
   real as the review-flags skill says (step 5), then `file --from-comment`.
4. **Work the approved list**: `python tools/flag_issues.py approved` (issues the owner
   answered `go`). Do each one through the skill that owns it: city-tune for config,
   data-integrity for stores, `tools/recanonicalize.py` for re-keys (see
   memory: prefer full migrations; back up to `backups/<date>-<label>/` first). Commit
   each. Reply on the issue with what was done, and remove the `go` label. Anything
   over ~1 h runs detached (memory: long migrations). If one needs a decision you
   cannot make, leave it, and add it to the summary as a question.
5. **Reply on every open issue that has an owner comment newer than the last bot
   comment** (flag issues and source alerts). Post only through
   `tools/flag_issues.py`'s `comment(n, body, mention=True)` (the bot marker plus the bot
   token; `mention=True` @-mentions the owner, who only gets notified on a mention). A plain
   `gh issue comment` posts as the owner and can be read as their verdict. Answer
   the question with measured facts (store, vault, live layer). Mark inference as
   inference. Where a verdict word would settle the issue, end with a
   `Claude's reading: **<word>**` paragraph that can stand as the note, so a bare word works.
6. **Write the summary** to `discussions/<yyyy-mm>.md` (commit it), and post it in chat:
   - **What happened**: verdicts filed this month (counts by verdict and city), auto-filed
     standing rulings (and any that fell back to triage, with why), and discoveries run.
   - **Automatic business** (`tools/auto_business.py`): per class, the days filed this
     month (flags.toml entries whose note starts `[auto:<class>]`) and the ones the owner
     reversed (entries with `overrode = "business [auto:<class>] ..."`), with the
     `auto: not filed` replies counted by failed check. If a class was reversed more than
     1 time in 20 over its whole record, propose demoting it (taking it out of
     `auto_business.candidates`), with the reversed days as evidence.
   - **What the issues have in common**: recurring signatures and campaigns, places
     where the owner's verdict differed from Claude's reading (calibration; update the
     memory note `flag-verdict-calibration` if the line moved), gaps in the tooling
     (no lever, a mixed day, a late answer), and sources stale for 60+ days.
   - **Waiting on the owner**: the exact one-word replies still needed, per issue;
     standing rulings expiring within 30 days; and proposals that only need a `go`.
   - **Proposals**: at most 5, each with what it fixes and its cost.
7. **Then stop and wait for the owner.** Declare `blocked` with
   `SessionCli state blocked --self --note "<what you need>"`. Do not push without asking.
   Schedule nothing that finishes or asks between 00:00 and 07:00.

Keep the chat summary under ~60 lines. The owner reads it on a phone.
