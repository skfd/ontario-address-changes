"""Diff two snapshots of a dataset's SCD-2 store into added / removed / modified.

Provides both a one-line console summary (report_latest) and the detailed,
field-level diff + per-identity history that the HTML reports consume.
"""

import json
import math
import re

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


def field_changes(old, new, ignore=(), field_map=None, fill_fields=(), area=()):
    """List of {field, old, new, display_field} between two row dicts.

    `ignore` is a set of source prop names (case-insensitive) whose changes are
    not counted — used to silence per-dataset noise fields (see Dataset.ignore_fields).
    Edit-metadata props (EDIT_METADATA_FIELDS) are always ignored.

    `field_map` is the dataset's canonical->source mapping (Dataset.fields). The
    canonical columns are copies of mapped source props, so when a canonical field
    changed, the matching source-prop change is dropped as a duplicate echo.

    `fill_fields` (class_fields) are source props whose blank -> value change is a
    fill, not a change: a publisher joins a ward or a place name onto a new street's
    points days or weeks after creating them (kingston, flag 2026-09-13), and the
    address itself did not move. Value -> other value and value -> blank still count,
    except that in `area` (area_fields) a value -> blank on a row with no other change
    is not a change either.
    """
    ignore ={k.lower() for k in ignore} | EDIT_METADATA_FIELDS
    fill = {k.lower() for k in fill_fields}
    area = {k.lower() for k in area}
    out, clears = [], []
    changed_canon = set()
    for f in ("number", "street", "unit", "full", "latitude", "longitude"):
        if (old.get(f) if old.get(f) != "" else None) != (new.get(f) if new.get(f) != "" else None):
            out.append({"field": f, "old": old.get(f), "new": new.get(f),
                        "display_field": _CANONICAL_DISPLAY.get(f, f)})
            changed_canon.add(f)
    echoes = {src.lower() for canon, src in (field_map or {}).items()
              if src and canon in changed_canon}
    oldp = json.loads(old.get("props") or "{}")
    newp = json.loads(new.get("props") or "{}")
    for k in sorted(set(oldp) | set(newp)):
        if k.lower() in ignore or k.lower() in echoes:
            continue
        if oldp.get(k) != newp.get(k):
            if k.lower() in fill and _blank(oldp.get(k)) and not _blank(newp.get(k)):
                continue
            ch = {"field": k, "old": oldp.get(k), "new": newp.get(k), "display_field": k}
            if k.lower() in area and _blank(newp.get(k)):
                clears.append(ch)
                continue
            out.append(ch)
    if out and clears:
        out = sorted(out + clears, key=lambda c: (c["field"] not in _CANON_ORDER,
                                                  _CANON_ORDER.get(c["field"], 0), c["field"]))
    return out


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


def compute_diff(ds, old_id, new_id):
    """Detailed diff: added / removed / modified (with per-row `changes`).

    Reads only the spans that end or start between the two snapshots
    (_boundary), which is what made the daily render cheap: comparing the full
    active sets cost ~6 s per pair on toronto, for every day of history.
    """
    conn = db.init_db(ds)
    old, new = _boundary(conn, old_id, new_id)
    conn.close()

    added = sorted((new[k] for k in new.keys() - old.keys()), key=addr_sort_key)
    removed = sorted((old[k] for k in old.keys() - new.keys()), key=addr_sort_key)
    modified = []
    for k in old.keys() & new.keys():
        if old[k]["payload_hash"] != new[k]["payload_hash"]:
            ch = field_changes(old[k], new[k], ds.ignore_fields, ds.fields,
                               class_fields(ds), area_fields(ds))
            if ch and not _below_location_floor(ds, old[k], new[k], ch):
                m = dict(new[k])
                m["changes"] = ch
                modified.append(m)
    modified.sort(key=addr_sort_key)
    if getattr(ds, "retired_values", None):
        removed, modified = _lifecycle_moves(ds, removed, modified)
    return {"added": added, "removed": removed, "modified": modified}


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
