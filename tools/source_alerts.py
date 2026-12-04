"""Tell the operator when a source has stopped working, as GitHub issues.

    python tools/source_alerts.py status              # every city on a streak or frozen
    python tools/source_alerts.py down                # one line per known outage (commit message)
    python tools/source_alerts.py sync [--dry-run]    # open / close the alert issues
    python tools/source_alerts.py inbox [--json]      # owner's discover/hold/go not yet answered
    python tools/source_alerts.py ack                 # answer them (labels + one reply each)
    python tools/source_alerts.py discover-queue [--json] [--limit 2]
    python tools/source_alerts.py post-discovery N REPORT.md   # or: N --failed "reason"

Two conditions, each one issue per city, opened once and closed by itself:

* ``source-down`` -- the city's pulls have failed ``run.KNOWN_OUTAGE_DAYS``
  pull days running (the same threshold at which the daily run stops failing
  on it, so the issue is what replaces the red run). Closed, with a comment, on
  the first day a pull succeeds.
* ``source-stale`` -- every pull for ``STALE_DAYS`` has been byte-identical.
  Not an error: the pull works, the publisher just stopped publishing, or the
  layer is a one-off export. That is how elgin's and middlesex's layers turned
  out to be replaced without anyone noticing. Closed when the content moves.

Before this, a source down for three weeks (west-parry-sound, 2026-09-24..
10-15) produced nothing but a red run on a run that was red every day anyway.

Writes go out under the flag bot's token when FLAG_BOT_GH_TOKEN is set, so
GitHub notifies the owner (see tools/flag_issues.py). Nothing is opened or
closed between midnight and 07:00 local, when nothing should ping anybody;
the next pass (07:00 or 17:00) picks it up.
"""

import argparse
import calendar
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import flag_issues as fi  # noqa: E402  (gh plumbing, REPO, BOT_MARK)
import run  # noqa: E402  (KNOWN_OUTAGE_DAYS)
from src import registry  # noqa: E402

STALE_DAYS = 90
QUIET_HOURS = range(0, 7)

LABELS = {
    "source-down": ("d73a4a", "A source has failed every pull for days"),
    "source-stale": ("fbca04", "A source has served identical data for months"),
    # The owner's answers on an alert issue (see "the owner's answers" below).
    "on-hold": ("c5def5", "operator asked to keep it open"),
    "go": ("0e8a16", "owner approved the proposal; next interactive session"),
    "discovering": ("1d76db", "headless source discovery queued"),
    "discovered": ("5319e7", "source discovery report posted"),
}
MARK = "<!-- source-alert: {kind} {slug} -->"


def _vault_cat():
    from addressvault import Vault
    return Vault(link_wait=False).cat


def collect(today=None):
    """``(down, stale)`` -- ``slug -> info`` for every enabled dataset that
    meets each condition."""
    today = today or date.today()
    cat = _vault_cat()
    streaks = cat.failure_streaks()
    down, stale = {}, {}
    for ds in registry.load_all():
        st = streaks.get(ds.slug)
        if st and st["days"] >= run.KNOWN_OUTAGE_DAYS:
            down[ds.slug] = st
        snap = cat.latest_snapshot(ds.slug)
        if not snap:
            continue
        since = snap["unchanged_since"] or snap["date"]
        age = (today - date.fromisoformat(since)).days
        if age >= STALE_DAYS:
            stale[ds.slug] = {"since": since, "days": age, "pulls": _pulls_since(cat, ds.slug, since)}
    return down, stale


def _pulls_since(cat, slug, since):
    return cat.conn.execute(
        "SELECT COUNT(*) FROM snapshots WHERE slug=? AND date>?", (slug, since)).fetchone()[0]


# ---- issue text ----

def _toml_link(slug):
    return f"https://github.com/{fi.REPO}/blob/main/datasets/{slug}.toml"


def _down_issue(slug, st):
    title = f"{slug}: source down since {st['since']}"
    body = "\n".join([
        MARK.format(kind="down", slug=slug), fi.BOT_MARK,
        f"Every pull of **{slug}** has failed for **{st['days']} pull days**, "
        f"since {st['since']}. Last good pull: {st['last_good'] or 'none recorded'}.",
        "",
        "Latest error:",
        "```",
        (st["detail"] or "")[:1000],
        "```",
        "",
        "The daily run still tries it every day, but no longer counts it as a failure, "
        "so this issue is the alert. The site keeps showing the last good pull.",
        "",
        f"Options: re-point `data_url` in [datasets/{slug}.toml]({_toml_link(slug)}), "
        "ask the publisher, or pause it with `enabled = false` until one of those lands.",
        "",
        "Closes by itself on the first day a pull succeeds.",
        "",
        fi.alert_footer(),
    ])
    return title, body


def _stale_issue(slug, info):
    title = f"{slug}: source unchanged since {info['since']}"
    body = "\n".join([
        MARK.format(kind="stale", slug=slug), fi.BOT_MARK,
        f"**{slug}** has served byte-identical data on every pull since "
        f"**{info['since']}** ({info['days']} days, {info['pulls']} pulls).",
        "",
        "The pulls themselves succeed, so nothing else reports this. Usually it means "
        "the layer is a one-off export, or the publisher moved to a new layer and left "
        "this one behind; sometimes it is just a quiet place.",
        "",
        f"Worth a look: the publisher's portal for a newer layer, and the notes in "
        f"[datasets/{slug}.toml]({_toml_link(slug)}).",
        "",
        "Closes by itself the day the content changes.",
        "",
        fi.alert_footer(),
    ])
    return title, body


# ---- GitHub ----

def ensure_labels():
    have = {l["name"] for l in fi.gh_json("label", "list", "--repo", fi.REPO,
                                          "--limit", "500", "--json", "name")}
    for name, (color, desc) in LABELS.items():
        if name not in have:
            fi.gh("label", "create", name, "--repo", fi.REPO, "--color", color,
                  "--description", desc, "--force", write=True)


def open_alerts(kind):
    """``slug -> issue number`` of the open alerts of one kind."""
    out = {}
    for r in fi.gh_json("issue", "list", "--repo", fi.REPO, "--label", f"source-{kind}",
                        "--state", "open", "--limit", "500", "--json", "number,body"):
        body = r.get("body") or ""
        for slug in _marked_slugs(body, kind):
            out[slug] = r["number"]
    return out


def _marked_slugs(body, kind):
    prefix = f"<!-- source-alert: {kind} "
    for line in body.splitlines():
        if line.startswith(prefix) and line.endswith(" -->"):
            yield line[len(prefix):-len(" -->")]


def plan(down, stale, open_down, open_stale):
    """The actions a sync would take: ``[(verb, kind, slug, payload)]``."""
    acts = []
    for kind, now, have, make in (("down", down, open_down, _down_issue),
                                  ("stale", stale, open_stale, _stale_issue)):
        for slug in sorted(now):
            if slug not in have:
                acts.append(("open", kind, slug, make(slug, now[slug])))
        for slug in sorted(have):
            if slug not in now:
                acts.append(("close", kind, slug, have[slug]))
    return acts


def _close_text(kind, slug):
    if kind == "down":
        return f"{fi.BOT_MARK}\n{slug} pulled successfully again. Closing."
    return f"{fi.BOT_MARK}\n{slug} published new content. Closing."


def sync(dry_run=False, force=False):
    if not force and not dry_run and datetime.now().hour in QUIET_HOURS:
        print("quiet hours: no alert issues opened or closed before 07:00")
        return
    down, stale = collect()
    acts = plan(down, stale, open_alerts("down"), open_alerts("stale"))
    if not acts:
        print(f"source alerts: nothing to change ({len(down)} down, {len(stale)} stale)")
        return
    if not dry_run:
        ensure_labels()
    for verb, kind, slug, payload in acts:
        if verb == "open":
            title, body = payload
            print(f"open  source-{kind:5s} {slug}: {title}")
            if not dry_run:
                fi.gh("issue", "create", "--repo", fi.REPO, "--title", title,
                      "--label", f"source-{kind}", "--body", body, write=True)
        else:
            print(f"close source-{kind:5s} {slug}: #{payload}")
            if not dry_run:
                fi.gh("issue", "close", str(payload), "--repo", fi.REPO,
                      "--comment", _close_text(kind, slug), write=True)


# ---- the owner's answers: discover / hold / go ----
#
# The first non-blank line of an owner comment on an alert issue, read the way
# flag_issues reads a verdict (case-insensitive, **bold** from a phone is still
# the word, optional ": note"):
#
#   discover [note]  queue a headless, read-only discovery for the city: is the
#                    layer frozen or quiet, and is there a newer one? The report
#                    is posted on the issue (label discovering -> discovered).
#                    review-flags.ps1 runs at most DISCOVER_PER_PASS per pass.
#   go [note]        approve what the latest proposal on the issue offers (say,
#                    the re-point a discovery recommended). Nothing headless acts
#                    on it: it is labelled and waits for an interactive session.
#   hold [note]      acknowledged, labelled on-hold.
#
# Only the owner's comments count, and only one newer than the bot's last
# comment; ``ack`` answers each one in the pass that reads it, and that reply
# is what consumes it. Helpers are called as ``fi.comment`` / ``fi.relabel`` /
# ``fi.gh`` so a test's monkeypatch reaches them.

DISCOVER_PER_PASS = 2
DISCOVER_MARK = "<!-- discover-queued -->"
REPORT_MAX = 60_000  # comments cap at 65,536 chars
ALERT_RE = re.compile(r"<!-- source-alert: (down|stale) (\S+) -->")

_MD = r"[*_`~]*"
_SEP = r"\s*(?:[:=,;]|-+|–|—)?\s*"
_CMD = re.compile(r"^\s*(?:>\s*)?" + _MD + r"(discover|hold|go)(?![A-Za-z0-9])" + _MD + _SEP
                  + r"(.*)$", re.IGNORECASE)
_NOTE_LINE = "Owner's note: "


def parse_command(body):
    """``{"word", "note"}`` when the comment's first non-blank line is one of
    the alert words, else None (a question or a remark files nothing)."""
    lines = [l.strip() for l in (body or "").splitlines() if l.strip()]
    if not lines:
        return None
    m = _CMD.match(lines[0])
    if not m:
        return None
    first = m.group(2).strip()
    note = ([first] if re.search(r"[^\W_]", first) else []) + lines[1:]
    return {"word": m.group(1).lower(), "note": " ".join(note).strip()}


def pending_command(cmts):
    """The owner's newest alert-word comment since the bot last spoke, or None."""
    last_bot = max((c["createdAt"] for c in cmts if fi.is_bot(c)), default="")
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if fi.is_bot(c) or c["createdAt"] <= last_bot or not fi.is_owner(c):
            continue
        if parse_command(c.get("body")) is not None:
            return c
    return None


def alert_issues(label=None):
    """Open source-alert issues (optionally only those carrying ``label``):
    ``[{number, url, kind, slug, labels}]``, by number."""
    out, seen = [], set()
    for lab in ([label] if label else ["source-down", "source-stale"]):
        for r in fi.gh_json("issue", "list", "--repo", fi.REPO, "--label", lab, "--state", "open",
                            "--limit", "500", "--json", "number,body,labels,url") or []:
            m = ALERT_RE.search(r.get("body") or "")
            if not m or r["number"] in seen:
                continue
            seen.add(r["number"])
            out.append({"number": r["number"], "url": r.get("url"), "kind": m.group(1),
                        "slug": m.group(2),
                        "labels": sorted(l["name"] for l in r.get("labels") or [])})
    return sorted(out, key=lambda it: it["number"])


def inbox():
    items = []
    for iss in alert_issues():
        c = pending_command(fi.comments(iss["number"]))
        if c:
            items.append({**iss, **parse_command(c["body"]), "comment_id": c.get("id"),
                          "comment_url": c.get("url")})
    return items


def _last_sunday(year, month):
    d = date(year, month, calendar.monthrange(year, month)[1])
    return d - timedelta(days=(d.weekday() - 6) % 7)


def _own_next_discussion(now=None):
    """The next monthly discussion: the last Sunday of the month, 18:30 local.
    Still this month's on the day itself until 18:30."""
    now = now or datetime.now()
    d = _last_sunday(now.year, now.month)
    at = datetime(d.year, d.month, d.day, 18, 30)
    if now < at:
        return at
    y, m = (now.year + 1, 1) if now.month == 12 else (now.year, now.month + 1)
    d = _last_sunday(y, m)
    return datetime(d.year, d.month, d.day, 18, 30)


# One date for both kinds of issue: flag_issues' helper when it has one.
next_discussion = getattr(fi, "next_discussion_date", None) or _own_next_discussion


def _when(v):
    if isinstance(v, datetime):
        return v.strftime("%A %Y-%m-%d, %H:%M")
    if isinstance(v, date):
        return v.strftime("%A %Y-%m-%d") + ", 18:30"
    return str(v)


def _with_note(text, note):
    return text + (f"\n\n{_NOTE_LINE}{note}" if note else "")


def ack(force=False):
    """Answer every pending discover / hold / go. A discover is labelled before
    it is replied to: if the reply fails, the next pass sees the comment again;
    the other way round the request would be consumed and lost. Quiet hours as
    for ``sync``: the 07:00 pass answers what came in overnight."""
    if not force and datetime.now().hour in QUIET_HOURS:
        print("quiet hours: no alert answers before 07:00")
        return 0
    items = inbox()
    if not items:
        print("alert inbox empty")
        return 0
    ensure_labels()
    queued = len(alert_issues("discovering"))
    failed = 0
    for it in items:
        n, slug, word, labels = it["number"], it["slug"], it["word"], set(it["labels"])
        try:
            if word == "discover":
                if "discovering" not in labels:
                    queued += 1
                fi.relabel(n, add=["discovering"],
                           remove=[l for l in ("discovered", "on-hold") if l in labels])
                when = ("this pass" if queued <= DISCOVER_PER_PASS
                        else f"a coming pass ({DISCOVER_PER_PASS} run per pass)")
                fi.comment(n, _with_note(
                    f"{DISCOVER_MARK}\nDiscovery queued for {when}: a read-only look at whether "
                    f"**{slug}**'s layer is frozen or just quiet, and for a newer one. The report "
                    "is posted here.", it["note"]))
            elif word == "hold":
                gone = [l for l in ("go", "discovering") if l in labels]
                fi.relabel(n, add=["on-hold"], remove=gone)
                fi.comment(n, _with_note(
                    "Held at the owner's request. It still closes by itself when the "
                    "source recovers."
                    + (" The queued discovery is cancelled." if "discovering" in gone else ""),
                    it["note"]))
            else:  # go
                fi.relabel(n, add=["go"], remove=[l for l in ("on-hold",) if l in labels])
                fi.comment(n, _with_note(
                    "Approved: queued for the next interactive session; the monthly discussion "
                    f"runs {_when(next_discussion())}. No headless pass acts on `go`.",
                    it["note"]))
            print(f"  {word:8s} #{n} {slug}: acknowledged")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  FAILED {word} #{n} {slug}: {e}", file=sys.stderr)
    return 1 if failed else 0


def discover_queue(limit=0):
    """Issues labelled ``discovering``: queued, report not yet posted. Each with
    the owner's note from the queued reply, for the brief."""
    items = alert_issues("discovering")
    items = items[:limit] if limit else items
    for it in items:
        it["note"] = ""
        for c in sorted(fi.comments(it["number"]), key=lambda c: c["createdAt"], reverse=True):
            body = c.get("body") or ""
            if fi.is_bot(c) and DISCOVER_MARK in body:
                it["note"] = next((l[len(_NOTE_LINE):].strip() for l in body.splitlines()
                                   if l.startswith(_NOTE_LINE)), "")
                break
    return items


def post_discovery(number, report=None, failed=None):
    """Post the report (or why there is none) and swap discovering -> discovered.
    The comment goes first: if relabelling fails, the report is already there
    and the worst case is one more run. A missing or empty report without
    ``failed`` is refused and the issue stays queued."""
    iss = fi.gh_json("issue", "view", str(number), "--repo", fi.REPO, "--json", "number,body,labels")
    m = ALERT_RE.search((iss or {}).get("body") or "")
    if not m:
        raise SystemExit(f"#{number} is not a source-alert issue")
    slug = m.group(2)
    labels = {l["name"] for l in iss.get("labels") or []}
    if failed is None:
        text = ""
        if report and os.path.exists(report):
            with open(report, encoding="utf-8-sig") as f:
                text = f.read().replace("\r", "").strip()
        if not text:
            raise SystemExit(f"no report in {report!r}; #{number} stays queued")
        if len(text) > REPORT_MAX:
            text = text[:REPORT_MAX] + "\n\n(report truncated)"
        body = (f"**Discovery report: {slug}** (headless and read-only; nothing was changed)\n\n"
                f"{text}\n\n---\n`go` approves the recommendation above, `hold` leaves it, "
                "`discover` with a note looks again.")
        add = ["discovered"]
    else:
        body = (f"Discovery for **{slug}** did not finish: {failed}. Nothing was changed. "
                "Reply `discover` to try again.")
        add = []
    ensure_labels()
    fi.comment(number, body)
    fi.relabel(number, add=add, remove=[l for l in ("discovering",) if l in labels])
    print(f"  #{number} {slug}: {'report posted' if failed is None else 'failure noted'}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("down")
    s = sub.add_parser("sync")
    s.add_argument("--dry-run", action="store_true", help="print what would change")
    s.add_argument("--force", action="store_true", help="ignore quiet hours")
    s = sub.add_parser("inbox", help="owner discover/hold/go comments not yet answered")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("ack", help="answer them: label, and one reply each")
    s.add_argument("--force", action="store_true", help="ignore quiet hours")
    s = sub.add_parser("discover-queue", help="issues with a discovery queued")
    s.add_argument("--json", action="store_true")
    s.add_argument("--limit", type=int, default=0, help="at most this many (0: all)")
    s = sub.add_parser("post-discovery", help="post a discovery report on its issue")
    s.add_argument("number", type=int)
    s.add_argument("report", nargs="?", help="the report file (markdown)")
    s.add_argument("--failed", metavar="REASON", help="no report: say why and unqueue it")
    args = p.parse_args(argv)

    if args.cmd == "sync":
        sync(dry_run=args.dry_run, force=args.force)
        return
    if args.cmd in ("inbox", "discover-queue"):
        items = inbox() if args.cmd == "inbox" else discover_queue(args.limit)
        if args.json:
            print(json.dumps(items, indent=2))  # ASCII-escaped: PowerShell 5.1 reads it intact
        elif not items:
            print("nothing waiting")
        for it in [] if args.json else items:
            what = it.get("word", "discover")
            print(f"  #{it['number']} {it['slug']} ({it['kind']})  {what}  {it.get('note', '')[:80]}")
        return
    if args.cmd == "ack":
        sys.exit(ack(force=args.force))
    if args.cmd == "post-discovery":
        if not (args.report or args.failed):
            p.error("post-discovery needs a report file or --failed REASON")
        post_discovery(args.number, args.report, args.failed)
        return
    down, stale = collect()
    if args.cmd == "down":
        for slug, st in sorted(down.items()):
            print(f"{slug} ({st['days']} days, last good {st['last_good'] or 'never'})")
        return
    for slug, st in sorted(down.items(), key=lambda kv: -kv[1]["days"]):
        print(f"down   {slug:22s} {st['days']:3d} pull days since {st['since']}  "
              f"last good {st['last_good'] or '-'}  {(st['detail'] or '')[:80]}")
    for slug, info in sorted(stale.items(), key=lambda kv: -kv[1]["days"]):
        print(f"stale  {slug:22s} {info['days']:3d} days unchanged since {info['since']}  "
              f"({info['pulls']} pulls)")


if __name__ == "__main__":
    main()
