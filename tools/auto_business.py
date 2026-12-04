"""Auto-business: the tool files ``business`` itself on four classes of day.

The owner decided on 2026-12-04 to publish now and undo after. On a flag-day
whose every open entry falls in one of four classes, and passes every check of
that class, ``flag_issues.py auto`` files ``business`` with a note starting
``[auto:<class>]`` followed by what it measured. The owner reverses it
afterwards with ``technical``, ``bug`` or ``hold`` (``flags.override``).
Everything else stays as it was: Claude proposes and the owner decides.

    point-corrections   mass-modified [location]: points re-placed lot by lot
    units-listed        mass-added: units listed under addresses already there
    subdivision-adds    mass-added: a few streets, mostly new or nearly empty
    area-reassignment   mass-modified [F] or [F, full], F an area field
                        (hamlet, community) moving both ways

This module is pure: it measures a day from the store, the ledger and the
vault row, and says which class covers each entry and why it passed or
failed. It never talks to GitHub and never writes; ``flag_issues.py`` does
(``_file_auto`` re-runs ``evaluate_day`` itself before it files anything).
Deterministic Python throughout: no model decides a class.

Every check is computed, never short-circuited, so a "not filed" reply and the
calibration table show all the numbers. The thresholds below are the knobs.
"""

import os
import re
import sqlite3
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from src import flags  # noqa: E402
import standing  # noqa: E402  (tools/standing.py: the shared row checks)

# ---- thresholds ----

# point corrections
POINT_UNIFORM_MAX = 0.5          # resultant / distinct moves (standing.UNIFORM_MAX)
POINT_OSCILLATION_MAX = 0.05     # share of keys moved location-only in the window
POINT_OSCILLATION_WINDOW = 30    # non-skipped snapshots before the day
POINT_SIZE_FACTOR = 3            # x the largest past business location day
# With no such day: rows <= this share of the city. The spec said 0.02; set
# to 0 (never) by the 2026-12-04 calibration, a departure from the spec: over
# the 30 location days the owner ruled technical, the spec's checks passed 25
# with the location floor off (as a city flags before its floor is set) and 6
# with today's floors -- toronto's reprojection residue and geocode
# flip-flops, brampton/kingston/niagara-falls sub-parcel nudges -- while
# uniform and oscillation passed them all. A city's first business location
# day is the owner's to give; restore 0.02 to undo this.
POINT_NO_HISTORY_CITY_SHARE = 0.0
# A city where the owner already ruled a location day technical or bug has
# point noise on record; its location days stay with the owner (also beyond
# the spec; it costs muskoka's four business days after its 07-01 bug).
POINT_NO_PAST_REJECTIONS = True
# Unit de-stacking (mississauga 2026-11-01, ruled technical): unit rows that
# shared one old point and were each given their own. Measured; a day where
# this share reaches the cap is not a point correction.
POINT_STACKED_UNIT_MAX = 0.80

# units listed
UNITS_MIN_SHARE = 0.90           # added rows with a non-empty unit
# Of those, (number, street) active the day before. The spec says "their
# (number, street) had an active row": all of them. Guelph 10-22 and 10-23
# measure 100%, so the literal reading costs no business day on record.
UNITS_BASE_MIN_SHARE = 1.0

# subdivision adds
SUBDIV_MIN_STREETS = 5           # distinct streets <= max(this, adds / per-street)
SUBDIV_ADDS_PER_STREET = 20
SUBDIV_NEW_STREET_SHARE = 0.50   # adds on streets absent or nearly empty before
SUBDIV_SMALL_STREET_ROWS = 10    # "nearly empty": at most this many rows before

# both add classes
ADD_REMOVALS_MAX_SHARE = 0.10    # the day's removals / adds
ADD_REKEY_MAX_SHARE = 0.05       # added (number, street, unit) also among removed

# area reassignment
AREA_MIN_TRANSITIONS = 3         # distinct old -> new pairs
AREA_RESTYLE_MAX = 0.50          # flags._restyle_share
AREA_CITY_SHARE_MAX = 0.05       # rows / city
# A field whose values look like ids (norfolk's ROLLNUM) is a recode, not an
# area: a value of at least ID_MIN_LEN characters, at least ID_DIGIT_SHARE
# digits; the field is id-like when at least ID_FIELD_SHARE of its non-empty
# old/new values are.
ID_MIN_LEN = 6
ID_DIGIT_SHARE = 0.8
ID_FIELD_SHARE = 0.5

# vault growth (add classes only)
VAULT_GROWTH_TOLERANCE = 0.05    # |vault net - site added| / site added
VAULT_REWRITTEN_MAX = 0.02

# The undo window: publish keeps an auto-filed issue open this long.
HOLD_DAYS = 7

CLASSES = ("point-corrections", "units-listed", "subdivision-adds", "area-reassignment")
ADD_CLASSES = ("units-listed", "subdivision-adds")
NAMES = {"point-corrections": "point corrections", "units-listed": "units listed",
         "subdivision-adds": "subdivision adds", "area-reassignment": "area reassignment"}

NOTE_PREFIX = "[auto:"
# The one bot reply to a day the pass looked at and did not file.
CHECK_MARK = "<!-- auto-check -->"

_IDENTITY = {"identity_key", "number", "street", "unit", "full", "location",
             "latitude", "longitude"}

Unmeasurable = standing.Unmeasurable


def _check(name, ok, text):
    return {"check": name, "ok": bool(ok), "text": text}


def is_auto_note(note):
    return str(note or "").startswith(NOTE_PREFIX)


def auto_class(note):
    """The class an ``[auto:<class>]`` note names, or None."""
    m = re.match(r"\[auto:([\w+-]+)\]", str(note or ""))
    return m.group(1) if m else None


# ---- normalising ----

def _norm(v):
    """Case, spacing and punctuation folded away: "Trapper's Trail Rd" and
    "TRAPPERS TRAIL RD" are one street for these checks. Stricter for the
    re-key test (more matches), and kinder to the base-address lookup."""
    return re.sub(r"[^0-9a-z]", "", str(v or "").casefold())


def _empty(v):
    return v is None or str(v).strip() == ""


def id_like_value(v):
    s = str(v or "").strip()
    if len(s) < ID_MIN_LEN:
        return False
    return sum(c.isdigit() for c in s) / len(s) >= ID_DIGIT_SHARE


def id_like_share(values):
    vals = [v for v in values if not _empty(v)]
    return (sum(id_like_value(v) for v in vals) / len(vals)) if vals else 0.0


# ---- the day ----

class Day:
    """One day measured from the store: the diff, the snapshots around it,
    and (lazily) the active (number, street) pairs of the day before."""

    def __init__(self, ds, date):
        old, new, snaps, i = standing.day_pair(ds, date)
        from src import diff
        self.ds, self.date = ds, date
        self.old, self.new, self.snaps, self.i = old, new, snaps, i
        self.d = diff.compute_diff(ds, old["id"], new["id"])
        self.city = int(old.get("row_count") or 0)
        self._before = None

    def before(self):
        """(set of normalised (number, street), Counter of normalised street)
        over the rows active in the previous snapshot. Read-only."""
        if self._before is None:
            pairs, streets = set(), Counter()
            conn = standing._ro(self.ds)
            try:
                for r in conn.execute("SELECT number, street FROM addresses WHERE "
                                      "min_snapshot_id <= ? AND max_snapshot_id >= ?",
                                      (self.old["id"], self.old["id"])):
                    s = _norm(r["street"])
                    pairs.add((_norm(r["number"]), s))
                    streets[s] += 1
            finally:
                conn.close()
            self._before = (pairs, streets)
        return self._before


def _share(a, b):
    return a / b if b else 0.0


# ---- the add classes ----

def check_removals(day, adds):
    n_rm = len(day.d["removed"])
    share = _share(n_rm, len(adds))
    return _check("removals", adds and share < ADD_REMOVALS_MAX_SHARE,
                  f"removals: {n_rm:,} that day = {share:.1%} of {len(adds):,} adds "
                  f"(needs under {ADD_REMOVALS_MAX_SHARE:.0%})")


def rekey_share(adds, removed):
    gone = {(_norm(r.get("number")), _norm(r.get("street")), _norm(r.get("unit")))
            for r in removed}
    hit = sum(1 for r in adds
              if (_norm(r.get("number")), _norm(r.get("street")), _norm(r.get("unit"))) in gone)
    return hit, _share(hit, len(adds))


def check_rekey(day, adds):
    hit, share = rekey_share(adds, day.d["removed"])
    return _check("re-key", share < ADD_REKEY_MAX_SHARE,
                  f"re-key: {share:.1%} of adds ({hit:,}/{len(adds):,}) have a (number, street, "
                  f"unit) also among the day's removed rows (needs under {ADD_REKEY_MAX_SHARE:.0%})")


def units_listed(day, adds):
    n = len(adds)
    with_unit = [r for r in adds if not _empty(r.get("unit"))]
    share = _share(len(with_unit), n)
    out = [_check("units", n and share >= UNITS_MIN_SHARE,
                  f"units: {share:.1%} of adds ({len(with_unit):,}/{n:,}) carry a unit "
                  f"(needs {UNITS_MIN_SHARE:.0%})")]
    pairs, _ = day.before()
    based = sum(1 for r in with_unit if (_norm(r.get("number")), _norm(r.get("street"))) in pairs)
    bshare = _share(based, len(with_unit))
    out.append(_check("base address", with_unit and bshare >= UNITS_BASE_MIN_SHARE,
                      f"base address: {bshare:.1%} of the unit rows ({based:,}/{len(with_unit):,}) "
                      f"sit on a (number, street) active the day before "
                      f"(needs {UNITS_BASE_MIN_SHARE:.0%})"))
    out.append(check_removals(day, adds))
    out.append(check_rekey(day, adds))
    return out


def subdivision_adds(day, adds):
    n = len(adds)
    streets = Counter(_norm(r.get("street")) for r in adds)
    cap = max(SUBDIV_MIN_STREETS, n // SUBDIV_ADDS_PER_STREET)
    out = [_check("streets", n and len(streets) <= cap,
                  f"streets: {len(streets):,} distinct for {n:,} adds (cap max("
                  f"{SUBDIV_MIN_STREETS}, adds/{SUBDIV_ADDS_PER_STREET}) = {cap:,})")]
    _, before = day.before()
    fresh = sum(c for s, c in streets.items() if before.get(s, 0) <= SUBDIV_SMALL_STREET_ROWS)
    share = _share(fresh, n)
    out.append(_check("new streets", n and share >= SUBDIV_NEW_STREET_SHARE,
                      f"new streets: {share:.1%} of adds ({fresh:,}/{n:,}) on streets absent "
                      f"or with <= {SUBDIV_SMALL_STREET_ROWS} rows the day before "
                      f"(needs {SUBDIV_NEW_STREET_SHARE:.0%})"))
    out.append(check_removals(day, adds))
    out.append(check_rekey(day, adds))
    return out


# ---- point corrections ----

def _old_point(m):
    old = {"latitude": m.get("latitude"), "longitude": m.get("longitude")}
    for c in m.get("changes", []):
        if c["field"] in ("latitude", "longitude"):
            old[c["field"]] = c["old"]
    try:
        return round(float(old["latitude"]), 5), round(float(old["longitude"]), 5)
    except (TypeError, ValueError):
        return None


def _new_point(m):
    try:
        return round(float(m["latitude"]), 5), round(float(m["longitude"]), 5)
    except (TypeError, ValueError, KeyError):
        return None


def stacked_unit_share(rows):
    """Share of rows that are units which shared their old point with other
    rows and were spread to points of their own: one building's stacked unit
    points pulled apart (mississauga 2026-11-01, ruled technical). Units that
    ride their building's point together to one new point (york 2026-11-06,
    ruled business) are not counted: their group still shares one point."""
    groups = {}
    for m in rows:
        p = _old_point(m)
        if p is not None:
            groups.setdefault(p, []).append(m)
    hit = 0
    for ms in groups.values():
        if len(ms) > 1 and len({_new_point(m) for m in ms}) > 1:
            hit += sum(1 for m in ms if not _empty(m.get("unit")))
    return hit, _share(hit, len(rows))


def past_business(ledger, slug, entry, date):
    """The owner's business days of this kind strictly before ``date`` --
    never a later ruling, and never an automatic filing (the record the size
    cap grows from must be the owner's, not its own)."""
    earlier = [f for f in ledger if str(f.get("date", "")) < str(date)
               and not is_auto_note(f.get("note"))]
    return standing.business_history(earlier, slug, entry, date)


def past_rejections(ledger, slug, entry, date):
    """(date, verdict) of this city's days of the same kind ruled technical or
    bug strictly before ``date``, oldest first."""
    want = standing._scope(entry)
    return sorted((str(f["date"]), f["verdict"]) for f in ledger
                  if f.get("slug") == slug and str(f.get("date", "")) < str(date)
                  and f.get("status") == "reviewed" and f.get("verdict") in ("technical", "bug")
                  and standing._scope(f) == want)


def point_corrections(day, entry, rows, ledger, slug):
    out = []
    ratio, n, moved = standing.uniform_ratio(rows)
    if ratio is None:
        out.append(_check("uniform", False, f"uniform shift: no measurable point move among "
                                            f"{len(rows):,} rows"))
    else:
        out.append(_check("uniform", ratio < POINT_UNIFORM_MAX,
                          f"uniform shift: resultant {ratio:.2f} over {n:,} distinct moves "
                          f"({moved:,} rows; needs under {POINT_UNIFORM_MAX})"))
    keys = [m["identity_key"] for m in rows]
    before = standing.location_moves_before(day.ds, keys, day.snaps, day.i,
                                            window=POINT_OSCILLATION_WINDOW)
    hit = len(set(keys) & before)
    osc = _share(hit, len(set(keys)))
    out.append(_check("oscillation", osc < POINT_OSCILLATION_MAX,
                      f"oscillation: {osc:.1%} of keys ({hit:,}/{len(set(keys)):,}) moved "
                      f"location-only in the previous {POINT_OSCILLATION_WINDOW} snapshots "
                      f"(needs under {POINT_OSCILLATION_MAX:.0%})"))
    hist = past_business(ledger, slug, entry, day.date)
    if hist:
        hday, biggest = max(hist, key=lambda h: h[1])
        cap = POINT_SIZE_FACTOR * biggest
        out.append(_check("size", len(rows) <= cap,
                          f"size: {len(rows):,} rows (cap {POINT_SIZE_FACTOR}x the largest past "
                          f"business day, {biggest:,} on {hday}, = {cap:,})"))
    else:
        share = _share(len(rows), day.city)
        ok = bool(day.city) and POINT_NO_HISTORY_CITY_SHARE > 0 and \
            share <= POINT_NO_HISTORY_CITY_SHARE
        need = (f"needs <= {POINT_NO_HISTORY_CITY_SHARE:.0%} of the city"
                if POINT_NO_HISTORY_CITY_SHARE > 0 else
                "the first business location day of a city is the owner's")
        out.append(_check("size", ok, f"size: {len(rows):,} rows = {share:.2%} of {day.city:,}, "
                                      f"and no past business location day ({need})"))
    if POINT_NO_PAST_REJECTIONS:
        bad = past_rejections(ledger, slug, entry, day.date)
        out.append(_check("track record", not bad,
                          "track record: " + (
                              f"the owner ruled {len(bad)} earlier location day(s) technical/bug "
                              f"here ({', '.join(f'{d} {v}' for d, v in bad[-3:])})" if bad else
                              "no earlier location day ruled technical or bug")))
    hit, share = stacked_unit_share(rows)
    out.append(_check("unit de-stacking", share < POINT_STACKED_UNIT_MAX,
                      f"unit de-stacking: {share:.1%} of rows ({hit:,}/{len(rows):,}) are units "
                      f"spread out from a shared old point (needs under "
                      f"{POINT_STACKED_UNIT_MAX:.0%})"))
    return out


# ---- area reassignment ----

def area_field(entry):
    """The area field of a [F] or [F, full] entry, or None."""
    fs = [f for f in entry.get("fields", []) if f != "full"]
    if len(fs) != 1 or len(entry.get("fields", [])) > 2:
        return None
    f = fs[0]
    return None if f.lower() in _IDENTITY else f


def area_reassignment(day, entry, rows):
    field = area_field(entry)
    pairs = [(c["old"], c["new"]) for m in rows for c in m["changes"] if c["field"] == field]
    distinct = Counter(pairs)
    to_empty = sum(n for (o, nw), n in distinct.items() if not _empty(o) and _empty(nw))
    from_empty = sum(n for (o, nw), n in distinct.items() if _empty(o) and not _empty(nw))
    to_other = sum(n for (o, nw), n in distinct.items()
                   if not _empty(o) and not _empty(nw) and o != nw)
    both = to_empty and (from_empty or to_other)
    out = [_check("transitions", len(distinct) >= AREA_MIN_TRANSITIONS and both,
                  f"transitions: {len(distinct):,} distinct old->new (needs "
                  f"{AREA_MIN_TRANSITIONS}); value->empty {to_empty:,}, empty->value "
                  f"{from_empty:,}, value->other {to_other:,} (needs value->empty and one "
                  "of the others)")]
    idl = id_like_share([v for p in pairs for v in p])
    out.append(_check("id-like", idl < ID_FIELD_SHARE,
                      f"id-like: {idl:.0%} of {field}'s values are {ID_MIN_LEN}+ characters, "
                      f"{ID_DIGIT_SHARE:.0%}+ digits (needs under {ID_FIELD_SHARE:.0%}: an id "
                      "recode is not an area move)"))
    rs = flags._restyle_share(pairs)
    out.append(_check("restyle", rs < AREA_RESTYLE_MAX,
                      f"restyle: {rs:.0%} of transitions only restyle the value "
                      f"(needs under {AREA_RESTYLE_MAX:.0%})"))
    share = _share(len(rows), day.city)
    out.append(_check("size", day.city and share <= AREA_CITY_SHARE_MAX,
                      f"size: {len(rows):,} rows = {share:.2%} of {day.city:,} "
                      f"(needs <= {AREA_CITY_SHARE_MAX:.0%})"))
    touched = sum(1 for m in rows if any(c["field"] in ("number", "street", "unit")
                                         for c in m["changes"]))
    out.append(_check("address unchanged", touched == 0,
                      f"address unchanged: {touched:,} rows changed number, street or unit"))
    return out


# ---- the classes an entry can be ----

def candidates(entry):
    sig, fields = entry.get("signature"), list(entry.get("fields", []))
    if sig == "mass-added":
        return ["units-listed", "subdivision-adds"]
    if sig == "mass-modified" and fields == ["location"]:
        return ["point-corrections"]
    if sig == "mass-modified" and area_field(entry):
        return ["area-reassignment"]
    return []


def tag(entry):
    fs = entry.get("fields") or []
    return entry["signature"] + (f" [{', '.join(fs)}]" if fs else "")


def measure_entry(day, entry, ledger, slug):
    """{"entry", "rows", "tried": [(class, checks)], "cls"}: every candidate
    class measured in full; ``cls`` is the first whose checks all pass."""
    rows = standing.rows_for(day.d, entry)
    tried = []
    for cls in candidates(entry):
        if not rows:
            checks = [_check("rows", False, f"{tag(entry)}: no such rows in the day's diff now")]
        elif cls == "point-corrections":
            checks = point_corrections(day, entry, rows, ledger, slug)
        elif cls == "units-listed":
            checks = units_listed(day, rows)
        elif cls == "subdivision-adds":
            checks = subdivision_adds(day, rows)
        else:
            checks = area_reassignment(day, entry, rows)
        tried.append((cls, checks))
    cls = next((c for c, cs in tried if all(x["ok"] for x in cs)), None)
    return {"entry": tag(entry), "rows": len(rows), "tried": tried, "cls": cls,
            "overrode": entry.get("overrode")}


def check_vault(row, cls, added):
    """(check, file_real). No row, or an answered one, is fine. An unanswered
    row passes only on an add day that looks like pure growth, and then the
    vault is answered ``real`` along with the filing."""
    if row is None:
        return _check("vault", True, "vault: no anomaly row for the day"), False
    if row.get("verdict"):
        return _check("vault", True, f"vault: anomaly row answered `{row['verdict']}`"), False
    a = row.get("addresses") or {}
    test = row.get("test") or "large change"
    if cls not in ADD_CLASSES:
        return _check("vault", False, f"vault: unanswered `{test}` row ({row.get('why', '')}); "
                                      "only an add day can pass one"), False
    net, rw = a.get("net"), a.get("rewritten")
    if test != "features" or net is None or rw is None or not added:
        return _check("vault", False, f"vault: unanswered `{test}` row, not measurable as "
                                      f"growth ({row.get('why', '')})"), False
    off = abs(net - added) / added
    ok = off <= VAULT_GROWTH_TOLERANCE and rw < VAULT_REWRITTEN_MAX
    return _check("vault", ok,
                  f"vault: unanswered `features` row; growth {net:+,} vs {added:,} added "
                  f"({off:.1%} apart, needs <= {VAULT_GROWTH_TOLERANCE:.0%}), {rw:.2%} rewritten "
                  f"(needs under {VAULT_REWRITTEN_MAX:.0%})"), ok


def evaluate_day(ds, slug, date, entries, ledger, vault_row, day=None):
    """Every check for a day. Returns a dict:

    ok          file business (every entry one class, all its checks pass)
    cls         that class, or None
    entries     measure_entry() per entry
    day_checks  the day-wide checks (vault, one class, overrides)
    vault_real  also answer the vault ``real`` (the growth case)
    failed      the failed checks, as text, for the "not filed" reply
    note        the ledger note when ok

    Raises Unmeasurable when the store cannot answer."""
    day = day or Day(ds, date)
    measured = [measure_entry(day, e, ledger, slug) for e in entries]
    classes = {m["cls"] for m in measured}
    day_checks = []
    failed = []
    for m in measured:
        if not m["tried"]:
            failed.append(f"{m['entry']}: no class covers it")
        elif m["cls"] is None:
            for cls, cs in m["tried"]:
                bad = "; ".join(c["text"] for c in cs if not c["ok"])
                failed.append(f"{m['entry']} as {NAMES[cls]}: {bad}")
        if m.get("overrode"):
            failed.append(f"{m['entry']}: the owner reversed an automatic filing here "
                          f"({m['overrode']})")
    one = len(classes) == 1 and None not in classes
    if len(classes - {None}) > 1:
        day_checks.append(_check("one class", False,
                                 "one class: the entries pass different classes ("
                                 + ", ".join(sorted(NAMES[c] for c in classes - {None}))
                                 + "); a day files under one"))
        failed.append(day_checks[-1]["text"])
    cls = next(iter(classes)) if one else None
    vcheck, vreal = check_vault(vault_row, cls if one else
                                (next(iter(classes - {None}), None)), len(day.d["added"]))
    day_checks.insert(0, vcheck)
    if not vcheck["ok"]:
        failed.append(vcheck["text"])
    ok = one and not failed
    out = {"ok": ok, "cls": cls if ok else None, "entries": measured,
           "day_checks": day_checks, "vault_real": bool(ok and vreal), "failed": failed,
           "city": day.city, "added": len(day.d["added"]), "removed": len(day.d["removed"])}
    out["note"] = filing_note(out) if ok else ""
    return out


def _passed_texts(res):
    texts = [c["text"] for c in res["day_checks"] if c["ok"]]
    for m in res["entries"]:
        for cls, cs in m["tried"]:
            if cls == m["cls"]:
                texts += [f"{m['entry']}: {c['text']}" if len(res["entries"]) > 1 else c["text"]
                          for c in cs]
    return texts


def filing_note(res):
    """``[auto:<class>]`` and the measured values: the ledger record."""
    return f"{NOTE_PREFIX}{res['cls']}] " + "; ".join(_passed_texts(res)) + "."


_READING = {
    "point-corrections": "{rows} points moved, not one way and not back and forth: points "
                         "re-placed lot by lot",
    "units-listed": "{rows} addresses added, nearly all units under addresses already listed: "
                    "the register listing units",
    "subdivision-adds": "{rows} addresses added on a few streets that were new or nearly empty: "
                        "a subdivision",
    "area-reassignment": "{rows} rows moved between areas in both directions, address unchanged: "
                         "an area reassignment",
}


def reading(res):
    """One paragraph, with the numbers, for the filing comment."""
    rows = sum(m["rows"] for m in res["entries"])
    head = _READING[res["cls"]].format(rows=f"{rows:,}")
    return head + ". Measured: " + "; ".join(_passed_texts(res)) + "."


def not_filed_reply(res):
    lines = [CHECK_MARK, "auto: not filed: " + " | ".join(res["failed"]), "",
             "The day goes on to normal triage. This is said once; the pass does not retry it."]
    return "\n".join(lines)


def summary_line(res):
    """One line for the console and the calibration table."""
    if res["ok"]:
        return f"PASS {res['cls']}"
    return "FAIL " + " | ".join(res["failed"])
