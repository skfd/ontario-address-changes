"""Standing rulings: one owner answer that covers a campaign's future flag-days.

An owner comment on a flag issue whose first line is

    standing business [until YYYY-MM-DD]
    where MUNI=ORILLIA            (zero or more)
    The Orillia address-point correction, street by street.

files that issue's day like a plain ``business`` comment would, and records a
ruling in ``standing.toml``: future flags of the same city with the same
signature and field set are filed by the scheduled pass without asking again,
as long as the day passes the safety checks below. A day that fails one gets a
single bot reply naming the check and its numbers, and goes back to normal
triage. ``standing technical`` works the same way, reusing the rule the origin
day was filed with.

This module is pure: parsing, the ledger, matching, and the checks over a
day's rows. It never talks to GitHub; ``flag_issues.py`` does (``cmd_apply``
records a ruling, ``cmd_standing`` runs the auto-filing pass, ``_file``
re-verifies a ruling's authority before it files anything with it).

The checks, each measured on the day's flagged rows:

a. vault     the vault has no unreviewed anomaly row for the day
b. where     each ``where FIELD=VALUE`` matches at least 95% of the rows
c. uniform   (location) the unit move vectors do not all point one way:
             resultant length / moves < 0.5
d. oscillation (location) under 5% of the keys had a location-only change in
             the previous 30 snapshots
e. size      the row count is at most 3x the largest day already ruled
             business for this city, signature and field set

A day no single ruling fits is tried once more under several together (york:
Vaughan and Markham points moved on one day, 2026-12-18 and 12-25). Each row
must then meet every ``where`` of at least one of them, for 95% of the rows,
and check (c) also runs on each ruling's own rows, so a shift in one town
cannot hide in the scatter of the other. See ``_combined_checks``.
"""

import json
import math
import os
import re
import sqlite3
import sys
import tomllib
from datetime import date as date_t, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src import diff  # noqa: E402

LEDGER_PATH = os.path.join(ROOT, "standing.toml")
VERDICTS = ("business", "technical")
DEFAULT_DAYS = 90
MAX_DAYS = 180

WHERE_MIN_SHARE = 0.95
UNIFORM_MAX = 0.5
UNIFORM_PART_MIN = 10  # distinct moves; fewer line up by chance, so only the whole day is judged
OSCILLATION_MAX = 0.05
OSCILLATION_WINDOW = 30
SIZE_MAX_FACTOR = 3

# The bot reply to a day a ruling could not file; one per issue, ever.
CHECK_MARK = "<!-- standing-check -->"

_HEADER = """\
# Standing rulings: one owner answer covering a campaign's future flag-days.
#
# Written by tools/flag_issues.py when the repository owner comments
# `standing business|technical [until YYYY-MM-DD]` on a flag issue (see
# tools/standing.py and the review-flags skill). The scheduled pass files a
# later flag of the same slug, signature and field set under the ruling when
# every safety check passes, and leaves the day to a human when one fails.
#
# Append-only: never rewrite or delete an entry. To revoke one, add a line
#
#   revoked = "YYYY-MM-DD"
#
# to its block by hand. A revoked or expired ruling files nothing.

"""


# ---- parsing ----

_MD = r"[*_`~]*"
_SEP = r"\s*(?:[:=,;]|-+|–|—)?\s*"
_HEAD = re.compile(r"^\s*(?:>\s*)?" + _MD + r"standing(?![A-Za-z0-9])" + _MD + r"(.*)$",
                   re.IGNORECASE)
_TERMS = re.compile(r"^\s*" + _MD + r"(business|technical)(?![A-Za-z0-9])" + _MD
                    + r"(?:\s+until\s+(\S+))?" + _SEP + r"(.*)$", re.IGNORECASE)
_WHERE = re.compile(r"^\s*where\s+([^=\s]+)\s*=\s*(.*?)\s*$", re.IGNORECASE)
_VAULT = re.compile(r"^\s*vault\s*[:=]\s*(real|schema|artifact)\b" + _SEP + r"(.*)$",
                    re.IGNORECASE)
_RULE = re.compile(r"^\s*rule\s*[:=]\s*(.+)$", re.IGNORECASE)

USAGE = ("A standing ruling reads: first line `standing business` or `standing technical`, "
         "optionally `until YYYY-MM-DD`; then any `where FIELD=VALUE` lines; then a note "
         "saying what the campaign is.")


def is_standing(body):
    """Whether the comment's first non-blank line starts with ``standing``."""
    first = next((l for l in (body or "").splitlines() if l.strip()), "")
    return bool(_HEAD.match(first))


def parse(body):
    """A standing comment as a verdict dict (the shape ``parse_verdict``
    returns, plus ``standing = {until, where}``), ``{"error": ...}`` when it
    starts with ``standing`` but cannot be read, or None when it does not.
    Syntax only: the date limits are checked by ``terms`` at filing time."""
    lines = [l.rstrip() for l in (body or "").splitlines() if l.strip()]
    if not lines:
        return None
    m = _HEAD.match(lines[0])
    if not m:
        return None
    t = _TERMS.match(m.group(1))
    if not t:
        return {"error": "I could not read that standing ruling, so nothing was filed or "
                         "recorded. " + USAGE}
    verdict, until, rest = t.group(1).lower(), t.group(2), t.group(3).strip()
    if until is not None:
        until = until.strip("*_`~.,;:")
        try:
            until = date_t.fromisoformat(until).isoformat()
        except ValueError:
            return {"error": f"`until {t.group(2)}` is not a date I can read; write it as "
                             "YYYY-MM-DD. Nothing was filed or recorded. " + USAGE}
    out = {"verdict": verdict, "vault": None, "rule": "", "note": "", "bare": False,
           "standing": {"until": until, "where": []}}
    note = [rest] if re.search(r"[^\W_]", rest) else []
    vault_note = []
    for l in lines[1:]:
        mw = _WHERE.match(l)
        if mw:
            if not mw.group(2):
                return {"error": f"`{l.strip()}` names no value; write `where FIELD=VALUE`. "
                                 "Nothing was filed or recorded."}
            out["standing"]["where"].append(f"{mw.group(1)}={mw.group(2)}")
            continue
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
    return out


def terms(st, today):
    """The ruling's expiry as an ISO date, or an error saying why it is refused.
    Default 90 days from ``today``; at most 180; never in the past."""
    today = _d(today)
    if not st.get("until"):
        return (today + timedelta(days=DEFAULT_DAYS)).isoformat(), None
    until = _d(st["until"])
    if until < today:
        return None, (f"A standing ruling cannot end in the past (`until {until}`; today is "
                      f"{today}), so nothing was filed or recorded. Leave `until` out for "
                      f"{DEFAULT_DAYS} days, or give a date up to {MAX_DAYS} days ahead.")
    if until > today + timedelta(days=MAX_DAYS):
        latest = today + timedelta(days=MAX_DAYS)
        return None, (f"A standing ruling lasts at most {MAX_DAYS} days (until {latest}); "
                      f"`until {until}` is {(until - today).days} days away, so nothing was "
                      "filed or recorded. Comment again with an earlier date, and renew "
                      "the ruling when it runs out if the campaign is still going.")
    return until.isoformat(), None


def _d(v):
    return v if isinstance(v, date_t) else date_t.fromisoformat(str(v))


# ---- the ledger ----

def load(path=None):
    path = path or LEDGER_PATH
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        return tomllib.load(f).get("ruling", [])


def _s(v):
    return json.dumps(str(v), ensure_ascii=False)


def _entry_toml(r):
    lines = ["[[ruling]]",
             f"id = {int(r['id'])}",
             f"slug = {_s(r['slug'])}",
             f"signature = {_s(r['signature'])}",
             "fields = [" + ", ".join(_s(f) for f in r.get("fields", [])) + "]",
             f"verdict = {_s(r['verdict'])}",
             "where = [" + ", ".join(_s(w) for w in r.get("where", [])) + "]",
             f"until = {_s(r['until'])}",
             f"note = {_s(' '.join(str(r['note']).split()))}",
             f"created = {_s(r['created'])}",
             f"from_issue = {int(r['from_issue'])}",
             f"from_date = {_s(r['from_date'])}",
             f"from_comment_id = {_s(r['from_comment_id'])}",
             f"comment_url = {_s(r.get('comment_url') or '')}",
             ""]
    return "\n".join(lines) + "\n"


def ensure_ledger(path=None):
    path = path or LEDGER_PATH
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(_HEADER)


def record(slug, date, entries, verdict, where, until, note, from_issue, from_comment_id,
           comment_url, created, path=None):
    """Append one ruling per (signature, fields) of ``entries`` -- the day's
    flags the comment was posted on. Idempotent on the comment: a comment
    already recorded (a ``standing technical`` waiting a pass for Claude is read
    again) appends nothing. Returns the rulings for that comment, all of them."""
    path = path or LEDGER_PATH
    have = load(path)
    mine = [r for r in have if r.get("from_comment_id") == from_comment_id]
    if mine:
        return mine  # its scope was fixed the first time it was read
    scopes = []
    for e in entries:
        s = (e["signature"], tuple(sorted(e.get("fields", []))))
        if s not in scopes:
            scopes.append(s)
    next_id = max((int(r["id"]) for r in have), default=0) + 1
    fresh = []
    for sig, fields in scopes:
        fresh.append({"id": next_id, "slug": slug, "signature": sig, "fields": list(fields),
                      "verdict": verdict, "where": list(where), "until": until, "note": note,
                      "created": str(created), "from_issue": from_issue, "from_date": date,
                      "from_comment_id": from_comment_id, "comment_url": comment_url})
        next_id += 1
    if fresh:
        ensure_ledger(path)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            for r in fresh:
                f.write(_entry_toml(r))
    return fresh


def is_active(r, today):
    return not r.get("revoked") and _d(r["until"]) >= _d(today)


def active(rulings, today):
    return [r for r in rulings if is_active(r, today)]


def label(r):
    return f"S-{r['id']}"


def describe(r):
    where = "".join(f", where {w}" for w in r.get("where", []))
    fields = f" [{', '.join(r['fields'])}]" if r.get("fields") else ""
    return (f"standing ruling {label(r)} recorded: `{r['verdict']}` for {r['slug']} "
            f"{r['signature']}{fields}{where}, until {r['until']}")


# ---- matching ----

def _scope(x):
    return x["signature"], tuple(sorted(x.get("fields", [])))


def matches(r, slug, date, entry):
    """A ruling covers a flag entry of the same city, signature and field set
    dated on or after the day it was given on."""
    return (r["slug"] == slug and _scope(r) == _scope(entry)
            and str(date) >= str(r.get("from_date") or ""))


def cover(entries, rulings, slug, date):
    """(entry, [matching rulings, newest first]) for every entry, or None when
    any entry has none: a verdict files the whole day, so a ruling for the
    location sweep must not carry a mass-added riding on the same day. Several
    rulings can match one entry (york: one for Markham, one for Vaughan, each
    with its own ``where``); ``choose`` tries each."""
    out = []
    for e in entries:
        hits = sorted((r for r in rulings if matches(r, slug, date, e)),
                      key=lambda r: -int(r["id"]))
        if not hits:
            return None
        out.append((e, hits))
    return out or None


# ---- the checks, over rows ----

class Unmeasurable(Exception):
    """The day cannot be measured now (no store, no snapshot, vault down).
    Not a failure: skip it quietly and try again next pass."""


def _check(name, ok, text):
    return {"check": name, "ok": bool(ok), "text": text}


def check_vault(row):
    if row is None:
        return _check("vault", True, "vault: no anomaly row for the day")
    if row.get("verdict"):
        return _check("vault", True, f"vault: anomaly row answered `{row['verdict']}`")
    why = f": {row['why']}" if row.get("why") else ""
    return _check("vault", False, "vault: the vault flagged this day and nobody has answered "
                                  f"it yet ({row.get('test') or 'large change'}{why})")


_CANON = ("identity_key", "number", "street", "unit", "full", "latitude", "longitude")


def field_value(row, field):
    """A row's value for FIELD: a canonical column, or a source prop, either
    named case-insensitively. None when the row has no such field."""
    f = field.lower()
    if f in _CANON:
        return row.get(f)
    props = row.get("props")
    if isinstance(props, str):
        props = json.loads(props or "{}")
    for k, v in (props or {}).items():
        if k.lower() == f:
            return v
    return None


def _meets(row, cond):
    field, _, want = cond.partition("=")
    return (str(field_value(row, field.strip()) or "").strip().casefold()
            == want.strip().casefold())


def check_where(rows, cond):
    hit = sum(1 for r in rows if _meets(r, cond))
    n = len(rows)
    share = hit / n if n else 0.0
    return _check(f"where {cond}", n and share >= WHERE_MIN_SHARE,
                  f"where {cond}: {share:.1%} of rows ({hit:,}/{n:,}; needs "
                  f"{WHERE_MIN_SHARE:.0%})")


def _move(m):
    """(dx, dy) of a modified row's point move in local metres, or None."""
    old = {"latitude": m.get("latitude"), "longitude": m.get("longitude")}
    for c in m.get("changes", []):
        if c["field"] in ("latitude", "longitude"):
            old[c["field"]] = c["old"]
    try:
        olat, olon = float(old["latitude"]), float(old["longitude"])
        nlat, nlon = float(m["latitude"]), float(m["longitude"])
    except (TypeError, ValueError):
        return None
    if not (abs(olat) <= 90 and abs(nlat) <= 90 and abs(olon) <= 180 and abs(nlon) <= 180):
        return None
    mid = math.radians((olat + nlat) / 2)
    dx, dy = (nlon - olon) * 111_320 * math.cos(mid), (nlat - olat) * 111_320
    return (dx, dy) if (dx or dy) else None


def _move_key(m):
    """The point move as (old, new) at 5 decimals: unit rows riding one
    building's point share it, so they count as one move."""
    old = {"latitude": m.get("latitude"), "longitude": m.get("longitude")}
    for c in m.get("changes", []):
        if c["field"] in ("latitude", "longitude"):
            old[c["field"]] = c["old"]
    try:
        return tuple(round(float(v), 5) for v in (old["latitude"], old["longitude"],
                                                   m["latitude"], m["longitude"]))
    except (TypeError, ValueError):
        return None


def uniform_ratio(rows):
    """Resultant length of the unit move vectors over the number of distinct
    moves: 1.0 when every point went the same way (a datum shift, a
    re-projection), near 0 when they scatter (points re-placed lot by lot).
    Rows sharing one old->new point move (a building's unit rows riding its
    point, york 11-05's 208 at 1 Clark Ave W) count once, as the owner ruled
    2026-12-04. (ratio, distinct moves, rows moved)."""
    sx = sy = 0.0
    n = rows_moved = 0
    seen = set()
    for m in rows:
        v = _move(m)
        if v is None:
            continue
        rows_moved += 1
        key = _move_key(m)
        if key in seen:
            continue
        seen.add(key)
        L = math.hypot(*v)
        sx, sy, n = sx + v[0] / L, sy + v[1] / L, n + 1
    return (math.hypot(sx, sy) / n if n else None), n, rows_moved


def check_uniform(rows):
    ratio, n, rows_moved = uniform_ratio(rows)
    if ratio is None:
        return _check("uniform", False, f"uniform shift: no measurable point move among "
                                        f"{len(rows):,} rows")
    return _check("uniform", ratio < UNIFORM_MAX,
                  f"uniform shift: resultant {ratio:.2f} over {n:,} distinct moves "
                  f"({rows_moved:,} rows; needs under {UNIFORM_MAX})")


def check_oscillation(keys, moved_before):
    keys = set(keys)
    hit = len(keys & set(moved_before))
    share = hit / len(keys) if keys else 0.0
    return _check("oscillation", share < OSCILLATION_MAX,
                  f"oscillation: {share:.1%} of keys ({hit:,}/{len(keys):,}) had a "
                  f"location-only change in the previous {OSCILLATION_WINDOW} snapshots "
                  f"(needs under {OSCILLATION_MAX:.0%})")


_COUNT = re.compile(r"^\s*([\d,]+)")


def scope_count(entry):
    m = _COUNT.match(entry.get("scope") or "")
    return int(m.group(1).replace(",", "")) if m else None


def business_history(ledger, slug, entry, exclude_date):
    """Row counts of the days already ruled business for this city, signature
    and field set: the campaign's record, which a sudden giant day must not
    outgrow without a human."""
    out = []
    for f in ledger:
        if (f.get("slug") == slug and f.get("verdict") == "business"
                and f.get("status") == "reviewed" and f.get("date") != exclude_date
                and _scope(f) == _scope(entry)):
            n = scope_count(f)
            if n is not None:
                out.append((f["date"], n))
    return out


def check_size(n, history):
    if not history:
        return _check("size", False, f"size: {n:,} rows, and no day of this kind has been "
                                     "ruled business yet to compare with")
    day, biggest = max(history, key=lambda h: h[1])
    cap = SIZE_MAX_FACTOR * biggest
    return _check("size", n <= cap,
                  f"size: {n:,} rows (cap {SIZE_MAX_FACTOR}x the largest business day, "
                  f"{biggest:,} on {day}, = {cap:,})")


# ---- the day, from the store ----

def rows_for(d, entry):
    sig = entry["signature"]
    if sig == "mass-added":
        return d["added"]
    if sig == "mass-removed":
        return d["removed"]
    from src import flags
    fs = tuple(sorted(entry.get("fields", [])))
    return [m for m in d["modified"] if flags._fieldset(m) == fs]


def _ro(ds):
    uri = "file:" + os.path.abspath(ds.db_path).replace("\\", "/") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def day_pair(ds, date):
    """The (old, new, nonskipped snapshots, index of new) for a day, or raise."""
    if not os.path.exists(ds.db_path):
        raise Unmeasurable(f"no store at {ds.db_path}")
    snaps = diff.nonskipped(ds)
    for i in range(1, len(snaps)):
        if diff.snap_date(snaps[i]) == date:
            return snaps[i - 1], snaps[i], snaps, i
    raise Unmeasurable(f"no non-skipped snapshot dated {date}")


def location_moves_before(ds, keys, snaps, i, window=OSCILLATION_WINDOW):
    """Keys among ``keys`` that had a location-only change the site would show
    (diff semantics: ignore_fields, the location floor) in a transition into
    one of the ``window`` non-skipped snapshots before ``snaps[i]``. Read-only."""
    keys = list(keys)
    if not keys:
        return set()
    lo = max(1, i - window)
    targets = {snaps[j]["id"]: snaps[j - 1]["id"] for j in range(lo, i)}
    if not targets:
        return set()
    cols = ", ".join(("identity_key", "number", "street", "unit", "full", "longitude",
                      "latitude", "props", "payload_hash", "min_snapshot_id",
                      "max_snapshot_id"))
    spans = {}
    conn = _ro(ds)
    try:
        for k in range(0, len(keys), 500):
            chunk = keys[k:k + 500]
            for r in conn.execute(f"SELECT {cols} FROM addresses WHERE identity_key IN "
                                  f"({','.join('?' * len(chunk))})", chunk):
                spans.setdefault(r["identity_key"], []).append(dict(r))
    finally:
        conn.close()
    moved = set()
    for key, rs in spans.items():
        rs.sort(key=lambda r: r["min_snapshot_id"])
        for a, b in zip(rs, rs[1:]):
            prev = targets.get(b["min_snapshot_id"])
            if prev is None or not (prev <= a["max_snapshot_id"] < b["min_snapshot_id"]):
                continue
            if a["payload_hash"] == b["payload_hash"]:
                continue
            ch = diff.field_changes(a, b, ds.ignore_fields, ds.fields,
                                    diff.class_fields(ds), diff.area_fields(ds))
            if (ch and all(c["field"] in ("latitude", "longitude") for c in ch)
                    and not diff._below_location_floor(ds, a, b, ch)):
                moved.add(key)
                break
    return moved


def _load_day(ds, date):
    old, new, snaps, i = day_pair(ds, date)
    return diff.compute_diff(ds, old["id"], new["id"]), snaps, i


def _entry_checks(ds, day, slug, date, entry, ruling, ledger):
    d, snaps, i = day
    rows = rows_for(d, entry)
    if not rows:
        raise Unmeasurable(f"{entry['signature']} {entry.get('fields', [])}: no such "
                           "rows in the day's diff now")
    tag = f"{entry['signature']}" + (f" [{', '.join(entry['fields'])}]"
                                     if entry.get("fields") else "")
    checks = [check_where(rows, w) for w in ruling.get("where", [])]
    if ruling.get("verdict", "business") == "business" and "location" in entry.get("fields", []):
        # A business ruling is about real moves; a uniform or repeating one is
        # the feed's doing whatever the ruling said. (A technical ruling says
        # the feed did it, so these two would only argue with it.)
        checks.append(check_uniform(rows))
        moved = location_moves_before(ds, [m["identity_key"] for m in rows], snaps, i)
        checks.append(check_oscillation([m["identity_key"] for m in rows], moved))
    checks.append(check_size(len(rows), business_history(ledger, slug, entry, date)))
    for c in checks:
        c["entry"] = tag
        c["rows"] = len(rows)
        if "id" in ruling:
            c["ruling"] = label(ruling)
    return checks


def _combined_checks(day, entry, tried):
    """The entry under several rulings together, or None when no two of them
    each bring rows the others do not. ``tried`` is each ruling's own attempt,
    newest first: the whole-day checks are the same for all of them and are
    taken from there. Only rulings with a ``where`` and the same verdict
    combine. Returns (rulings used, the checks only the combination has, the
    whole-day checks)."""
    rows = rows_for(day[0], entry)
    n = len(rows)
    for verdict in dict.fromkeys(r["verdict"] for r, _ in tried):
        parts, covered = [], set()
        for r, own in tried:
            if r["verdict"] != verdict or not r.get("where"):
                continue
            hit = {k for k, row in enumerate(rows) if all(_meets(row, w) for w in r["where"])}
            if hit - covered:
                parts.append((r, own, hit))
                covered |= hit
        if len(parts) < 2:
            continue
        share = len(covered) / n
        conds = " or ".join(" and ".join(r["where"]) for r, _, _ in parts)
        special = [_check(f"where {conds}", share >= WHERE_MIN_SHARE,
                          f"where {conds}: {share:.1%} of rows ({len(covered):,}/{n:,}; needs "
                          f"{WHERE_MIN_SHARE:.0%})")]
        shared = [dict(c) for c in parts[0][1] if not c["check"].startswith("where ")]
        if any(c["check"] == "uniform" for c in shared):
            for r, _, hit in parts:
                mine = [rows[k] for k in sorted(hit)]
                if uniform_ratio(mine)[1] >= UNIFORM_PART_MIN:
                    c = check_uniform(mine)
                    c["text"] = f"{' and '.join(r['where'])} alone, {c['text']}"
                    special.append(c)
        for c in special + shared:
            c.update(entry=parts[0][1][0]["entry"], rows=n,
                     ruling="+".join(label(r) for r, _, _ in parts))
        return [r for r, _, _ in parts], special, shared
    return None


def measure(ds, slug, date, pairs, ledger, vault_row):
    """Every check for a day, as a list of check dicts. ``pairs`` is a list of
    (entry, ruling) -- for a read-only calibration run, the ruling can be a
    dict holding just ``where``. Raises Unmeasurable when the store cannot
    answer."""
    day = _load_day(ds, date)
    out = [check_vault(vault_row)]
    for entry, ruling in pairs:
        out += _entry_checks(ds, day, slug, date, entry, ruling, ledger)
    return out


def choose(ds, slug, date, cands, ledger, vault_row):
    """Pick, for each entry, the newest of its rulings whose checks all pass,
    or failing that several of them together (``_combined_checks``), one pair
    per ruling used.
    ``cands`` is ``cover``'s output. Returns (pairs, checks, ok): the chosen
    (entry, ruling) pairs and their checks when every entry found one; else
    ok is False and checks hold every ruling's attempt, for the reply."""
    day = _load_day(ds, date)
    vault = check_vault(vault_row)
    pairs, checks, ok = [], [vault], vault["ok"]
    for entry, rulings in cands:
        tried = [(r, _entry_checks(ds, day, slug, date, entry, r, ledger)) for r in rulings]
        good = next(((r, cs) for r, cs in tried if all(c["ok"] for c in cs)), None)
        if good:
            pairs.append((entry, good[0]))
            checks += good[1]
            continue
        both = _combined_checks(day, entry, tried)
        if both and all(c["ok"] for c in both[1] + both[2]):
            pairs += [(entry, r) for r in both[0]]
            checks += both[1] + both[2]
        else:
            ok = False
            pairs.append((entry, rulings[0]))
            checks += [c for _, cs in tried for c in cs] + (both[1] if both else [])
    return pairs, checks, ok


def filing_note(pairs, checks):
    """The note filed under a ruling: the ruling's own note, then what this
    day measured."""
    seen, parts = set(), []
    for _, r in pairs:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        parts.append(f"Standing ruling {label(r)} ({r['verdict']}, until {r['until']}"
                     + "".join(f", where {w}" for w in r.get("where", [])) + f"): {r['note']}")
    measured = "; ".join(c["text"] for c in checks)
    return " ".join(parts) + f" Checks passed on this day: {measured}."


def failure_reply(cands, checks):
    """The one reply to a covered day that no ruling could file. ``cands`` is
    ``cover``'s output: every ruling that was tried is named."""
    rs = {r["id"]: r for _, rulings in cands for r in rulings}
    names = ", ".join(label(r) for r in sorted(rs.values(), key=lambda r: int(r["id"])))
    many = len(rs) > 1
    bad = [c for c in checks if not c["ok"]]
    good = [c for c in checks if c["ok"]]

    def who(c):
        return f"{c['ruling']}: " if many and c.get("ruling") else ""
    lines = [CHECK_MARK,
             f"Standing ruling{'s' if many else ''} {names} cover{'' if many else 's'} this "
             f"day, but it failed {'a safety check' if len(bad) == 1 else f'{len(bad)} safety checks'}"
             ", so nothing was filed and the day is left for normal triage:", ""]
    lines += [f"- **failed** {who(c)}{c['text']}" for c in bad]
    lines += [f"- passed {who(c)}{c['text']}" for c in good]
    lines += ["", f"Answer it as usual. The ruling{'s stay' if many else ' stays'} in force for "
                  "other days; this issue will not be retried."]
    return "\n".join(lines)


def origin_rule(r, ledger):
    """The rule the ruling's origin day was filed with (a technical ruling
    reuses it), or "" until Claude has filed one."""
    for f in ledger:
        if (f.get("slug") == r["slug"] and f.get("date") == r.get("from_date")
                and _scope(f) == _scope(r) and f.get("verdict") == r["verdict"]):
            return f.get("rule") or ""
    return ""
