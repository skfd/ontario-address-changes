"""The flag queue as GitHub issues, so a review can happen from a phone.

    python tools/flag_issues.py open       # one issue per open flag-day that has none
    python tools/flag_issues.py inbox      # what is waiting: operator verdicts, unreviewed days
    python tools/flag_issues.py apply      # file the operator's business/hold answers (no model)
    python tools/flag_issues.py standing   # file days a standing ruling covers (tools/standing.py)
    python tools/flag_issues.py auto [--dry-run]  # file business on the three auto classes
    python tools/flag_issues.py file N --verdict V --note N [--rule R] [--vault V] [--from-comment ID]
    python tools/flag_issues.py propose N --verdict V --note N
    python tools/flag_issues.py publish    # render filed cities, commit, push, close their issues
    python tools/flag_issues.py approved   # open issues the owner answered `go` on (flag and source-alert)
    python tools/flag_issues.py refresh-bodies [--dry-run]  # rewrite open issue bodies to today's text

flags.toml (and the vault's own ledger) stay the record; the issues mirror it.
An issue is opened for every (slug, date) holding content off the site -- or
flagged by the vault alone -- with the review brief inside it and the links a
reviewer needs, and it closes only once every question on it has a verdict
filed where verdicts live. The operator answers by commenting; the pass at
07:00 and 17:00 (review-flags.ps1) reads the comment, files it, re-renders,
pushes, and replies with the commit. The words an answer can use are in
FLAGS-GUIDE.md; every issue carries a short footer linking there.

``go`` is not a verdict: it approves what Claude last proposed on the issue (a
re-key, a re-point, a row filter...). ``apply`` labels the issue ``go`` and
says when it will be done; the work waits for an interactive session, and the
headless pass never sees it (``inbox`` leaves it out; ``approved`` lists it).

Two things are never done from a comment by anyone but the repository owner:
a ``business`` verdict (it publishes to the site) and a vault ``real`` (it says
the world changed). Both repos are public, so every other comment is ignored,
and headless Claude is refused those two verdicts outright -- ``file`` demands
the owner's comment id for them. The owner is the login that owns REPO, named
explicitly, never "whoever gh is signed in as".

Two paths file ``business`` without a comment of that day, both re-checking
their own authority: a standing ruling (``_verify_standing`` traces it back to
the owner's comment) and the automatic pass (``auto``, tools/auto_business.py:
``_file_auto`` measures the day itself and files only when every check of one
of the three classes passes). The owner reverses an automatic filing with
``technical``, ``bug`` or ``hold`` (``flags.override``); ``publish`` keeps such
an issue open 7 days for that.

Every write (issues, comments, labels, close/reopen) goes out under the bot
account's token in FLAG_BOT_GH_TOKEN when it is set, so GitHub notifies the
owner of what the bot says; reads, and anything else, use gh's own login. With
the variable unset the bot posts as the owner, as it always did. Either way its
comments are told apart by a marker, not by author: the older ones were posted
under the owner's login.
"""

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import tomllib
from datetime import date as date_t, datetime, time as time_t, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import diff, flags, registry  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import standing  # noqa: E402  (tools/standing.py: standing rulings)
import auto_business  # noqa: E402  (tools/auto_business.py: the three auto classes)

REPO = "skfd/ontario-address-changes"
OWNER_LOGIN = REPO.split("/")[0]
# The bot account's token, for writes only. Unset: writes use gh's own login.
BOT_TOKEN_ENV = "FLAG_BOT_GH_TOKEN"
SITE = "https://skfd.github.io/ontario-address-changes"
GUIDE = f"https://github.com/{REPO}/blob/main/FLAGS-GUIDE.md"
BRIEF = os.path.join(ROOT, ".claude", "skills", "review-flags", "brief.py")

DAY_MARK = "<!-- flag-day: {slug} {date} -->"
DAY_RE = re.compile(r"<!-- flag-day: (\S+) (\d{4}-\d{2}-\d{2}) -->")
BOT_MARK = "<!-- flag-bot -->"
GO_MARK = "<!-- go-ack -->"  # the reply to a `go`; never itself a proposal to approve

LEDGER_VERDICTS = ("business", "technical", "bug")
VAULT_VERDICTS = ("real", "schema", "artifact")
# What only the owner may say: the two verdicts that make a public claim.
OWNER_ONLY = {"business", "real"}

LABELS = {
    "flag": ("5319e7", "a mass change held pending review"),
    "needs-triage": ("fbca04", "nobody has looked yet"),
    "needs-operator": ("d93f0b", "Claude proposed; the operator decides"),
    "on-hold": ("c5def5", "operator asked to keep it open"),
    "vault": ("0e8a16", "the vault flagged the same day"),
    "vault-only": ("0e8a16", "flagged by the vault alone; no site event"),
    "licence-blocked": ("e4e669", "city publishes no pages; a verdict releases nothing"),
    "go": ("1d76db", "owner approved the proposed fix; next interactive session"),
    "auto-business": ("0075ca", "filed business by the tool's own checks; owner can reverse"),
    "verdict:business": ("0075ca", "the city really changed"),
    "verdict:technical": ("bfdadc", "the feed changed, the city did not"),
    "verdict:bug": ("d73a4a", "the data was not true of the world"),
}
VAULT_LABELS = {v: (LABELS[f"verdict:{k}"][0], f"vault: {v}")
                for k, v in (("business", "real"), ("technical", "schema"), ("bug", "artifact"))}

BRIEF_MAX = 30_000  # issue bodies cap at 65,536 chars


# ---- gh ----

def _gh_env(write):
    """The environment for one gh call. A write carries the bot's token as
    GH_TOKEN for that subprocess only -- never set process-wide, or the git
    push in publish could go out under the bot through gh's credential helper."""
    token = os.environ.get(BOT_TOKEN_ENV, "").strip() if write else ""
    if not token:
        return None  # inherit: gh's own login, today's behaviour
    return {**os.environ, "GH_TOKEN": token}


def gh(*args, input=None, check=True, write=False):
    proc = subprocess.run(["gh", *args], capture_output=True, text=True,
                          encoding="utf-8", input=input, cwd=ROOT, env=_gh_env(write))
    if check and proc.returncode:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {proc.stderr.strip()}")
    return proc.stdout


def gh_json(*args):
    return json.loads(gh(*args) or "null")


def ensure_labels(extra=()):
    have = {l["name"] for l in gh_json("label", "list", "--repo", REPO, "--limit", "500",
                                       "--json", "name")}
    want = dict(LABELS)
    for v, spec in VAULT_LABELS.items():
        want[f"vault:{v}"] = spec
    for name in extra:
        want.setdefault(name, ("ededed", ""))
    for name, (color, desc) in want.items():
        if name not in have:
            gh("label", "create", name, "--repo", REPO, "--color", color,
               "--description", desc, "--force", write=True)


def list_issues(state="all"):
    rows = gh_json("issue", "list", "--repo", REPO, "--label", "flag", "--state", state,
                   "--limit", "500", "--json", "number,title,body,labels,state,url")
    out = []
    for r in rows:
        m = DAY_RE.search(r.get("body") or "")
        if not m:
            continue
        r["slug"], r["date"] = m.group(1), m.group(2)
        r["labels"] = {l["name"] for l in r.get("labels", [])}
        out.append(r)
    return out


def comments(number):
    return gh_json("issue", "view", str(number), "--repo", REPO, "--json", "comments")["comments"]


def comment(number, body, mention=False):
    """Post as the bot. ``mention`` @-mentions the owner: only for a decision
    waiting on them or a reply to their own comment. The owner watches the repo
    at "participating and @mentions" with the issue threads muted (2026-12-04),
    so everything else the bot says is silent."""
    if mention:
        body = f"@{OWNER_LOGIN} " + body
    gh("issue", "comment", str(number), "--repo", REPO, "--body", BOT_MARK + "\n" + body,
       write=True)


def relabel(number, add=(), remove=()):
    args = ["issue", "edit", str(number), "--repo", REPO]
    for l in add:
        args += ["--add-label", l]
    for l in remove:
        args += ["--remove-label", l]
    if add or remove:
        gh(*args, write=True)


# ---- what is open, on both sides ----

def open_ledger_days():
    """(slug, date) -> open ledger entries, oldest detection first."""
    days = {}
    for f in flags.load_ledger():
        if f.get("status", "open") != "reviewed":
            days.setdefault((f["slug"], f["date"]), []).append(f)
    return dict(sorted(days.items(), key=lambda kv: (kv[1][0].get("detected", ""), kv[0])))


def vault_changes(days=400):
    """The vault's large-change list, (slug, date) -> row. ``None`` when the
    vault cannot be asked -- which is not the same as no rows: an issue can be
    opened without its vault section, but nothing may be closed on it."""
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "addressvault.cli", "report", "--json", "--days", str(days)],
            capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=ROOT)
        data = json.loads(proc.stdout)
    except Exception as e:  # noqa: BLE001
        print(f"  (vault unreachable: {e})", file=sys.stderr)
        return None
    return {(c["slug"], c["date"]): c for c in data.get("changes", [])}


def site_measured(ds, date):
    """Whether the site's store has a snapshot (imported, or an unchanged-content
    skip) dated ``date`` or later -- i.e. whether the site has diffed that day
    and recorded whatever events it holds. A pull refused by the guards leaves
    no snapshot row, so a vault-only day is not settled until this is true: the
    import that follows a fix can still flag the day (lambton 2026-09-15, #18).
    Read-only; a store that does not exist has measured nothing."""
    path = ds.db_path
    if not os.path.exists(path):
        return False
    uri = "file:" + os.path.abspath(path).replace("\\", "/") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT filename, downloaded FROM snapshots").fetchall()
    finally:
        conn.close()
    return any(diff.snap_date(dict(r)) >= date for r in rows)


def vault_review(slug, date, verdict, note):
    proc = subprocess.run(
        [sys.executable, "-m", "addressvault.cli", "review", slug, date, verdict, "-m", note],
        capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=ROOT)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout).strip())
    return (proc.stdout or "").strip()


# ---- the operator's comment ----

# DESIGN.md §3: verdicts follow §2's buckets. The new words are accepted on input
# and filed as the ledger's words, so history, standing.toml, the labels and
# auto_business's calibration keep reading one vocabulary.
VERDICT_ALIASES = {"news": "business", "not a change": "technical",
                   "not-a-change": "technical"}
_VERDICT_WORDS = "|".join(LEDGER_VERDICTS + VAULT_VERDICTS + ("hold",)
                          + (r"not[ -]a[ -]change", "news"))
_SEP = r"\s*(?:[:=,;]|-+|–|—)?\s*"  # "business: x", "business -- x", "business, x", "business x"
_MD = r"[*_`~]*"  # "**technical**, x" from a phone keyboard is still the word (#17, 2026-09-14)
_FIRST = re.compile(r"^\s*(?:>\s*)?" + _MD + r"(?:verdict\s*[:=]\s*)?" + _MD + r"(" + _VERDICT_WORDS
                    + r")(?![A-Za-z0-9])" + _MD + _SEP + r"(.*)$", re.IGNORECASE)
_VAULT = re.compile(r"^\s*vault\s*[:=]\s*(real|schema|artifact)\b" + _SEP + r"(.*)$",
                    re.IGNORECASE)
_RULE = re.compile(r"^\s*rule\s*[:=]\s*(.+)$", re.IGNORECASE)
_GO = re.compile(r"^\s*(?:>\s*)?" + _MD + r"go(?![A-Za-z0-9'’])" + _MD + _SEP + r"(.*)$",
                 re.IGNORECASE)


def parse_go(body):
    """``go`` on the first non-blank line: the owner approves what Claude last
    proposed. Not a verdict -- it files nothing. ``{"go": True, "note": ...}``,
    or None. Usable on source-alert issues too, where it means the same."""
    lines = [l.strip() for l in (body or "").splitlines() if l.strip()]
    m = _GO.match(lines[0]) if lines else None
    if not m:
        return None
    rest = m.group(1).strip()
    note = ([rest] if re.search(r"[^\W_]", rest) else []) + lines[1:]
    return {"go": True, "verdict": None, "vault": None, "rule": "",
            "note": " ".join(note).strip(), "bare": False}


def parse_verdict(body, vault_only=False):
    """A verdict comment: first non-blank line names the verdict, the rest is
    the note. Optional lines ``vault: real|schema|artifact`` and ``rule: ...``.
    Returns None when the comment is not a verdict at all (a question, a
    remark), so ordinary conversation on an issue files nothing. A ``go``
    comes back as ``parse_go`` returns it (``"go": True``, no verdict); a
    ``standing ...`` ruling as ``standing.parse`` returns it."""
    go = parse_go(body)
    if go:
        return go
    st = standing.parse(body)  # `standing business|technical ...`: tools/standing.py
    if st is not None:
        if vault_only and "error" not in st:
            return {"error": "this day is flagged by the vault alone; a standing ruling covers "
                             "site events, so there is nothing here for it to cover"}
        return st
    lines = [l.rstrip() for l in (body or "").splitlines()]
    lines = [l for l in lines if l.strip()]
    if not lines:
        return None
    m = _FIRST.match(lines[0])
    if not m:
        # `vault: real ...` as a comment of its own: the natural way to answer
        # the vault's question alone (the 2026-12-04 replies asked for it so).
        mv = _VAULT.match(re.sub(r"^\s*(?:>\s*)?[*_`~]*", "", lines[0]))
        if not mv:
            return None
        first = re.sub(r"^[*_`~]+\s*", "", mv.group(2).strip())
        note = " ".join([first] + [l.strip() for l in lines[1:]]).strip()
        return {"verdict": None, "vault": mv.group(1).lower(), "rule": "", "note": note,
                "vault_note": note, "bare": not note}
    word = " ".join(m.group(1).lower().split())
    word = VERDICT_ALIASES.get(word, VERDICT_ALIASES.get(word.replace(" ", "-"), word))
    out = {"verdict": None, "vault": None, "rule": "", "note": "", "bare": False}
    rest = m.group(2).strip()
    # "business." or "business!" is still the word alone.
    note = [rest] if re.search(r"[^\W_]", rest) else []
    out["bare"] = not note and len(lines) == 1
    if word in VAULT_VERDICTS:
        out["vault"] = word
    elif word == "hold":
        out["verdict"] = "hold"
    else:
        out["verdict"] = word
    vault_note = []
    for l in lines[1:]:
        mv = _VAULT.match(l)
        if mv:
            out["vault"] = mv.group(1).lower()
            if mv.group(2).strip():
                vault_note.append(mv.group(2).strip())
            continue
        mr = _RULE.match(l)
        if mr:
            out["rule"] = mr.group(1).strip()
            continue
        note.append(l.strip())
    out["note"] = " ".join(note).strip()
    out["vault_note"] = " ".join(vault_note).strip() or out["note"]
    if vault_only and out["verdict"] not in (None, "hold"):
        # The day has no site event; a ledger word here is a slip of the thumb.
        return {"error": f"this day is flagged by the vault alone; answer with "
                         f"one of {', '.join(VAULT_VERDICTS)} (or hold), not {out['verdict']!r}"}
    return out


def is_bot(c):
    return BOT_MARK in (c.get("body") or "")


def is_owner(c):
    """The repository owner, by login. Not authorAssociation alone, and not the
    account gh is signed in as: with a bot token the writer is someone else, and
    without one the bot's own comments carry the owner's login (the marker is
    what tells those apart)."""
    login = ((c.get("author") or {}).get("login") or "").lower()
    return login == OWNER_LOGIN.lower() and not is_bot(c)


_READING = re.compile(r"Claude's reading: \*\*(\w+)\*\*")


def latest_reading(cmts, before=None):
    """The bot's most recent ``propose`` on the issue (posted before ``before``,
    an ISO timestamp, when given): ``(word, reasoning)``, or None. The reasoning
    is the proposal minus the marker, the reading line and the "Reply ..."
    footer -- the part that can stand as the record if the owner agrees."""
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if not is_bot(c) or (before and c["createdAt"] >= before):
            continue
        body = c.get("body") or ""
        m = _READING.search(body)
        if not m:
            continue
        after = body[m.end():].split("\n", 1)[1] if "\n" in body[m.end():] else ""
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", after)]
        paras = [p for p in paras if p and not p.startswith("Reply ")]
        return m.group(1).lower(), " ".join(paras).strip()
    return None


# The vault's word that says the same thing as each ledger verdict.
VAULT_PAIR = {"business": "real", "technical": "schema", "bug": "artifact"}


def adopt_reading(v, cmts, src, labels=()):
    """A bare verdict word agrees with Claude's reading: file it with that
    reading's reasoning as the note. A bare vault word also agrees with a
    reading of its paired ledger verdict (business/real, technical/schema,
    bug/artifact), and with the owner's own ledger verdict already filed on the
    issue (its ``verdict:*`` label). A bare word that has no reading to agree
    with, or disagrees with it, carries no note and is refused, saying which."""
    if not v or v.get("error") or v.get("verdict") == "hold" or not v.get("bare"):
        return v
    word = v.get("verdict") or v.get("vault")
    vault_word = v.get("vault") and not v.get("verdict")
    if vault_word:
        filed = next((k for k in VAULT_PAIR if f"verdict:{k}" in labels), None)
        if filed and VAULT_PAIR[filed] == word:
            note = (f"Owner answered the vault's question to match the `{filed}` verdict "
                    "already filed on this day.")
            return {**v, "note": note, "vault_note": note, "adopted_reading": True}
    reading = latest_reading(cmts, before=src.get("createdAt"))
    if vault_word and reading and VAULT_PAIR.get(reading[0]) == word:
        reading = (word, reading[1])
    if reading is None or not reading[1]:
        return {**v, "error": (
            f"`{word}` on its own files nothing here: there is no Claude's reading on this "
            "issue for it to agree with, so there is no note to record. Comment again with "
            f"`{word}` and one line saying what this was.")}
    if reading[0] != word:
        return {**v, "error": (
            f"`{word}` on its own files nothing here: Claude's reading was **{reading[0]}**, "
            f"so its reasoning cannot stand as the note for `{word}`. Comment again with "
            f"`{word}` and one line saying why (or a bare `{reading[0]}` to agree with the "
            "reading).")}
    note = f"Owner agreed with Claude's reading: {reading[1]}"
    return {**v, "note": note, "vault_note": note, "adopted_reading": True}


def pending_operator_comment(cmts):
    """The owner's newest verdict comment since the bot last spoke, or None.
    Non-owner comments never count: the repo is public."""
    last_bot = max((c["createdAt"] for c in cmts if is_bot(c)), default="")
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if is_bot(c) or c["createdAt"] <= last_bot:
            continue
        if not is_owner(c):
            continue
        if parse_verdict(c.get("body")) is not None:
            return c
    return None


def unread_operator_comment(cmts):
    """The owner's newest comment since the bot last spoke that is not a verdict,
    or None. It is a question, and tools/issue_questions.py has it answered:
    silence let #17's answer sit unread for four weeks."""
    last_bot = max((c["createdAt"] for c in cmts if is_bot(c)), default="")
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if not is_bot(c) and c["createdAt"] > last_bot and is_owner(c):
            return c
    return None


# ---- `go`: the owner approves Claude's proposal ----

def pending_commands(cmts):
    """``(verdict_comment, go_comment)``: the owner's newest verdict comment and
    newest ``go`` since the bot last spoke, each or None. Apart, because the
    owner can answer ``hold`` and ``go`` between two passes (#78 asked for just
    that), and one reply to either would bury the other."""
    last_bot = max((c["createdAt"] for c in cmts if is_bot(c)), default="")
    verdict = go = None
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if is_bot(c) or c["createdAt"] <= last_bot or not is_owner(c):
            continue
        v = parse_verdict(c.get("body"))
        if v is None:
            continue
        if v.get("go"):
            go = go or c
        else:
            verdict = verdict or c
    return verdict, go


_SAY_GO = re.compile(r"\b(?:say|reply(?:\s+with)?|answer(?:\s+with)?)\s+[*_`\"']*go\b",
                     re.IGNORECASE)
_SETTLE = re.compile(r"What would settle it\s*:", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[.!?](?=\s+[A-Z(\[`*_\"']|\s*$)")


def _sentence_at(text, start):
    line = text[start:].split("\n", 1)[0].strip()
    m = _SENTENCE_END.search(line)
    line = line[:m.end()] if m else line
    return line if len(line) <= 400 else line[:399] + "…"


def proposal_to_approve(cmts, before=None):
    """What a ``go`` approves: the "Say go ..." sentence of Claude's newest
    comment that has one (or else its "What would settle it: ..." sentence),
    among the bot's comments older than ``before``. None when there is none.
    The bot's own replies to an earlier ``go`` are skipped."""
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        body = c.get("body") or ""
        if not is_bot(c) or GO_MARK in body or (before and c["createdAt"] >= before):
            continue
        m = _SAY_GO.search(body) or _SETTLE.search(body)
        if m:
            said = _sentence_at(body, m.start())
            if not _READING.search(said):  # a later bare word must never adopt the reply
                return said
    return None


def next_monthly_discussion(now=None):
    """The next monthly discussion: the last Sunday of this month at 18:30, or
    of next month once this month's has passed (or it is past 18:30 on it)."""
    now = now or datetime.now()

    def last_sunday(y, m):
        first_next = date_t(y + m // 12, m % 12 + 1, 1)
        d = first_next - timedelta(days=1)
        return d - timedelta(days=(d.weekday() + 1) % 7)  # Monday 0 .. Sunday 6

    d = last_sunday(now.year, now.month)
    if d < now.date() or (d == now.date() and now.time() > time_t(18, 30)):
        y, m = (now.year + 1, 1) if now.month == 12 else (now.year, now.month + 1)
        d = last_sunday(y, m)
    return d


def go_reply(proposal, note, now=None):
    """The one reply to a ``go``: what was approved and when it gets done."""
    when = next_monthly_discussion(now)
    lines = [GO_MARK,
             "Approved (`go`). Nothing is filed by this. The work waits for the next "
             f"interactive session: at the latest the monthly discussion on Sunday {when:%Y-%m-%d} "
             "at 18:30. The scheduled passes do not act on it.", ""]
    if proposal:
        lines += ["What was approved:", f"> {proposal}", ""]
    else:
        lines += ["I found no proposal on this issue saying what `go` would do; the session "
                  "reads the thread and asks if it is unclear.", ""]
    if note:
        lines += [f"Your note: {note}", ""]
    lines.append("The issue stays open until that work lands and its question has a verdict.")
    return "\n".join(lines)


# ---- issue bodies ----

def _brief_text(slug, date):
    try:
        proc = subprocess.run([sys.executable, BRIEF, slug, date], capture_output=True,
                              text=True, encoding="utf-8", timeout=600, cwd=ROOT)
        text = (proc.stdout or "") + (("\n" + proc.stderr) if proc.returncode else "")
    except Exception as e:  # noqa: BLE001
        text = f"(brief failed: {e})"
    text = text.strip() or "(brief produced nothing)"
    if len(text) > BRIEF_MAX:
        text = text[:BRIEF_MAX] + "\n... (truncated; run brief.py on the laptop for the rest)"
    return text


def _vault_section(row):
    if not row:
        return ""
    a = row.get("addresses")
    if a is None:
        moved = "no baseline that day to measure against"
    else:
        share = ("rewrite share unmeasured" if a.get("rewritten") is None
                 else f"{a['rewritten']:.3%} rewritten")
        moved = f"{a['net']:+,} {a['unit']} net, {share}"
    v = row.get("verdict")
    state = f"answered `{v}`" if v else "**unanswered**"
    lines = [f"**Vault:** {row.get('why', '')}",
             f"Addresses: {moved}. Vault verdict: {state}."]
    if row.get("note"):
        lines.append(f"Vault note: {row['note']}")
    if not v:
        lines.append("The vault asks its own question about this day; answer it with a "
                     "`vault: real|schema|artifact` line (see below).")
    return "\n".join(lines) + "\n\n"


_PASSES = ("Only the owner's comments are read. The pass at 07:00 and 17:00 files the "
           "answer, re-renders, pushes and replies here.\n")
_GUIDE_LINE = f"What each word does, and what to do on a mixed day: [FLAGS-GUIDE.md]({GUIDE})\n"


def _how_to_answer(vault_flagged, vault_only):
    """The footer on every flag issue: the words, one line each, and the link
    to FLAGS-GUIDE.md, which is the one place they are explained."""
    head = ("## How to answer\n"
            "First line of your comment, then a note (the note is the record). A bare word "
            "agrees with Claude's reading. Anything else is a question: the next pass "
            "answers it here.\n\n")
    if vault_only:
        return (head +
                "- `artifact` -- what arrived is not true of the world\n"
                "- `schema` -- the source changed what it publishes, not the addresses\n"
                "- `real` -- the addresses really moved (owner only)\n"
                "- `hold` -- keep it open; say what is missing\n"
                "- `go` -- approve Claude's latest proposal; done in the next interactive session\n\n"
                + _PASSES + _GUIDE_LINE)
    text = (head +
            "- `business` (or `news`) -- the city really changed; publish it (owner only)\n"
            "- `technical` (or `not a change`) -- the feed changed, not the city; Claude "
            "writes the config rule "
            "(`rule: ...` to steer it)\n"
            "- `bug` -- the data is not true of the world; held, and the vault is told\n"
            "- `hold` -- keep it open; say what is missing, or what is real\n"
            "- `standing business|technical [until YYYY-MM-DD]` -- this day, and the same "
            "flag here for 90 days (180 at most)\n"
            "- `go` -- approve Claude's latest proposal; done in the next interactive session\n"
            "- labelled `auto-business`: the pass filed `business` itself; `technical`, `bug` "
            "or `hold` with a note undoes it (open 7 days)\n")
    if vault_flagged:
        text += ("- `vault: real|schema|artifact` -- a second line answering the vault's own "
                 "question; the issue stays open until both are answered\n")
    return text + ("\nOne verdict covers the whole city-day.\n" + _PASSES + _GUIDE_LINE)


def _entry_heading(e):
    """How an entry is named in an issue body; ``_late_entries`` looks for it."""
    fields = f" [{', '.join(e['fields'])}]" if e.get("fields") else ""
    return f"**{e['signature']}{fields}**"


def _late_entries(iss, entries):
    """The day's open entries its issue has never shown: recorded after the
    issue was written, when the day was measured again (peel-region 10-24, #52:
    unread from 2026-12-04 to 12-27). The body is the record of what was shown."""
    body = iss.get("body") or ""
    return [e for e in entries if _entry_heading(e) not in body]


def build_body(slug, date, entries, vault_row, ds, brief=None):
    """The issue body. ``brief`` reuses a brief already made (refresh-bodies)
    instead of running brief.py again."""
    vault_only = not entries
    licence_blocked = ds is not None and not ds.publish_reports
    parts = [DAY_MARK.format(slug=slug, date=date), ""]
    if entries:
        for e in entries:
            parts.append(f"{_entry_heading(e)} -- {e['scope']}")
            if e.get("detail"):
                parts.append(f"<sub>{e['detail']}</sub>")
            parts.append("")
        if len(entries) > 1:
            parts.append(f"This day carries {len(entries)} held events; one verdict "
                         "applies to all of them. If some are real and some are noise, see "
                         f"[mixed days]({GUIDE}#mixed-days).")
            parts.append("")
    else:
        parts.append("Flagged by the vault alone: the pull moved, but the site recorded "
                     "no mass event that day. If the site has not imported the day yet "
                     "(a pull its guards refused, say), the import can still record events; "
                     "this issue stays open until it has, and then covers them too.")
        parts.append("")
    if licence_blocked:
        parts.append("**Licence-blocked city:** it publishes no report pages, so a verdict "
                     "here releases nothing to the site. It still settles the record.")
        parts.append("")
    links = []
    if ds is not None and ds.publish_reports:
        links.append(f"[day page]({SITE}/{slug}/report-{date}.html)")
    links.append(f"[dataset config](https://github.com/{REPO}/blob/main/datasets/{slug}.toml)")
    if ds is not None:
        links.append(f"[source layer]({ds.data_url})")
    links.append(f"[this city's flags](https://github.com/{REPO}/issues?q=label%3Acity%3A{slug})")
    if entries:
        sig = entries[0]["signature"]
        links.append(f"[same signature](https://github.com/{REPO}/issues?q=label%3Asig%3A{sig})")
    parts.append("Links: " + " · ".join(links))
    parts.append("")
    parts.append(_vault_section(vault_row))
    # Ask for a vault line only while the vault's question is still open.
    parts.append(_how_to_answer(bool(vault_row) and not vault_row.get("verdict"), vault_only))
    if entries:
        parts.append("<details><summary>Review brief (rows, transitions, this city's "
                     "past flags)</summary>\n\n```\n"
                     + (brief if brief is not None else _brief_text(slug, date))
                     + "\n```\n</details>")
    return "\n".join(parts)


def title_for(slug, date, entries, vault_row):
    if entries:
        e = entries[0]
        fields = f": {', '.join(e['fields'])}" if e.get("fields") else ""
        more = f" (+{len(entries) - 1} more)" if len(entries) > 1 else ""
        return f"{slug} {date} — {e['signature']}{fields}{more}"
    return f"{slug} {date} — vault: {vault_row.get('test') or 'large change'}"


# ---- commands ----

def _dataset(slug):
    try:
        return registry.load(slug)
    except Exception:  # noqa: BLE001  (a vault slug with no dataset here)
        return None


def cmd_open(args):
    ledger_days = open_ledger_days()
    vault = vault_changes()
    vault_ok = vault is not None
    if not vault_ok:
        print("open: vault unreachable; opening ledger days without their vault section")
        vault = {}
    vault_open = {k: v for k, v in vault.items() if v.get("verdict") is None}
    wanted = dict(ledger_days)
    for k in vault_open:
        wanted.setdefault(k, [])
    ensure_labels({f"city:{s}" for s, _ in wanted} | {f"sig:{e['signature']}"
                                                       for es in wanted.values() for e in es})
    issues = {(i["slug"], i["date"]): i for i in list_issues()}
    created = reopened = converted = late = 0
    for (slug, date), entries in wanted.items():
        ds = _dataset(slug)
        vrow = vault.get((slug, date))
        if (slug, date) in issues:
            iss = issues[(slug, date)]
            if entries and "vault-only" in iss["labels"]:
                # One issue per day: the site has since recorded events for a
                # day opened as vault-only, so this issue now covers them.
                if not vault_ok:
                    print(f"  #{iss['number']} {slug} {date}: site events to add; "
                          "vault unreachable, next pass")
                elif _convert_vault_only(iss, slug, date, entries, vrow, ds):
                    converted += 1
                continue
            if _late_entries(iss, entries):
                if not vault_ok:
                    print(f"  #{iss['number']} {slug} {date}: late entries to add; "
                          "vault unreachable, next pass")
                elif _add_late_entries(iss, slug, date, entries, vrow, ds):
                    late += 1
                continue
            if iss["state"].upper() == "CLOSED" and not pending_operator_comment(comments(iss["number"])):
                gh("issue", "reopen", str(iss["number"]), "--repo", REPO, write=True)
                comment(iss["number"], "Reopened: this day is still open in the ledger. "
                        "An issue closes when a verdict is filed, not when it is closed here; "
                        "answer with a verdict comment (or `hold` with a note).")
                reopened += 1
            continue
        labels = _issue_labels(slug, entries, vrow, ds)
        body = build_body(slug, date, entries, vrow, ds)
        url = gh("issue", "create", "--repo", REPO, "--title", title_for(slug, date, entries, vrow),
                 "--body-file", "-", *sum((["--label", l] for l in labels), []), input=body,
                 write=True).strip()
        print(f"  opened {url}  {slug} {date}")
        created += 1
    print(f"open: {created} created, {reopened} reopened, {converted} widened to site events, "
          f"{late} given late entries, "
          f"{len(wanted)} day(s) open in all")


def _issue_labels(slug, entries, vrow, ds):
    labels = ["flag", "needs-triage", f"city:{slug}"]
    labels += [f"sig:{e['signature']}" for e in {e["signature"]: e for e in entries}.values()]
    if not entries:
        labels.append("vault-only")
    elif vrow:
        labels.append("vault")
    if ds is not None and not ds.publish_reports:
        labels.append("licence-blocked")
    return labels


def _convert_vault_only(iss, slug, date, entries, vrow, ds):
    """A day opened as vault-only on which the site has since recorded held
    events (#18: the import that followed a schema fix). Rewrite the issue to
    cover them -- body, title, labels -- reopen it if it was closed, and say
    why. The vault's answer, if filed, stands; the site events need their own.
    Waits while the owner has an unfiled answer on it, so this comment does
    not bury that answer as "before the bot last spoke"."""
    n = iss["number"]
    if pending_operator_comment(comments(n)):
        print(f"  #{n} {slug} {date}: site events to add; owner's answer pending, next pass")
        return False
    gh("issue", "edit", str(n), "--repo", REPO, "--title", title_for(slug, date, entries, vrow),
       "--body-file", "-", input=build_body(slug, date, entries, vrow, ds), write=True)
    # It was vault-flagged even when the vault cannot find the row today.
    add = [l for l in _issue_labels(slug, entries, vrow, ds) + ["vault"]
           if l not in iss["labels"]]
    add = list(dict.fromkeys(add))
    relabel(n, add=add, remove=["vault-only"])
    was_closed = iss["state"].upper() == "CLOSED"
    if was_closed:
        gh("issue", "reopen", str(n), "--repo", REPO, write=True)
    events = "; ".join(f"{e['signature']} ({e['scope']})" for e in entries[:6])
    more = f"; +{len(entries) - 6} more" if len(entries) > 6 else ""
    comment(n, (("Reopened. " if was_closed else "")
                + f"The site has since recorded {len(entries)} held "
                f"event{'' if len(entries) == 1 else 's'} for this day, so this issue now "
                f"covers them too: {events}{more}.\n\n"
                "Nothing published for them yet. Any vault answer already filed here stands; "
                "the site events need their own verdict (`business`, `technical`, `bug` or "
                "`hold`, see How to answer above), and the issue closes once both are filed."))
    print(f"  widened #{n} {slug} {date} to {len(entries)} site event(s)"
          + (" and reopened" if was_closed else ""))
    return True


def _add_late_entries(iss, slug, date, entries, vrow, ds):
    """Put a day's late entries in front of someone: rewrite the issue to what
    is open now (title, body, labels), queue it for a reading, reopen it if it
    was closed, and name the new entries. Verdicts already filed stand:
    ``flags.review`` only touches open entries. Silent; the reading that follows
    mentions the owner if it needs them. Waits while the owner has a verdict or
    a question unanswered here, so this comment does not bury it."""
    n = iss["number"]
    cmts = comments(n)
    if pending_operator_comment(cmts) or unread_operator_comment(cmts):
        print(f"  #{n} {slug} {date}: late entries to add; owner's comment pending, next pass")
        return False
    new = _late_entries(iss, entries)
    # A verdict label says the day is answered; standing and publish read it.
    stale = [l for l in sorted(iss["labels"])
             if l.startswith("verdict:") or l in ("needs-operator", "auto-business")]
    add = [l for l in _issue_labels(slug, entries, vrow, ds) if l not in iss["labels"]]
    # The body goes last: it is what marks these entries as shown, so a pass
    # that dies half way tries again.
    relabel(n, add=add, remove=stale)
    was_closed = iss["state"].upper() == "CLOSED"
    if was_closed:
        gh("issue", "reopen", str(n), "--repo", REPO, write=True)
    listed = "\n".join(f"- {_entry_heading(e)} -- {e['scope']}" for e in new[:6])
    if len(new) > 6:
        listed += f"\n- and {len(new) - 6} more, listed above"
    one = len(new) == 1
    said = (("Reopened: this" if was_closed else "This") + " day was measured again and has "
            + ("a new entry" if one else f"{len(new)} new entries") + ":\n\n" + listed
            + f"\n\n{'It is' if one else 'They are'} held off the site until answered. Verdicts "
            "already filed here stand; the title and text above now show what is open. "
            "The next triage posts a reading.")
    if "auto-business" in iss["labels"]:
        said += (" The automatic `business` filed here stands too, but a reply can no longer "
                 "undo it on its own: say so in your answer if you want it reversed.")
    comment(n, said)
    gh("issue", "edit", str(n), "--repo", REPO, "--title", title_for(slug, date, entries, vrow),
       "--body-file", "-", input=build_body(slug, date, entries, vrow, ds), write=True)
    print(f"  added {len(new)} late entr{'y' if one else 'ies'} to #{n} {slug} {date}"
          + (" and reopened it" if was_closed else ""))
    return True


def _inbox(limit=0, go=True):
    """Everything waiting on someone: operator verdicts to file, days to triage,
    and the owner's ``go`` answers (kind ``go``, for ``apply`` to label and
    acknowledge). ``go=False`` leaves those out -- before the limit, so they
    never take a headless slot: a ``go`` is interactive work."""
    ledger_days = open_ledger_days()
    items = []
    for iss in list_issues(state="open"):
        key = (iss["slug"], iss["date"])
        # The label can be stale: the site may have flagged the day since.
        vault_only = "vault-only" in iss["labels"] and key not in ledger_days
        item = {"number": iss["number"], "url": iss["url"], "slug": iss["slug"], "date": iss["date"],
                "vault_only": vault_only, "vault_flagged": vault_only or "vault" in iss["labels"],
                "ledger_open": key in ledger_days,
                # A widened vault-only issue (#18) has its vault answer already.
                "vault_answered": any(l.startswith("vault:") for l in iss["labels"]),
                # Filed business by the auto pass: a technical/bug here reverses
                # that filing (``file`` uses flags.override for it).
                "override": "auto-business" in iss["labels"]}
        cmts = comments(iss["number"])
        c, g = pending_commands(cmts)
        if g:
            gv = parse_go(g["body"])
            go_item = {**item, "kind": "go", "comment_id": g["id"], "comment_url": g.get("url"),
                       "note": gv["note"],
                       "proposal": proposal_to_approve(cmts, before=g["createdAt"])}
        if c:
            v = parse_verdict(c["body"], vault_only=vault_only)
            if (item["override"] and v and not v.get("error") and v.get("bare")
                    and v.get("verdict") == "business"):
                # A bare `business` on an automatic filing just confirms it.
                v = {**v, "bare": False, "note": "Owner confirmed the automatic filing."}
            v = adopt_reading(v, cmts, c, labels=iss["labels"])
            item.update(kind="operator", comment_id=c["id"], comment_url=c.get("url"), **v)
            if g and not v.get("error") and v.get("verdict") in ("technical", "bug"):
                # Left for headless Claude, which reads it as pending: a reply
                # to the go now would bury it. Label only; Claude's filing
                # comment answers the thread.
                go_item["quiet"] = True
        elif g:
            item = None  # a go alone; any remark beside it is answered by the go's reply
        elif unread_operator_comment(cmts):
            item["kind"] = "unread"
        elif "needs-triage" in iss["labels"] and "go" not in iss["labels"]:
            item["kind"] = "triage"
        else:
            continue  # proposed, on hold, approved or half-filed: waiting on the operator
        if item:
            items.append(item)
        if g:
            items.append(go_item)
    if not go:
        items = [it for it in items if it["kind"] != "go"]
    # The operator's answers first (content is waiting on them), then the
    # oldest unreviewed days.
    items.sort(key=lambda it: (it["kind"] not in ("operator", "go"), it["date"], it["number"]))
    return items[:limit] if limit else items


def cmd_inbox(args):
    """What the headless pass works: never a ``go`` (that is interactive work;
    ``apply`` labels it and ``approved`` lists it), nor a question (its own
    read-only run answers it: tools/issue_questions.py)."""
    everything = _inbox()
    items = [it for it in everything if it["kind"] not in ("go", "unread")]
    questions = [it for it in everything if it["kind"] == "unread"]
    items = items[:args.limit] if args.limit else items
    gos = [it for it in everything if it["kind"] == "go"]
    if args.json:
        print(json.dumps(items, indent=2))
        return
    if not items:
        print("inbox empty")
    if questions and not args.limit:
        print(f"  ({len(questions)} question(s) from the owner, for the answer step: "
              + ", ".join(f"#{it['number']}" for it in questions) + ")")
    if gos and not args.limit:
        print(f"  ({len(gos)} `go` answer(s) not yet acknowledged; `apply` labels them, "
              "`approved` lists them; not headless work: "
              + ", ".join(f"#{it['number']}" for it in gos) + ")")
    for it in items:
        if it["kind"] == "operator":
            what = it.get("error") or f"{it.get('verdict') or ''} {('vault:' + it['vault']) if it.get('vault') else ''}".strip()
            print(f"  #{it['number']} {it['slug']} {it['date']}  operator says: {what} -- {it.get('note', '')[:80]}")
        else:
            done = "  (vault already answered)" if it.get("vault_answered") else ""
            print(f"  #{it['number']} {it['slug']} {it['date']}  needs triage{done}")


def _file(number, slug, date, verdict, vault, note, rule, vault_note, from_comment, actor,
          standing_rulings=None, override=False):
    """File what can be filed, post what was done, relabel. Returns the list of
    things filed (for the comment) and whether the issue is now fully answered.
    ``standing_rulings`` stands in for ``from_comment``: each ruling is re-read
    from standing.toml and traced back to the owner's comment that made it.
    ``override`` reverses an automatic business filing (flags.override) with
    ``technical`` or ``bug``, and only on the owner's comment saying that word.
    The automatic filing itself never comes through here: ``_file_auto``."""
    if override and (verdict not in ("technical", "bug") or standing_rulings):
        raise PermissionError("an automatic filing is reversed only with technical or bug, "
                              "from the owner's comment")
    if override and not from_comment:
        raise PermissionError("an automatic business filing is reversed only on the owner's "
                              "comment (pass --from-comment)")
    if standing_rulings:
        _verify_standing(slug, verdict, vault, standing_rulings)
    elif not from_comment:
        bad = {verdict, vault} & OWNER_ONLY
        if bad:
            raise PermissionError(f"{'/'.join(sorted(bad))} may only be filed from the owner's "
                                  f"comment (pass --from-comment)")
    else:
        cmts = comments(number)
        src = next((c for c in cmts if c["id"] == from_comment), None)
        if src is None or not is_owner(src):
            raise PermissionError("--from-comment must be a comment by the repository owner on this issue")
        said = parse_verdict(src["body"]) or {}
        for want, key in ((verdict, "verdict"), (vault, "vault")):
            if want in OWNER_ONLY and said.get(key) != want:
                raise PermissionError(f"the owner's comment does not say {want!r}")
        if override and said.get("verdict") != verdict:
            raise PermissionError(f"the owner's comment does not say {verdict!r}, so it does not "
                                  "reverse the automatic filing")
    done, problems = [], []
    if verdict and verdict != "hold":
        try:
            if override:
                keys = flags.override(slug, date, verdict, note, rule=rule)
            else:
                keys = flags.review(slug, date, verdict, note, rule=rule)
            done.append(f"ledger: `{verdict}` on {len(keys)} entr{'y' if len(keys) == 1 else 'ies'}"
                        + (", reversing the automatic `business`" if override else "")
                        + (f"; rule: {rule}" if rule else ""))
        except (LookupError, ValueError) as e:
            problems.append(f"ledger: {e}")
    if vault:
        try:
            vault_review(slug, date, vault, vault_note or note)
            done.append(f"vault: `{vault}`")
        except Exception as e:  # noqa: BLE001
            problems.append(f"vault: {str(e).splitlines()[-1] if str(e) else e}")
    return done, problems


def _today():
    return date_t.today()


def _verify_standing(slug, verdict, vault, rulings):
    """A standing ruling authorizes a filing only as what it was: the owner's
    own comment, still in force. Re-read each ruling from standing.toml (so a
    caller cannot hand in a made-up one), check it is active and says this
    verdict for this city, and check its comment is still the owner's
    ``standing`` comment saying so. Raises PermissionError otherwise."""
    if vault:
        raise PermissionError("a standing ruling files no vault answer")
    on_disk = {int(r["id"]): r for r in standing.load()}
    seen = {}
    for given in rulings:
        r = on_disk.get(int(given["id"]))
        if r is None or r.get("from_comment_id") != given.get("from_comment_id"):
            raise PermissionError(f"standing ruling S-{given['id']} is not in standing.toml")
        if not standing.is_active(r, _today()):
            raise PermissionError(f"standing ruling S-{r['id']} is revoked or expired")
        if r["slug"] != slug or r["verdict"] != verdict:
            raise PermissionError(f"standing ruling S-{r['id']} says {r['verdict']!r} for "
                                  f"{r['slug']}, not {verdict!r} for {slug}")
        n = int(r["from_issue"])
        if n not in seen:
            seen[n] = comments(n)
        src = next((c for c in seen[n] if c["id"] == r["from_comment_id"]), None)
        said = standing.parse(src["body"]) if src is not None else None
        if src is None or not is_owner(src) or not said or said.get("verdict") != verdict:
            raise PermissionError(f"standing ruling S-{r['id']} does not trace back to the "
                                  f"owner's `standing {verdict}` comment on #{n}")


def _record_standing(it):
    """Record the ruling an owner's ``standing`` comment makes, scoped to the
    day it was posted on. Returns the lines to add to the filing reply, or
    None after replying with why it was refused (nothing recorded or filed)."""
    n = it["number"]
    until, err = standing.terms(it["standing"], _today())
    if not err and not it.get("note"):
        err = ("A standing ruling needs a note: it is restated on every day it files, so say "
               "what the campaign is. Nothing was filed or recorded. " + standing.USAGE)
    key = (it["slug"], it["date"])
    entries = open_ledger_days().get(key) or [
        f for f in flags.load_ledger() if (f.get("slug"), f.get("date")) == key]
    if not err and not entries:
        err = ("This day has no site event in the flag ledger, so there is nothing for a "
               "standing ruling to cover. Nothing was filed or recorded.")
    if err:
        comment(n, err, mention=True)
        return None
    rulings = standing.record(it["slug"], it["date"], entries, it["verdict"],
                              it["standing"]["where"], until, it["note"], n, it["comment_id"],
                              it.get("comment_url") or "", _today().isoformat())
    for r in rulings:
        print(f"  standing #{n}: S-{r['id']} {r['verdict']} {r['slug']} {r['signature']} "
              f"{r['fields']} until {r['until']}")
    return [standing.describe(r) for r in rulings]


def _post_filed(number, actor, done, problems, note, hold=False, slug=None, date=None,
                vault_answered=False):
    lines = []
    mention = bool(problems)  # a refusal answers the owner's comment
    if hold:
        lines.append(f"Held open at the operator's request. Note: {note}")
    if done:
        lines.append(f"Filed by {actor}:")
        lines += [f"- {d}" for d in done]
        lines.append(f"\nNote: {note}")
    if problems:
        lines.append("Could not file:")
        lines += [f"- {p}" for p in problems]
    if done and not hold:
        if slug and not vault_answered and _vault_question_open(slug, date):
            mention = True  # a decision still waiting on the owner
            lines.append("\nThe vault's question about this day is still open: answer it with "
                         "a comment whose first line starts with `real`, `schema` or "
                         "`artifact`, then your note. The issue stays open until then.")
        lines.append("\nThe city re-renders and pushes on the next pass (07:00 or 17:00); this issue "
                     "closes with the commit once every question on it is answered.")
    comment(number, "\n".join(lines), mention=mention)


def _vault_question_open(slug, date):
    rows = vault_changes()
    if rows is None:
        return True  # cannot tell; say it is open rather than quietly not
    row = rows.get((slug, date))
    return row is not None and row.get("verdict") is None


def _labels_after(number, verdict, vault, hold, override=False):
    add, remove = [], ["needs-triage", "needs-operator", "on-hold"]
    if override:  # the automatic business filing is gone; standing and the inbox read verdict:*
        remove += ["auto-business", "verdict:business"]
    if hold:
        add.append("on-hold")
    if verdict and verdict != "hold":
        add.append(f"verdict:{verdict}")
    if vault:
        add.append(f"vault:{vault}")
    relabel(number, add=add, remove=[l for l in remove if l not in add])


def cmd_file(args):
    iss = next((i for i in list_issues() if i["number"] == args.number), None)
    if iss is None:
        sys.exit(f"#{args.number} is not a flag issue")
    vault_only = ("vault-only" in iss["labels"]
                  and (iss["slug"], iss["date"]) not in open_ledger_days())
    if vault_only and args.verdict:
        sys.exit("a vault-only day takes --vault real|schema|artifact, not --verdict")
    if not (args.verdict or args.vault):
        sys.exit("nothing to file: give --verdict and/or --vault")
    actor = "Claude, on the operator's verdict" if args.from_comment else "Claude (headless triage)"
    # An automatic business filing (label from GitHub, not from the caller):
    # a technical/bug verdict here reverses it, and only from the owner's comment.
    override = "auto-business" in iss["labels"] and args.verdict in ("technical", "bug")
    if override and not args.from_comment:
        sys.exit(f"#{args.number} was filed business automatically; only the owner's "
                 "technical/bug comment reverses it (pass --from-comment)")
    ensure_labels()
    done, problems = _file(args.number, iss["slug"], iss["date"], args.verdict, args.vault,
                           args.note, args.rule or "", args.vault_note, args.from_comment,
                           actor, override=override)
    if args.from_comment:  # a `standing technical` apply recorded, now filed by Claude
        done += [standing.describe(r) for r in standing.load()
                 if r.get("from_comment_id") == args.from_comment]
    _post_filed(args.number, actor, done, problems, args.note, slug=iss["slug"], date=iss["date"],
                vault_answered=bool(args.vault))
    reversed_ = override and any(d.startswith("ledger:") for d in done)
    _labels_after(args.number, args.verdict, args.vault, hold=False, override=reversed_)
    for d in done:
        print(f"  filed #{args.number}: {d}")
    for p in problems:
        print(f"  PROBLEM #{args.number}: {p}")
    if problems and not done:
        sys.exit(1)


def cmd_propose(args):
    ensure_labels()
    body = (f"Claude's reading: **{args.verdict}**, but this verdict is yours to give.\n\n"
            f"{args.note}\n\n"
            f"Reply `{args.verdict}` alone to agree (the reasoning above becomes the note), "
            "another verdict word with your note, or `hold` with what is missing.")
    comment(args.number, body, mention=True)
    relabel(args.number, add=["needs-operator"], remove=["needs-triage"])
    print(f"  proposed {args.verdict} on #{args.number}")


def cmd_apply(args):
    """The operator's answers that need no model: business, vault real/schema/
    artifact, hold, and ``go`` (labelled and acknowledged, never filed).
    technical/bug need a rule made real, so they are left for Claude and listed."""
    ensure_labels()
    left = []
    for it in _inbox():
        n = it["number"]
        if it["kind"] == "unread":
            # tools/issue_questions.py queued it before this ran and answers it after
            # publish. No reply here: it would make the question look answered.
            print(f"  question #{n}: owner comment is not a verdict; left for the answer step")
            continue
        if it["kind"] == "go":
            relabel(n, add=["go"], remove=["needs-triage", "needs-operator"])
            if it.get("quiet"):
                print(f"  go #{n}: approved and labelled; no reply, a verdict beside it "
                      "is left for Claude")
            else:
                comment(n, go_reply(it.get("proposal"), it.get("note")))
                print(f"  go #{n}: approved, queued for the next interactive session")
            continue
        if it["kind"] != "operator":
            continue
        if it.get("error"):
            comment(n, it["error"], mention=True)
            continue
        made = []
        if it.get("standing"):
            made = _record_standing(it)
            if made is None:
                continue  # refused, and replied why
        verdict, vault = it.get("verdict"), it.get("vault")
        if verdict in ("technical", "bug"):
            left.append(it)  # a rule has to be made real, not just written down
            continue           # (on an auto-business day it carries override: true)
        if verdict == "hold" and it.get("override"):
            _undo_auto_hold(it)
            continue
        if verdict == "hold":
            _post_filed(n, "the operator", [], [], it.get("note") or "(no note)", hold=True)
            _labels_after(n, None, None, hold=True)
            print(f"  held #{n}")
            continue
        if not it.get("note"):
            comment(n, mention=True, body="A verdict needs a note: one line saying what this was. Comment again "
                       "with the verdict word and the reasoning (the word alone is enough "
                       "only to agree with Claude's reading on the issue).")
            continue
        if verdict == "business" and it.get("override"):
            _confirm_auto(it, made)
            continue
        if made and (it["slug"], it["date"]) not in open_ledger_days():
            # A ruling posted on a day already filed: record it, file nothing more.
            comment(n, "Standing ruling recorded (this day itself was already filed):\n"
                       + "\n".join(f"- {d}" for d in made) + f"\n\nNote: {it['note']}")
            print(f"  standing #{n}: recorded on an already-filed day")
            continue
        done, problems = _file(n, it["slug"], it["date"], verdict, vault, it["note"],
                               it.get("rule", ""), it.get("vault_note"), it["comment_id"], "the operator")
        done += made
        _post_filed(n, "the operator", done, problems, it["note"], slug=it["slug"], date=it["date"],
                    vault_answered=bool(vault))
        _labels_after(n, verdict if done else None, vault if done else None, hold=False)
        for d in done:
            print(f"  filed #{n}: {d}")
        for p in problems:
            print(f"  PROBLEM #{n}: {p}")
    if args.json:
        print(json.dumps(left, indent=2))
    else:
        for it in left:
            print(f"  for Claude: #{it['number']} {it['slug']} {it['date']} operator says "
                  f"{it['verdict']} -- {it.get('note', '')[:80]}")
    print(f"apply: {len(left)} operator verdict(s) need a rule made real")


STANDING_SKIP_LABELS = {"on-hold", "go", "vault-only"}


def cmd_standing(args):
    """File the open flag-days a standing ruling covers, when every safety
    check passes (tools/standing.py). Runs after ``apply``, before headless
    Claude, so Claude does not triage what a ruling files. A day that fails a
    check gets one reply naming it and stays with a human; a day that cannot be
    measured now (vault down, no store) is skipped quietly for the next pass."""
    rulings = standing.active(standing.load(), _today())
    if not rulings:
        print("standing: no ruling in force")
        return
    ensure_labels()
    ledger_days = open_ledger_days()
    ledger = flags.load_ledger()
    vault, filed, failed = None, 0, 0
    for iss in list_issues(state="open"):
        n, key = iss["number"], (iss["slug"], iss["date"])
        if key not in ledger_days or iss["labels"] & STANDING_SKIP_LABELS:
            continue
        if any(l.startswith("verdict:") for l in iss["labels"]):
            continue  # filed already, waiting for publish
        cands = standing.cover(ledger_days[key], rulings, *key)
        if not cands:
            continue
        if any(int(r["from_issue"]) == n for _, rs in cands for r in rs):
            continue  # the ruling's own day, filed from the comment itself
        cmts = comments(n)
        if pending_operator_comment(cmts) or unread_operator_comment(cmts):
            continue  # the owner has spoken on this one; apply or Claude has it
        if any(standing.CHECK_MARK in (c.get("body") or "") for c in cmts):
            continue  # failed a check once; it is a human's now
        if vault is None:
            vault = vault_changes()
            if vault is None:
                print("standing: vault unreachable; filing nothing this pass")
                return
        ds = _dataset(key[0])
        try:
            if ds is None:
                raise standing.Unmeasurable(f"no dataset {key[0]}")
            pairs, checks, ok = standing.choose(ds, key[0], key[1], cands, ledger,
                                                vault.get(key))
        except standing.Unmeasurable as e:
            print(f"  #{n} {key[0]} {key[1]}: cannot measure now ({e}); next pass")
            continue
        if not ok:
            comment(n, standing.failure_reply(cands, checks))
            failed += 1
            print(f"  #{n} {key[0]} {key[1]}: failed "
                  + ", ".join(c["check"] for c in checks if not c["ok"]) + "; replied")
            continue
        if len({r["verdict"] for _, r in pairs}) > 1:
            print(f"  #{n} {key[0]} {key[1]}: rulings disagree on the verdict; left for triage")
            continue
        verdict = pairs[0][1]["verdict"]
        rule = ""
        if verdict == "technical":
            rules = {standing.origin_rule(r, ledger) for _, r in pairs}
            if "" in rules:
                print(f"  #{n} {key[0]} {key[1]}: the ruling's own day has no rule filed "
                      "yet; next pass")
                continue
            rule = "; ".join(sorted(rules))
        note = standing.filing_note(pairs, checks)
        rs = list({r["id"]: r for _, r in pairs}.values())
        actor = "the operator's standing ruling " + ", ".join(
            f"S-{r['id']} ({r['comment_url']})" for r in rs)
        try:
            done, problems = _file(n, key[0], key[1], verdict, None, note, rule, "", "", actor,
                                   standing_rulings=rs)
        except PermissionError as e:
            print(f"  #{n} {key[0]} {key[1]}: REFUSED {e}")
            continue
        _post_filed(n, actor, done, problems, note, slug=key[0], date=key[1],
                    vault_answered=True)  # check (a): the vault has nothing open here
        _labels_after(n, verdict if done else None, None, hold=False)
        filed += bool(done)
        for d in done:
            print(f"  filed #{n}: {d} (standing)")
        for p in problems:
            print(f"  PROBLEM #{n}: {p}")
    print(f"standing: {filed} filed, {failed} left for triage on a failed check")


# ---- auto: the tool files business on three classes (tools/auto_business.py) ----

AUTO_SKIP_LABELS = {"on-hold", "go", "vault-only"}
AUTO_PUBLISHED_MARK = "<!-- auto-published -->"  # publish said so; the 7-day wait runs
AUTO_CONFIRMED_MARK = "<!-- auto-confirmed -->"  # the owner's `business`: close at publish
AUTO_UNDONE_MARK = "<!-- auto-undone -->"


def _file_auto(number, slug, date, ds, vault_rows):
    """The one path that files ``business`` with no comment behind it. It
    takes no verdict and no result from its caller: it reads the day's open
    entries from the ledger and measures the day itself (auto_business.
    evaluate_day), and files only when every entry is covered by one class
    whose checks all pass. The vault's ``real`` goes the same way, only in
    the growth case. Returns (result, done, problems); nothing is filed when
    result["ok"] is false. Raises auto_business.Unmeasurable."""
    entries = open_ledger_days().get((slug, date)) or []
    if not entries:
        raise auto_business.Unmeasurable(f"no open ledger entry for {slug} {date}")
    res = auto_business.evaluate_day(ds, slug, date, entries, flags.load_ledger(),
                                     (vault_rows or {}).get((slug, date)))
    if not res["ok"]:
        return res, [], []
    done, problems = [], []
    try:
        keys = flags.review(slug, date, "business", res["note"])
        done.append(f"ledger: `business` on {len(keys)} entr{'y' if len(keys) == 1 else 'ies'}")
    except (LookupError, ValueError) as e:
        problems.append(f"ledger: {e}")
        return res, done, problems
    if res["vault_real"]:
        vnote = (f"{auto_business.NOTE_PREFIX}{res['cls']}] pure growth: "
                 + next(c["text"] for c in res["day_checks"] if c["check"] == "vault"))
        try:
            vault_review(slug, date, "real", vnote)
            done.append("vault: `real` (pure growth)")
        except Exception as e:  # noqa: BLE001
            problems.append(f"vault: {str(e).splitlines()[-1] if str(e) else e}")
    return res, done, problems


def _auto_reply(res, done, problems):
    cls = auto_business.NAMES[res["cls"]]
    lines = [f"Filed `business` automatically (class {cls}): {auto_business.reading(res)} "
             "Publishes at the next render. To reverse, reply `technical`, `bug` or `hold` "
             f"with a note; this issue stays open {auto_business.HOLD_DAYS} days for that."]
    if any(d.startswith("vault:") for d in done):
        lines.append("\nThe vault's question was answered `real` with it: the vault saw the "
                     "same growth, with almost nothing rewritten.")
    if problems:
        lines.append("\nCould not file:")
        lines += [f"- {p}" for p in problems]
    lines.append(f"\nThe words: [FLAGS-GUIDE.md]({GUIDE}#claude-files-some-business-days-itself)")
    return "\n".join(lines)


def cmd_auto(args):
    """File ``business`` on the open flag-days of the three auto classes when
    every check passes (tools/auto_business.py). Runs after ``apply`` and
    ``standing``, before headless Claude. Only days whose every entry has a
    class's shape are measured; any other day is left to triage without a
    word. A near miss -- the shape fits, a check fails -- gets one reply naming
    the checks (marked, never repeated) and goes on to normal triage; a day it
    cannot measure now is skipped quietly.
    ``--dry-run`` measures and prints, and writes nothing anywhere."""
    dry = bool(getattr(args, "dry_run", False))
    ledger_days = open_ledger_days()
    rulings = standing.active(standing.load(), _today())
    vault, filed, failed = None, 0, 0
    labelled = dry
    for iss in list_issues(state="open"):
        n, key = iss["number"], (iss["slug"], iss["date"])
        if key not in ledger_days or iss["labels"] & AUTO_SKIP_LABELS:
            continue
        if any(l.startswith("verdict:") for l in iss["labels"]):
            continue  # filed already, waiting for publish
        entries = ledger_days[key]
        if not auto_business.has_shape(entries):
            continue  # an entry no class fits: straight to triage, no comment
        if any(e.get("overrode") for e in entries):
            continue  # the owner reversed an automatic filing here; theirs now
        if rulings and standing.cover(entries, rulings, *key):
            continue  # a standing ruling governs this day, filed or failed
        cmts = comments(n)
        if pending_operator_comment(cmts) or unread_operator_comment(cmts):
            continue  # the owner has spoken on this one; apply or Claude has it
        if any(auto_business.CHECK_MARK in (c.get("body") or "")
               or standing.CHECK_MARK in (c.get("body") or "") for c in cmts):
            continue  # not filed once (or a ruling's check failed): a human's now
        if vault is None:
            vault = vault_changes()
            if vault is None:
                print("auto: vault unreachable; filing nothing this pass")
                return
        ds = _dataset(key[0])
        if ds is None:
            print(f"  #{n} {key[0]} {key[1]}: no dataset; skipped")
            continue
        try:
            if dry:
                res = auto_business.evaluate_day(ds, key[0], key[1], entries,
                                                 flags.load_ledger(), vault.get(key))
                done, problems = [], []
            else:
                res, done, problems = _file_auto(n, key[0], key[1], ds, vault)
        except auto_business.Unmeasurable as e:
            print(f"  #{n} {key[0]} {key[1]}: cannot measure now ({e}); next pass")
            continue
        if not res["ok"]:
            failed += 1
            print(f"  #{n} {key[0]} {key[1]}: {'would not file' if dry else 'not filed'}: "
                  + " | ".join(res["failed"]))
            if not dry and res.get("near_miss"):
                comment(n, auto_business.not_filed_reply(res))
            continue
        if dry:
            filed += 1
            print(f"  #{n} {key[0]} {key[1]}: would file business ({res['cls']}"
                  + (", and vault real" if res["vault_real"] else "") + f"): {res['note']}")
            continue
        if not labelled:
            ensure_labels()
            labelled = True
        comment(n, _auto_reply(res, done, problems))
        if any(d.startswith("ledger:") for d in done):
            filed += 1
            add = ["auto-business", "verdict:business"]
            if any(d.startswith("vault:") for d in done):
                add.append("vault:real")
            relabel(n, add=add, remove=["needs-triage", "needs-operator"])
        for d in done:
            print(f"  filed #{n}: {d} (auto {res['cls']})")
        for p in problems:
            print(f"  PROBLEM #{n}: {p}")
    if dry:
        print(f"auto (dry run): {filed} would be filed, {failed} would be left for triage")
    else:
        print(f"auto: {filed} filed, {failed} left for triage on a failed check")


def _undo_auto_hold(it):
    """The owner's ``hold`` on an automatic filing: the day is open again
    (flags.override), held off the site from the next render, labelled
    on-hold. ``publish`` re-renders the city because its ledger changed."""
    n, note = it["number"], it.get("note") or "(no note)"
    try:
        keys = flags.override(it["slug"], it["date"], "open")
    except (LookupError, ValueError) as e:
        comment(n, f"Could not reverse the automatic filing: {e}", mention=True)
        print(f"  PROBLEM #{n}: {e}")
        return
    comment(n, AUTO_UNDONE_MARK + "\nAutomatic `business` reversed at the owner's `hold`: "
               f"{len(keys)} entr{'y is' if len(keys) == 1 else 'ies are'} open again, and the "
               "day leaves the site at the next render (this pass). The issue stays open, "
               f"on hold, for a verdict.\n\nNote: {note}")
    relabel(n, add=["on-hold"], remove=["auto-business", "verdict:business", "needs-triage",
                                        "needs-operator"])
    print(f"  held #{n}: automatic business reversed, day open again")


def _confirm_auto(it, made=()):
    """The owner's ``business`` on an automatic filing: nothing to file (it is
    filed), just confirmed, so publish closes it without the 7-day wait. A
    ``vault:`` line beside it is filed as usual."""
    n = it["number"]
    done, problems = [], []
    if it.get("vault"):
        done, problems = _file(n, it["slug"], it["date"], None, it["vault"], it.get("note", ""),
                               "", it.get("vault_note"), it["comment_id"], "the operator")
        _labels_after(n, None, it["vault"] if done else None, hold=False)
    lines = [AUTO_CONFIRMED_MARK, "Confirmed: the automatic `business` stands. This issue "
             "closes at the next publish."]
    lines += [f"- {d}" for d in list(done) + list(made or [])]
    if problems:
        lines += ["Could not file:"] + [f"- {p}" for p in problems]
    lines.append(f"\nNote: {it.get('note', '')}")
    comment(n, "\n".join(lines))
    print(f"  confirmed #{n}: automatic business")


def _auto_filed_on(ledger, slug, date):
    """The date the auto pass filed this day (the [auto: entries' reviewed
    date), or None."""
    ds = [str(f.get("reviewed")) for f in ledger
          if f.get("slug") == slug and f.get("date") == date and f.get("verdict") == "business"
          and auto_business.is_auto_note(f.get("note")) and f.get("reviewed")]
    return min(ds) if ds else None


def _auto_due(iss, ledger, cmts):
    """Whether an auto-business issue may close: the owner confirmed it, or
    HOLD_DAYS have passed since the filing. A label with no automatic entry
    behind it (edited by hand) closes as any answered issue would."""
    if any(AUTO_CONFIRMED_MARK in (c.get("body") or "") for c in cmts if is_bot(c)):
        return True
    on = _auto_filed_on(ledger, iss["slug"], iss["date"])
    if on is None:
        return True
    return _today() >= date_t.fromisoformat(on) + timedelta(days=auto_business.HOLD_DAYS)


def _uncommitted_ledger_slugs():
    """Cities with an override (an entry carrying ``overrode``) that differs
    from the last commit, i.e. not yet rendered. An owner's ``hold`` on an
    automatic filing re-opens a day, so no issue is "answered" by it, but the
    city must still re-render for its events to leave the site. Nothing else
    counts: a new open flag the daily run left uncommitted is not a reason to
    render, commit and push."""
    try:
        head = tomllib.loads(_git("show", "HEAD:flags.toml")).get("flag", [])
    except Exception:  # noqa: BLE001  (no commit, no file, a test's fake git)
        return set()
    was = {flags.flag_key(f): f for f in head}
    return {f["slug"] for f in flags.load_ledger()
            if "overrode" in f and was.get(flags.flag_key(f)) != f}


def cmd_quiet(args):
    """Re-mute the owner's notification threads on this repo. Commenting on an
    issue re-subscribes you to it, so after the pass has read the owner's
    comments, mute again: later bot chatter (filed, published, closed) stays
    silent, and an @mention still gets through. Runs under gh's own login (the
    owner): it is the owner's subscription, not the bot's."""
    rows = gh_json("api", f"notifications?all=true&per_page=100&since={args.since}",
                   "--paginate") or []
    muted = 0
    for t in rows:
        if (t.get("repository") or {}).get("full_name") != REPO:
            continue
        sub = gh_json("api", f"notifications/threads/{t['id']}/subscription") or {}
        if sub.get("ignored"):
            continue
        if args.dry_run:
            print(f"  would mute {t['subject'].get('title')}")
        else:
            gh("api", "-X", "DELETE", f"notifications/threads/{t['id']}/subscription")
        muted += 1
    print(f"quiet: {muted} thread(s) {'to mute' if args.dry_run else 'muted'}")


def _git(*args):
    proc = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if proc.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout.strip()


def cmd_publish(args):
    """Close what is answered: render each city whose ledger verdicts are all
    filed, commit ledger + config + docs once, push, reply with the commit.

    An issue the auto pass filed (label ``auto-business``) is rendered and
    published the same way, once, but stays open HOLD_DAYS (7) after its
    filing so the owner's undo can still be read there; the first pass after
    that closes it, as does the first pass after the owner confirms it with
    ``business``. A city whose ledger changed with no issue answered (the
    owner's ``hold`` re-opening an automatic filing) is re-rendered too, so
    its events leave the site."""
    ledger_days = open_ledger_days()
    vault = vault_changes()
    if vault is None:
        print("publish: vault unreachable; closing nothing this pass")
        return
    reviewed = _reviewed_days()
    ledger = flags.load_ledger()
    ready, auto_new, auto_close = [], [], []
    for iss in list_issues(state="open"):
        key = (iss["slug"], iss["date"])
        if key in ledger_days:
            continue  # a site event on this day is still unfiled
        vrow = vault.get(key)
        if vrow is not None and vrow.get("verdict") is None:
            continue  # the vault's question is still open
        # A day with ledger entries was measured by the site (they come from its
        # diff). One without -- vault-only -- may not have been: answered on the
        # vault's side, but if the site has not imported the day, the import can
        # still flag it (#18). Not answered yet.
        ds = _dataset(iss["slug"]) if key not in reviewed else None
        if ds is not None and not site_measured(ds, iss["date"]):
            _note_awaiting_site(iss)
            continue
        if "auto-business" in iss["labels"]:
            cmts = comments(iss["number"])
            if not any(AUTO_PUBLISHED_MARK in (c.get("body") or "") for c in cmts if is_bot(c)):
                iss["_due"] = _auto_due(iss, ledger, cmts)
                auto_new.append(iss)  # render and say so; close only when due
            elif _auto_due(iss, ledger, cmts):
                auto_close.append(iss)  # published already; nothing to render
            continue  # else published and inside its undo window: nothing to do
        ready.append(iss)
    rerender = _uncommitted_ledger_slugs()
    if not (ready or auto_new or auto_close or rerender):
        print("publish: nothing answered since last pass")
        return
    reviewed = _reviewed_days()
    slugs = sorted({i["slug"] for i in ready + auto_new if (i["slug"], i["date"]) in reviewed}
                   | rerender)
    failed = set()
    for slug in slugs:
        print(f"  rendering {slug}")
        proc = subprocess.run([sys.executable, "run.py", "report", "--city", slug],
                              capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        if proc.returncode:
            failed.add(slug)
            print(f"  RENDER FAILED {slug}: {(proc.stderr or proc.stdout).strip()[-500:]}")
    # A render re-runs flag detection over the city's whole history and can
    # record new ledger entries; nothing whose day is open now is answered.
    still_open = open_ledger_days()
    for iss in [i for i in ready + auto_new if (i["slug"], i["date"]) in still_open]:
        print(f"  #{iss['number']} {iss['slug']} {iss['date']}: the render recorded new "
              "events for this day; left open")
    ready = [i for i in ready if (i["slug"], i["date"]) not in still_open]
    auto_new = [i for i in auto_new if (i["slug"], i["date"]) not in still_open]
    if failed & rerender:
        # Committing now would bury the override's diff, and nothing would
        # re-render the city: the reversed day would stay on the site.
        print(f"  RENDER FAILED for a reversed day ({', '.join(sorted(failed & rerender))}); "
              "committing nothing, the next pass retries")
        return
    commit_url = None
    try:
        _git("add", "flags.toml", "datasets", "docs",
             *(["standing.toml"] if os.path.exists(standing.LEDGER_PATH) else []))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
            named = [f"{i['slug']} {i['date']}" for i in ready + auto_new
                     if i["slug"] not in failed]
            named += [f"{s} (re-rendered)" for s in sorted(rerender)
                      if s not in failed and not any(x.startswith(s + " ") for x in named)]
            _git("commit", "-m", f"Review flags: {', '.join(named)}")
            sha = _git("rev-parse", "HEAD")
            _git("push")
            commit_url = f"https://github.com/{REPO}/commit/{sha}"
            print(f"  pushed {commit_url}")
    except RuntimeError as e:
        print(f"  GIT FAILED: {e}")
        return  # leave every issue open; the next pass retries
    for iss in ready + auto_new:
        if iss["slug"] in failed:
            comment(iss["number"], "Verdict filed, but re-rendering this city failed; the next "
                                   "pass (07:00 or 17:00) retries. Check logs/flags-review.log "
                                   "on the laptop.")
            continue
        published = (f"Published in {commit_url}." if commit_url
                     else "Nothing on the site changed.")
        if any(i is iss for i in auto_new):
            if not iss.get("_due"):
                on = _auto_filed_on(ledger, iss["slug"], iss["date"])
                until = date_t.fromisoformat(on) + timedelta(days=auto_business.HOLD_DAYS)
                comment(iss["number"], f"{AUTO_PUBLISHED_MARK}\n{published} Filed automatically "
                        f"on {on}; this issue stays open until {until} so it can be reversed: "
                        "reply `technical`, `bug` or `hold` with a note.")
                print(f"  #{iss['number']} {iss['slug']} {iss['date']}: published; open until "
                      f"{until} for an undo")
                continue
            comment(iss["number"], f"{AUTO_PUBLISHED_MARK}\nAnswered. {published}")
        else:
            comment(iss["number"], f"Answered. {published}")
        _close(iss)
    for iss in auto_close:
        comment(iss["number"], "Closed: the automatic `business` stands (confirmed by the owner, "
                               f"or {auto_business.HOLD_DAYS} days passed with no undo).")
        _close(iss)


def _close(iss):
    gh("issue", "close", str(iss["number"]), "--repo", REPO, "--reason", "completed",
       write=True)
    print(f"  closed #{iss['number']} {iss['slug']} {iss['date']}")


AWAITING_SITE = "<!-- awaiting-site -->"


def _note_awaiting_site(iss):
    """Say once, not every pass, why an answered issue is not closing."""
    print(f"  #{iss['number']} {iss['slug']} {iss['date']}: answered, but the site has not "
          "imported this day yet; left open")
    if any(AWAITING_SITE in (c.get("body") or "") for c in comments(iss["number"])):
        return
    comment(iss["number"], AWAITING_SITE + "\nThe vault's question is answered, but the site "
            "has not imported this day yet (its pull was refused or has not run), so it cannot "
            "say whether the day holds events of its own. This issue stays open until it has; "
            "if the import flags the day, the events are added here for a verdict.")


def _reviewed_days():
    return {(f["slug"], f["date"]) for f in flags.load_ledger() if f.get("status") == "reviewed"}


# ---- source-alert footer, approved list, body refresh ----

ALERT_FOOTER_MARK = "<!-- answer-footer -->"


def alert_footer():
    """The footer on source-alert issues (tools/source_alerts.py): its words and
    the guide. Starts with a marker, so refresh-bodies can swap it in place."""
    return "\n".join([
        ALERT_FOOTER_MARK,
        "## How to answer",
        "First line of your comment (only the owner's comments are read). Anything else is a "
        "question: the next pass answers it here.",
        "",
        "- `discover` -- the next pass (07:00 or 17:00) looks for where this source went "
        "and posts what it finds here",
        "- `go` -- approve what the latest proposal here offers (a re-point, say); done in "
        "the next interactive session",
        "- `hold` -- noted; the issue stays open",
        "",
        f"What each word does: [FLAGS-GUIDE.md]({GUIDE})",
    ])


def cmd_approved(args):
    """The open issues the owner answered ``go`` on -- flag and source-alert --
    for the interactive session that does the work."""
    rows = gh_json("issue", "list", "--repo", REPO, "--label", "go", "--state", "open",
                   "--limit", "500", "--json", "number,title,url,labels") or []
    out = []
    for r in sorted(rows, key=lambda r: r["number"]):
        names = {l["name"] for l in r.get("labels", [])}
        kind = ("flag" if "flag" in names else
                "source-alert" if any(n.startswith("source-") for n in names) else "other")
        out.append({"number": r["number"], "title": r["title"], "url": r["url"], "kind": kind})
    if args.json:
        print(json.dumps(out, indent=2))
        return
    if not out:
        print("no approved (`go`) issues open")
        return
    for it in out:
        print(f"  #{it['number']} [{it['kind']}] {it['title']}\n      {it['url']}")
    print(f"approved: {len(out)} issue(s) waiting for an interactive session")


_BRIEF_RE = re.compile(r"<details><summary>Review brief[^<]*</summary>\n\n```\n(.*)\n```\n</details>",
                       re.DOTALL)
_MARKER_RE = re.compile(r"<!--.*?-->")


def _same_text(a, b):
    def norm(t):
        return "\n".join(l.rstrip() for l in (t or "").replace("\r", "").strip().split("\n"))
    return norm(a) == norm(b)


def _keep_markers(old, new):
    """Any marker the old body carried that the new one lacks (another tool's,
    say) is kept, right after the first line."""
    lost = [m for m in _MARKER_RE.findall(old or "") if m not in new]
    if not lost:
        return new
    first, _, rest = new.partition("\n")
    return "\n".join([first, *lost]) + ("\n" + rest if rest else "")


def refreshed_flag_body(iss, ledger, vault):
    """Today's ``build_body`` for an open flag issue, or None to leave it. The
    entries are the day's whole ledger, filed or not (an issue filed but not
    yet published is not vault-only), and the brief is the one already in the
    body, not a fresh brief.py run."""
    slug, date = iss["slug"], iss["date"]
    entries = [f for f in ledger if f["slug"] == slug and f["date"] == date]
    if entries and "vault-only" in iss["labels"]:
        return None  # open widens these, with a comment saying so
    if _late_entries(iss, [e for e in entries if e.get("status", "open") != "reviewed"]):
        return None  # open announces these; showing them here first would hide them
    old = iss.get("body") or ""
    m = _BRIEF_RE.search(old)
    new = build_body(slug, date, entries, vault.get((slug, date)), _dataset(slug),
                     brief=m.group(1) if m else None)
    return _keep_markers(old, new)


def refreshed_alert_body(body):
    """A source-alert body with today's footer: swapped in at its marker, or
    added at the end of one that has none yet."""
    head = (body or "").replace("\r", "").split(ALERT_FOOTER_MARK, 1)[0].rstrip()
    return head + "\n\n" + alert_footer()


def cmd_refresh_bodies(args):
    """Rewrite the open issues' bodies to today's text -- flag issues with
    ``build_body``, source alerts with ``alert_footer`` -- only where the text
    differs. ``--dry-run`` writes nothing."""
    edited = same = 0

    def update(n, old, new, what):
        nonlocal edited, same
        if new is None or _same_text(old, new):
            same += 1
            return
        edited += 1
        print(f"  {'would edit' if args.dry_run else 'edited'} #{n} ({what})")
        if not args.dry_run:
            gh("issue", "edit", str(n), "--repo", REPO, "--body-file", "-", input=new,
               write=True)

    vault = vault_changes()
    if vault is None:
        print("refresh-bodies: vault unreachable; flag issues left as they are")
    else:
        ledger = flags.load_ledger()
        for iss in list_issues(state="open"):
            update(iss["number"], iss.get("body"), refreshed_flag_body(iss, ledger, vault),
                   f"flag {iss['slug']} {iss['date']}")
    for kind in ("down", "stale"):
        rows = gh_json("issue", "list", "--repo", REPO, "--label", f"source-{kind}",
                       "--state", "open", "--limit", "500", "--json", "number,body") or []
        for r in rows:
            update(r["number"], r.get("body"), refreshed_alert_body(r.get("body")),
                   f"source-{kind}")
    print(f"refresh-bodies: {edited} {'to edit' if args.dry_run else 'edited'}, "
          f"{same} already current")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("open").set_defaults(func=cmd_open)
    sp = sub.add_parser("inbox"); sp.add_argument("--json", action="store_true")
    sp.add_argument("--limit", type=int, default=0, help="at most N items (operator answers first)")
    sp.set_defaults(func=cmd_inbox)
    sp = sub.add_parser("apply"); sp.add_argument("--json", action="store_true"); sp.set_defaults(func=cmd_apply)
    sp = sub.add_parser("file")
    sp.add_argument("number", type=int)
    sp.add_argument("--verdict", choices=LEDGER_VERDICTS)
    sp.add_argument("--vault", choices=VAULT_VERDICTS)
    sp.add_argument("--note", required=True)
    sp.add_argument("--rule", default="")
    sp.add_argument("--vault-note", default="")
    sp.add_argument("--from-comment", default="", help="owner's comment id (required for business / real)")
    sp.set_defaults(func=cmd_file)
    sp = sub.add_parser("propose")
    sp.add_argument("number", type=int)
    sp.add_argument("--verdict", required=True, choices=LEDGER_VERDICTS + VAULT_VERDICTS)
    sp.add_argument("--note", required=True)
    sp.set_defaults(func=cmd_propose)
    sub.add_parser("standing").set_defaults(func=cmd_standing)
    sp = sub.add_parser("auto", help="file business on the three auto classes (auto_business.py)")
    sp.add_argument("--dry-run", action="store_true", help="measure and print; write nothing")
    sp.set_defaults(func=cmd_auto)
    sub.add_parser("publish").set_defaults(func=cmd_publish)
    sp = sub.add_parser("quiet", help="re-mute the owner's issue threads (mentions still notify)")
    sp.add_argument("--since", default=(datetime.now() - timedelta(days=3)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"), help="notification threads updated since (ISO, default 3 days)")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(func=cmd_quiet)
    sp = sub.add_parser("approved", help="open issues answered `go`, for the interactive session")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_approved)
    sp = sub.add_parser("refresh-bodies", help="rewrite open issue bodies to today's text")
    sp.add_argument("--dry-run", action="store_true", help="print what would change")
    sp.set_defaults(func=cmd_refresh_bodies)
    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
