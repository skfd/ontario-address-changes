"""Diff two snapshots of a dataset's SCD-2 store into added / removed / modified.

Provides both a one-line console summary (report_latest) and the detailed,
field-level diff + per-identity history that the HTML reports consume.
"""

import json
import math
import os
import re
from collections import Counter

from src import db
from src.normalize import EDIT_METADATA_FIELDS  # single source of truth; also stripped from props at import

_FULL_COLS = ("identity_key", "number", "street", "unit", "full",
              "longitude", "latitude", "props", "payload_hash")

_CANONICAL_DISPLAY = {
    "number": "Address Number", "street": "Street", "unit": "Unit",
    "full": "Full Address", "longitude": "Location (longitude)",
    "latitude": "Location (latitude)", "location": "Location",
}

_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


# ---- snapshot helpers ----

def nonskipped(ds):
    return [s for s in db.get_snapshots(ds) if not s["skipped"]]


def snap_date(s):
    m = _DATE_RE.search(s["filename"] or "")
    return m.group(1) if m else (s["downloaded"] or "")[:10]


# ---- active set ----

def _active(conn, snapshot_id):
    rows = conn.execute(
        f"SELECT {', '.join(_FULL_COLS)} FROM addresses "
        "WHERE min_snapshot_id <= ? AND max_snapshot_id >= ?",
        (snapshot_id, snapshot_id)).fetchall()
    return {r["identity_key"]: dict(r) for r in rows}


def prop_keys(ds, snapshot_id):
    """Sorted distinct source-prop keys across the active rows of a snapshot."""
    conn = db.init_db(ds)
    rows = conn.execute(
        "SELECT DISTINCT je.key FROM addresses, json_each(addresses.props) AS je "
        "WHERE min_snapshot_id <= ? AND max_snapshot_id >= ?",
        (snapshot_id, snapshot_id)).fetchall()
    conn.close()
    return sorted(r[0] for r in rows)


# ---- field-level change detection ----

_CANON_ORDER = {f: i for i, f in enumerate(
    ("number", "street", "unit", "full", "latitude", "longitude"))}


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def class_fields(ds):
    """Lower-cased [classes] boundary and status props: the fields whose blank ->
    value fills are not changes. Not place_name: a landmark name attached to an
    address (toronto "St. Clair Ravine", 605 rows) makes the register more exact,
    which the owner reads as a change (2026-12-04)."""
    cl = ds.classes or {}
    return {f.lower() for c in ("boundary", "status") for f in cl.get(c, [])}


def area_fields(ds):
    """Lower-cased [classes] boundary props, whose value -> blank is not a change when
    nothing else on the row changed: a ward blanked alone is a record mid-edit
    (kingston 2026-08: wards blanked while a record was re-edited, refilled days later).
    A clear that comes with the address changing is reported: oxford 2026-11-11 dropped
    hamlets (Community KINTORE -> blank) together with the hamlet in `full`."""
    return {f.lower() for f in (ds.classes or {}).get("boundary", [])}


# Postal codes are background facts wherever a feed carries one (DESIGN.md §2): a code
# joined onto existing addresses is an improvement, not news (durham 2026-08-18 filled
# 957 in one batch). Matched by name so no city has to list it.
_POSTAL_RE = re.compile(r"postal|post_?code", re.I)

# Change kinds (DESIGN.md §2). Every change compute_diff reports carries one.
NEWS, IMPROVEMENT, WITHDRAWAL = "news", "improvement", "withdrawal"


def background_fields(ds):
    """Lower-cased props whose fill is an improvement and whose clear is a withdrawal:
    [classes] boundary, [profiles] background and every [value_groups] prop. Postal-code
    props join by name (_POSTAL_RE) inside field_changes."""
    cl = ds.classes or {}
    return ({f.lower() for f in cl.get("boundary", [])}
            | {f.lower() for f in getattr(ds, "background", None) or []}
            | set(getattr(ds, "value_groups", None) or {}))


def status_fields(ds):
    return {f.lower() for f in (ds.classes or {}).get("status", [])}


def _same_group(groups, k, old, new):
    """True when both values are set and sit in one value group of prop k. A value
    outside every group is a group of its own, so a move into it is news until a
    review places it."""
    g = (groups or {}).get(k.lower())
    if not g or _blank(old) or _blank(new):
        return False
    return g.get(str(old), ("", str(old))) == g.get(str(new), ("", str(new)))


def field_changes(old, new, ignore=(), field_map=None, fill_fields=(), area=(),
                  groups=None, background=None, status=None):
    """List of {field, old, new, display_field[, kind]} between two row dicts.

    `ignore` is a set of source prop names (case-insensitive) whose changes are
    not counted — used to silence per-dataset noise fields (see Dataset.ignore_fields).
    Edit-metadata props (EDIT_METADATA_FIELDS) are always ignored.

    `field_map` is the dataset's canonical->source mapping (Dataset.fields). The
    canonical columns are copies of mapped source props, so when a canonical field
    changed, the matching source-prop change is dropped as a duplicate echo.

    `groups` (Dataset.value_groups): a move between two values of one group is not a
    change (brampton PROP_CODE_DESC, Condo Apartment -> High Rise MultiResidential Apt).

    Two modes. With `background` and `status` None (the legacy mode, kept for callers
    that read every change as news), `fill_fields` (class_fields) are props whose blank
    -> value change is dropped, and a value -> blank in `area` (area_fields) is dropped
    when nothing else on the row changed.

    With `background` and `status` given (compute_diff), every change carries a `kind`
    (DESIGN.md §2): in `background` props (and postal codes) a fill is an improvement
    and a clear a withdrawal; in `status` props a fill is still dropped (§6: publishers
    join lifecycle values late) and a clear is a withdrawal; everything else is news.
    """
    kinds = background is not None or status is not None
    ignore = {k.lower() for k in ignore} | EDIT_METADATA_FIELDS
    fill = {k.lower() for k in fill_fields}
    area = {k.lower() for k in area}
    bg = {k.lower() for k in background or ()}
    st = {k.lower() for k in status or ()}
    out, clears = [], []
    changed_canon = set()
    for f in ("number", "street", "unit", "full", "latitude", "longitude"):
        if (old.get(f) if old.get(f) != "" else None) != (new.get(f) if new.get(f) != "" else None):
            ch = {"field": f, "old": old.get(f), "new": new.get(f),
                  "display_field": _CANONICAL_DISPLAY.get(f, f)}
            if kinds:
                ch["kind"] = NEWS
            out.append(ch)
            changed_canon.add(f)
    echoes = {src.lower() for canon, src in (field_map or {}).items()
              if src and canon in changed_canon}
    oldp = json.loads(old.get("props") or "{}")
    newp = json.loads(new.get("props") or "{}")
    for k in sorted(set(oldp) | set(newp)):
        kl = k.lower()
        if kl in ignore or kl in echoes:
            continue
        ov, nv = oldp.get(k), newp.get(k)
        if ov == nv or _same_group(groups, k, ov, nv):
            continue
        ch = {"field": k, "old": ov, "new": nv, "display_field": k}
        if kinds:
            background_prop = kl in bg or bool(_POSTAL_RE.search(k))
            if _blank(ov) and not _blank(nv):
                if kl in st and not background_prop:
                    continue
                ch["kind"] = IMPROVEMENT if background_prop else NEWS
            elif _blank(nv) and not _blank(ov):
                ch["kind"] = WITHDRAWAL if (background_prop or kl in st) else NEWS
            else:
                ch["kind"] = NEWS
            out.append(ch)
            continue
        if kl in fill and _blank(ov) and not _blank(nv):
            continue
        if kl in area and _blank(nv):
            clears.append(ch)
            continue
        out.append(ch)
    if out and clears:
        out = sorted(out + clears, key=lambda c: (c["field"] not in _CANON_ORDER,
                                                  _CANON_ORDER.get(c["field"], 0), c["field"]))
    return out


def field_kinds(ds):
    """The keyword arguments that put field_changes in kinds mode for `ds`."""
    return {"groups": getattr(ds, "value_groups", None) or {},
            "background": background_fields(ds), "status": status_fields(ds)}


def _move_m(old, new):
    """Metres between two rows' points (equirectangular, same formula as
    report._combine_location). None when either point is unusable."""
    pts = (old.get("latitude"), old.get("longitude"),
           new.get("latitude"), new.get("longitude"))
    if any(p is None for p in pts):
        return None
    olat, olon, nlat, nlon = (float(p) for p in pts)
    if not (abs(olat) <= 90 and abs(nlat) <= 90 and abs(olon) <= 180 and abs(nlon) <= 180):
        return None  # projected coords from an old snapshot; degree math explodes
    mid = math.radians((olat + nlat) / 2)
    return math.hypot((nlon - olon) * 111_320 * math.cos(mid),
                      (nlat - olat) * 111_320)


def _below_location_floor(ds, old, new, changes):
    """True when a modification is location-only and the move is under the
    dataset's location_min_move_m noise floor (sub-parcel jitter: republish
    wobble, oscillating geocode exports, cartographic nudges). Such rows are
    not reported as modified at all; moves at or above the floor still
    publish, as do location changes riding with any field change."""
    if not ds.location_min_move_m:
        return False
    if any(c["field"] not in ("latitude", "longitude") for c in changes):
        return False
    d = _move_m(old, new)
    return d is not None and d < ds.location_min_move_m


# ---- diffs ----

def addr_sort_key(r):
    """Canonical row order: street A-Z, number numerically, unit, identity_key.

    Every list of address rows we present (added/removed/modified/baseline) is
    sorted with this key so output is deterministic across runs.
    """
    num = str(r.get("number") or "")
    m = re.match(r"\d+", num)
    return (r.get("street") or "", int(m.group()) if m else 0, num,
            r.get("unit") or "", r["identity_key"])


def _boundary(conn, old_id, new_id):
    """The rows that differ between the active sets at old_id and new_id.

    A row active at both snapshots is one span covering both and cannot be part
    of the diff, so only spans that end in [old_id, new_id) or start in
    (old_id, new_id] are read: proportional to the change, not to the city.
    Returns ({key: row} active at old only, {key: row} active at new only),
    equal to the two _active sets minus their shared rows.
    """
    cols = ", ".join(_FULL_COLS)
    ended = conn.execute(
        f"SELECT {cols} FROM addresses WHERE max_snapshot_id >= ? "
        "AND max_snapshot_id < ? AND min_snapshot_id <= ?",
        (old_id, new_id, old_id)).fetchall()
    started = conn.execute(
        f"SELECT {cols} FROM addresses WHERE min_snapshot_id + 0 > ? "   # idx_addr_start
        "AND min_snapshot_id + 0 <= ? AND max_snapshot_id >= ?",
        (old_id, new_id, new_id)).fetchall()
    return ({r["identity_key"]: dict(r) for r in ended},
            {r["identity_key"]: dict(r) for r in started})


def compute_diff(ds, old_id, new_id, comebacks=True):
    """Detailed diff: added / removed / modified (with per-row `changes`).

    Reads only the spans that end or start between the two snapshots
    (_boundary), which is what made the daily render cheap: comparing the full
    active sets cost ~6 s per pair on toronto, for every day of history.

    `comebacks` applies DESIGN.md §2 check 3 (_comebacks): an address judged by
    number, street and unit that leaves and returns was never retired.
    """
    conn = db.init_db(ds)
    old, new = _boundary(conn, old_id, new_id)

    added = sorted((new[k] for k in new.keys() - old.keys()), key=addr_sort_key)
    removed = sorted((old[k] for k in old.keys() - new.keys()), key=addr_sort_key)
    pairs = []
    if comebacks and (added or removed):
        added, removed, pairs = _comebacks(ds, conn, old_id, new_id, added, removed)
    conn.close()
    kw = field_kinds(ds)
    changed = [k for k in old.keys() & new.keys()
               if old[k]["payload_hash"] != new[k]["payload_hash"]]
    notes = _column_notes(ds, old_id, new_id, [(old[k], new[k]) for k in changed])
    columns = {n["field"] for n in notes}
    modified, improved = [], []
    for k in changed:
        _modification(ds, old[k], new[k], kw, modified, improved, columns)
    # the city's id changing is what a re-key is, not news about the address (§2: ids
    # are bookkeeping)
    key_field = getattr(ds, "key_field", "")
    pair_columns = columns | ({key_field} if key_field else set())
    for before, after in pairs:
        n_mod, n_imp = len(modified), len(improved)
        _modification(ds, before, after, kw, modified, improved, pair_columns)
        for m in modified[n_mod:] + improved[n_imp:]:
            m["comeback"] = True
    if comebacks:
        modified, improved = _value_comebacks(ds, new_id, modified, improved)
    modified.sort(key=addr_sort_key)
    improved.sort(key=addr_sort_key)
    if getattr(ds, "retired_values", None):
        removed, modified = _lifecycle_moves(ds, removed, modified)
    return {"added": added, "removed": removed, "modified": modified,
            "improved": improved, "dataset_notes": notes}


COLUMN_MIN_ROWS = 50   # = flags.FLAG_MIN_ROWS: a column change is a sweep's worth of rows


# ---- comebacks (DESIGN.md §2 check 3) ----

def _addr_key(r):
    """An address as a reader names it: number, street, unit, folded. None for a row
    with no number or street, which no return can be judged by."""
    num = " ".join(str(r.get("number") or "").split()).casefold()
    st = " ".join(str(r.get("street") or "").split()).casefold()
    if not num or not st:
        return None
    return (num, st, " ".join(str(r.get("unit") or "").split()).casefold())


_SPANS = {}


def _address_spans(ds, conn):
    """{address key: sorted [(min_snapshot_id, max_snapshot_id, identity_key)]} over
    the whole store, cached per store state (path, size, mtime)."""
    st = os.stat(ds.db_path)
    tag = (ds.db_path, st.st_size, st.st_mtime_ns)
    hit = _SPANS.get(ds.db_path)
    if hit and hit[0] == tag:
        return hit[1]
    spans = {}
    for r in conn.execute("SELECT identity_key, number, street, unit, min_snapshot_id, "
                          "max_snapshot_id FROM addresses"):
        a = _addr_key(dict(r))
        if a is not None:
            spans.setdefault(a, []).append((r["min_snapshot_id"], r["max_snapshot_id"],
                                            r["identity_key"]))
    for v in spans.values():
        v.sort()
    _SPANS[ds.db_path] = (tag, spans)
    return spans


def _present(spans, sid):
    return any(mn <= sid <= mx for mn, mx, _ in spans)


def _value_comebacks(ds, new_id, modified, improved):
    """Check 3 for values: a clear whose value comes back later was never a
    withdrawal, and a fill of a value the row had before the clear is the value
    coming back, not an improvement (brampton L6W1K5 cleared 2026-07-12, back
    07-20). The clear is erased; the return is erased when the value is the same
    and reads as news (old value before the clear -> new) when it is not."""
    wd = {m["identity_key"] for m in modified
          if any(c.get("kind") == WITHDRAWAL for c in m["changes"])}
    imp = {m["identity_key"] for m in improved}
    keys = sorted(wd | imp)
    if not keys:
        return modified, improved
    conn = db.init_db(ds)
    spans = {}
    for i in range(0, len(keys), 500):
        chunk = keys[i:i + 500]
        for r in conn.execute(
                "SELECT identity_key, min_snapshot_id, max_snapshot_id, props FROM addresses "
                f"WHERE identity_key IN ({','.join('?' * len(chunk))}) "
                "ORDER BY min_snapshot_id", chunk):
            spans.setdefault(r["identity_key"], []).append(
                (r["min_snapshot_id"], r["max_snapshot_id"], json.loads(r["props"] or "{}")))
    conn.close()

    def later_has(key, field):
        return any(mn > new_id and not _blank(p.get(field)) for mn, _, p in spans.get(key, []))

    def before_value(key, field):
        prior = [p.get(field) for mn, mx, p in spans.get(key, [])
                 if mx < new_id and not _blank(p.get(field))]
        return prior[-1] if prior else None

    news_back = {}
    out_imp = []
    for m in improved:
        keep = []
        for c in m["changes"]:
            was = before_value(m["identity_key"], c["field"])
            if was is None:
                keep.append(c)
            elif str(was) != str(c["new"]):
                news_back.setdefault(m["identity_key"], (m, []))[1].append(
                    dict(c, old=was, kind=NEWS, comeback=True))
        if keep:
            out_imp.append(dict(m, changes=keep) if len(keep) != len(m["changes"]) else m)
    out_mod = []
    for m in modified:
        ch = [c for c in m["changes"]
              if not (c.get("kind") == WITHDRAWAL and later_has(m["identity_key"], c["field"]))]
        imps = [c for c in m.get("improvements") or []
                if before_value(m["identity_key"], c["field"]) is None]
        back = news_back.pop(m["identity_key"], (None, []))[1]
        ch = ch + back
        if ch:
            out_mod.append(dict(m, changes=ch, improvements=imps))
    for m, back in news_back.values():
        out_mod.append(dict(m, changes=back, improvements=[]))
    return out_mod, out_imp


def _comebacks(ds, conn, old_id, new_id, added, removed):
    """Erase retirements that did not happen (DESIGN.md §2 check 3).

    Judged by the address, not the city's id (kingston hands old ids to different
    addresses), three shapes:

    - re-keyed: the address leaves under one key and arrives under another in the
      same diff. Neither is news; the pair is compared as one row (a moved point,
      a restyled full address).
    - left and came back later: the address is absent at new_id and present in a
      later snapshot. The removal is a blink (sdg, brampton) and is erased.
    - came back: an added row whose address was absent at old_id but present
      before it. Compared with the address's last row before the gap; barrie's
      Pending -> gone -> Current reads as a status change, no retirement between.

    Returns (added, removed, pairs): the rows left as real additions and removals,
    and (before, after) row pairs for compute_diff to compare as modifications.
    """
    spans = _address_spans(ds, conn)
    gone = {}
    for r in removed:
        a = _addr_key(r)
        if a is not None:
            gone.setdefault(a, []).append(r)
    pairs, keep_added = [], []
    for r in added:
        a = _addr_key(r)
        if a is None:
            keep_added.append(r)
            continue
        if gone.get(a):
            pairs.append((gone[a].pop(0), r))          # re-keyed in this diff
            continue
        sp = spans.get(a, [])
        if not _present(sp, old_id):
            before = [s for s in sp if s[1] < old_id]
            if before:
                mn, mx, key = max(before, key=lambda s: s[1])
                row = conn.execute(
                    f"SELECT {', '.join(_FULL_COLS)} FROM addresses "
                    "WHERE identity_key = ? AND min_snapshot_id = ?", (key, mn)).fetchone()
                if row is not None:
                    pairs.append((dict(row), r))      # came back
                    continue
        keep_added.append(r)
    paired = {id(b) for b, _ in pairs}
    keep_removed = []
    for r in removed:
        if id(r) in paired:
            continue
        a = _addr_key(r)
        sp = spans.get(a, []) if a is not None else []
        if a is not None and not _present(sp, new_id) and any(s[0] > new_id for s in sp):
            continue                                  # left, and comes back later
        keep_removed.append(r)
    return keep_added, keep_removed, pairs


def _has_value(conn, field, snapshot_id):
    """True when any row active at snapshot_id carries `field` (props drop nulls and
    blanks at import, so present means set)."""
    return conn.execute(
        "SELECT 1 FROM addresses WHERE min_snapshot_id <= ? AND max_snapshot_id >= ? "
        "AND json_extract(props, ?) IS NOT NULL LIMIT 1",
        (snapshot_id, snapshot_id, '$."' + field.replace('"', '""') + '"')).fetchone() is not None


def _column_notes(ds, old_id, new_id, pairs):
    """DESIGN.md §2's dataset-level checks: a prop gone from every row at once
    (windsor Ward and Zoning, 2026-11-26) or present on none before and filled now
    (a column the city started publishing, or a renamed one) is a fact about the
    dataset, not a change to any address. Returns [{field, kind}] with kind "gone" or
    "appeared"; compute_diff leaves those props out of every row's changes."""
    ignore = {k.lower() for k in ds.ignore_fields} | EDIT_METADATA_FIELDS
    cleared, filled = Counter(), Counter()
    for o, n in pairs:
        op = json.loads(o.get("props") or "{}")
        np_ = json.loads(n.get("props") or "{}")
        for k in set(op) | set(np_):
            if k.lower() in ignore:
                continue
            if not _blank(op.get(k)) and _blank(np_.get(k)):
                cleared[k] += 1
            elif _blank(op.get(k)) and not _blank(np_.get(k)):
                filled[k] += 1
    # A sparse prop's last few values going, or a first value arriving, stays a
    # per-address change (a business name cleared is news, §2): a column is a
    # column when a sweep's worth of rows moves with it.
    cleared = {k for k, n in cleared.items() if n >= COLUMN_MIN_ROWS}
    filled = {k for k, n in filled.items() if n >= COLUMN_MIN_ROWS}
    if not (cleared or filled):
        return []
    conn = db.init_db(ds)
    out = [{"field": f, "kind": "gone"} for f in sorted(cleared)
           if not _has_value(conn, f, new_id)]
    out += [{"field": f, "kind": "appeared"} for f in sorted(filled)
            if not _has_value(conn, f, old_id)]
    conn.close()
    # the canonical name a mapped column feeds, which is what a flag names
    # (lambton full_add -> full; flags.apply_holds holds the note with the flag)
    canon = {str(src).lower(): c for c, src in (ds.fields or {}).items() if src}
    for n in out:
        if n["field"].lower() in canon:
            n["canonical"] = canon[n["field"].lower()]
    return out


def _modification(ds, old, new, kw, modified, improved, columns=()):
    """Classify one changed row into `modified` and/or `improved`.

    `modified` rows carry their news and withdrawal changes in `changes`, plus any
    improvements in `improvements` (holds match on either set, flags.apply_holds);
    a row whose only changes are improvements goes to `improved` alone. The location
    floor reads the non-improvement changes, as it read every change before fills
    were kinds: a sub-floor nudge riding with a ward fill is still noise."""
    ch = field_changes(old, new, ds.ignore_fields, ds.fields, **kw)
    dropped = [c for c in ch if c["field"] in columns]
    if dropped:
        ch = [c for c in ch if c["field"] not in columns]
    if not ch:
        return
    imp = [c for c in ch if c.get("kind") == IMPROVEMENT]
    rest = [c for c in ch if c.get("kind") != IMPROVEMENT]
    if rest and _below_location_floor(ds, old, new, rest):
        rest = []
    if rest:
        m = dict(new)
        m["changes"] = rest
        m["improvements"] = imp
        if dropped:
            m["dropped"] = dropped   # column-level changes, for flags._hold_sets
        modified.append(m)
    if imp:
        m = dict(new)
        m["changes"] = imp
        improved.append(m)


def _lifecycle_moves(ds, removed, modified):
    """A feed that keeps retired rows (greater-sudbury: Active -> Retired, the row stays)
    would never show the retirement as a removal, and month totals would miss it. A
    status flip into one of ds.retired_values reads as a removal; the row keeps its
    `changes` and is marked `lifecycle`. A flip back out stays a status change (owner,
    2026-12-04: reversals are not new addresses)."""
    status = {f.lower() for f in (ds.classes or {}).get("status", [])}
    retired = {v.lower() for v in ds.retired_values}
    keep = []
    for m in modified:
        flips = [c for c in m["changes"] if c["field"].lower() in status]
        into = any(str(c["new"]).lower() in retired and str(c["old"]).lower() not in retired
                   for c in flips)
        if into:
            removed.append(dict(m, lifecycle="retired"))
        else:
            keep.append(m)
    if len(keep) == len(modified):
        return removed, modified
    return sorted(removed, key=addr_sort_key), keep


def compute_baseline(ds, snapshot_id):
    """First snapshot: every active row counts as added."""
    conn = db.init_db(ds)
    new = _active(conn, snapshot_id)
    conn.close()
    return {"added": sorted(new.values(), key=addr_sort_key), "removed": [], "modified": []}


# ---- history ----

def compute_histories(ds, keys, before_id):
    """For each identity_key, prior add/remove events at snapshots before `before_id`.

    Returns {key: [{date, kind}]} ordered by snapshot. Empty list => first appearance.
    """
    if not keys:
        return {}
    snaps = nonskipped(ds)
    order = [s["id"] for s in snaps]
    date_of = {s["id"]: snap_date(s) for s in snaps}

    conn = db.init_db(ds)
    placeholders = ",".join("?" * len(keys))
    rows = conn.execute(
        f"SELECT identity_key, min_snapshot_id, max_snapshot_id FROM addresses "
        f"WHERE identity_key IN ({placeholders})", tuple(keys)).fetchall()
    conn.close()

    ranges = {k: [] for k in keys}
    for r in rows:
        ranges[r["identity_key"]].append((r["min_snapshot_id"], r["max_snapshot_id"]))

    # Walk the timeline and emit an event only on a presence transition, so that a
    # modification (one span closing and another opening with no gap in coverage)
    # is NOT mistaken for a remove-then-add. "added" = coverage starts here;
    # "removed" = coverage ends here.
    hist = {}
    for k, rngs in ranges.items():
        events = []
        prev = False
        for sid in order:
            if sid >= before_id:
                break
            present = any(mn <= sid <= mx for mn, mx in rngs)
            if present and not prev:
                events.append({"date": date_of.get(sid, ""), "kind": "added"})
            elif not present and prev:
                events.append({"date": date_of.get(sid, ""), "kind": "removed"})
            prev = present
        hist[k] = events
    return hist


def later_improvements(ds, keys, from_id, columns=frozenset(), held=frozenset()):
    """For each identity_key, the improvements made to it from snapshot `from_id` on:
    {key: [{date, field}]} in snapshot order, read from consecutive spans of the key.

    DESIGN.md §2 shows an improvement back in time: the city published something that
    was already true, so the address's first appearance says "Ward filled in later,
    <date>" rather than the fill reading as news on the day it arrived.

    `columns` is {(date, prop)} of column-level events (compute_diff's dataset_notes):
    a column the city started publishing that day is not a fill of this address.

    `held` is {(date, identity_key)} a flag hold kept off that day's page: a fill held
    on its own day is not shown back in time either (peel-region 2026-10-24, the
    HOUSESTYLE fill ruled technical)."""
    if not keys:
        return {}
    date_of = {s["id"]: snap_date(s) for s in nonskipped(ds)}
    kw = field_kinds(ds)
    conn = db.init_db(ds)
    out = {}
    keys = list(keys)
    for i in range(0, len(keys), 500):
        chunk = keys[i:i + 500]
        rows = conn.execute(
            f"SELECT {', '.join(_FULL_COLS)}, min_snapshot_id FROM addresses "
            f"WHERE identity_key IN ({','.join('?' * len(chunk))}) "
            "AND max_snapshot_id >= ? ORDER BY identity_key, min_snapshot_id",
            (*chunk, from_id)).fetchall()
        prev, seen = None, set()
        for r in rows:
            r = dict(r)
            if prev is None or prev["identity_key"] != r["identity_key"]:
                seen = set()
            if prev is not None and prev["identity_key"] == r["identity_key"]:
                for c in field_changes(prev, r, ds.ignore_fields, ds.fields, **kw):
                    date = date_of.get(r["min_snapshot_id"], "")
                    if c.get("kind") == IMPROVEMENT and (date, c["field"]) not in columns \
                            and (date, r["identity_key"]) not in held \
                            and c["field"] not in seen:     # a value coming back is no fill
                        out.setdefault(r["identity_key"], []).append(
                            {"date": date, "field": c.get("display_field") or c["field"]})
            seen |= {k for k, v in json.loads(r.get("props") or "{}").items() if not _blank(v)}
            prev = r
    conn.close()
    return out


def bases_active(ds, pairs, snapshot_id):
    """Subset of (number, street) base pairs with an active unit-less row at
    snapshot_id. Used by the report layer to tell a subdivision (base address
    retired) from an infill (base address remains) when suffixed or unit
    siblings appear."""
    if not pairs:
        return set()
    conn = db.init_db(ds)
    out = set()
    for number, street in pairs:
        row = conn.execute(
            "SELECT 1 FROM addresses WHERE number = ? AND street IS ? "
            "AND (unit IS NULL OR unit = '') "
            "AND min_snapshot_id <= ? AND max_snapshot_id >= ? LIMIT 1",
            (number, street, snapshot_id, snapshot_id)).fetchone()
        if row:
            out.add((number, street))
    conn.close()
    return out


# ---- new streets ----

def new_streets_by_snapshot(ds):
    """{snapshot_id: [{street, count}]} of streets debuting at each snapshot.

    A street "debuts" at the earliest non-skipped snapshot in which any address
    on it appears; `count` is how many addresses it debuts with. The baseline
    snapshot is excluded (every street is "new" on first import). Lists are
    ordered by count desc, then street asc.
    """
    snaps = nonskipped(ds)
    if len(snaps) < 2:
        return {}
    baseline_id = snaps[0]["id"]

    conn = db.init_db(ds)
    rows = conn.execute("""
        WITH first_seen AS (
            SELECT street, MIN(min_snapshot_id) AS first_sid
            FROM addresses
            WHERE street IS NOT NULL AND street != ''
            GROUP BY street
        )
        SELECT f.street AS street, f.first_sid AS sid, COUNT(*) AS count
        FROM first_seen f
        JOIN addresses a ON a.street = f.street AND a.min_snapshot_id = f.first_sid
        GROUP BY f.street, f.first_sid
        ORDER BY count DESC, street ASC
    """).fetchall()
    conn.close()

    out = {}
    for r in rows:
        if r["sid"] == baseline_id:
            continue
        out.setdefault(r["sid"], []).append({"street": r["street"], "count": r["count"]})
    return out


# ---- console summary (CLI) ----

def report_latest(ds):
    snaps = nonskipped(ds)
    if len(snaps) < 2:
        print(f"  only {len(snaps)} snapshot(s) — need 2 to diff")
        return None
    old, new = snaps[-2], snaps[-1]
    d = compute_diff(ds, old["id"], new["id"])
    print(f"  diff {old['id']}->{new['id']}: "
          f"+{len(d['added']):,} added, -{len(d['removed']):,} removed, "
          f"~{len(d['modified']):,} modified")
    return d


# ---- change kinds, for presentation ----

def split_kinds(d):
    """A held diff split by DESIGN.md §2's buckets, for pages and articles.

    `modified` keeps the rows with news, carrying only their news changes; their
    withdrawals and every withdrawal-only row go to `withdrawn` (a value the city
    stopped publishing while the address stays). `improved` passes through. Run it
    after flags.apply_holds, which matches on the unsplit rows."""
    modified, withdrawn = [], []
    for m in d["modified"]:
        news = [c for c in m["changes"] if c.get("kind", NEWS) != WITHDRAWAL]
        gone = [c for c in m["changes"] if c.get("kind") == WITHDRAWAL]
        if news:
            modified.append(dict(m, changes=news) if gone else m)
        if gone:
            withdrawn.append(dict(m, changes=gone))
    out = dict(d)
    out["modified"] = modified
    out["withdrawn"] = withdrawn
    out.setdefault("improved", [])
    return out


def quiet_lines(rows, verb):
    """[{field, count, text}] per field over improvement or withdrawal rows: one
    line each on the day's page ("POSTAL_CODE filled in for 212 addresses")."""
    by = {}
    for m in rows:
        for c in m["changes"]:
            by.setdefault(c.get("display_field") or c["field"], set()).add(m["identity_key"])
    out = []
    for f, keys in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        n = len(keys)
        out.append({"field": f, "count": n,
                    "text": f"{f} {verb} for {n:,} address{'es' if n != 1 else ''}"})
    return out
