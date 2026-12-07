"""Load NAR release zips into the NAR tier store, data/nar/nar.db (DESIGN.md §7).

    python tools/nar_import.py <release.zip> [<release.zip> ...] [--data-dir DIR]

One snapshot per release, oldest first; a release already imported is skipped and an
older release than the newest imported is refused (the store is SCD-2: rebuild it from
scratch to insert history). Same schema as a city store (src/db.init_db):

  identity_key  ADDR_GUID
  number        CIVIC_NO + CIVIC_NO_SUFFIX
  street        OFFICIAL_STREET_NAME TYPE DIR
  unit          APT_NO_LABEL
  full          "<number> <street>[ unit <unit>]"
  lat/lon       BG_LATITUDE / BG_LONGITUDE from the Location files (the building point)
  props         LOC_GUID, CSD and street parts, mailing address, BU_USE ... (blanks dropped)

The blockface point (BF_REPPOINT_*, from 202606) and the projected BG_X/BG_Y are left out:
the first would modify every row the release it appears, the second repeats lat/lon. The
release zip itself is the full record. Ontario only (province code 35).

The snapshot's `downloaded` is the release month (YYYY-MM-01), its filename the release
(e.g. "202606.zip"), whatever the zip was called ("2026-06.zip" -> 202606).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import time
import zipfile
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402

csv.field_size_limit(1 << 24)

ADDR_RE = re.compile(r"(^|/)address_35_part_\d+\.csv$", re.IGNORECASE)
LOC_RE = re.compile(r"(^|/)location_35_part_\d+\.csv$", re.IGNORECASE)
# Old releases spell one column MAIL_STEET_DIR, and 202412 calls the building point
# REPPOINT_* (the same point as later releases' BG_*: 4 cm apart, median, on 20k Toronto
# buildings against 202606).
RENAME = {"MAIL_STEET_DIR": "MAIL_STREET_DIR", "REPPOINT_LATITUDE": "BG_LATITUDE",
          "REPPOINT_LONGITUDE": "BG_LONGITUDE"}
PROP_COLS = ["LOC_GUID", "CIVIC_NO", "CIVIC_NO_SUFFIX", "OFFICIAL_STREET_NAME",
             "OFFICIAL_STREET_TYPE", "OFFICIAL_STREET_DIR", "CSD_ENG_NAME", "CSD_FRE_NAME",
             "CSD_TYPE_ENG_CODE", "MAIL_STREET_NAME", "MAIL_STREET_TYPE", "MAIL_STREET_DIR",
             "MAIL_MUN_NAME", "MAIL_PROV_ABVN", "MAIL_POSTAL_CODE", "BG_DLS_LSD", "BG_DLS_QTR",
             "BG_DLS_SCTN", "BG_DLS_TWNSHP", "BG_DLS_RNG", "BG_DLS_MRD", "BU_N_CIVIC_ADD",
             "BU_USE"]
# FED_CODE / ER_CODE (federal ridings, economic regions) are left out: bookkeeping, and the
# 2023 federal redistribution would rewrite them on most rows in one release.
LOC_PROPS = ["CSD_CODE"]
COLS = db._STAGING_COLS


def store(data_dir):
    d = os.path.join(data_dir, "nar")
    return SimpleNamespace(slug="nar", data_dir=d, db_path=os.path.join(d, "nar.db"))


def vintage_of(path):
    """'202606.zip' -> '202606'; '2026-06.zip' -> '202606'; '2023.zip' -> '2023'."""
    stem = os.path.splitext(os.path.basename(path))[0]
    v = re.sub(r"\D", "", stem)
    if len(v) not in (4, 6):
        raise ValueError(f"cannot read a release from {path!r}")
    return v


def _rows(zf, member):
    with zf.open(member) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        reader = csv.reader(text)
        header = [RENAME.get(h.strip(), h.strip()) for h in next(reader)]
        for row in reader:
            yield dict(zip(header, row))


def _f(s):
    try:
        return float(s) if s not in (None, "") else None
    except ValueError:
        return None


def payload_hash(rec):
    basis = "|".join([
        rec["number"] or "", rec["street"] or "", rec["unit"] or "", rec["full"] or "",
        # 5 dp (~1 m), as the city stores hash: releases re-round the same point by centimetres
        "" if rec["longitude"] is None else f"{rec['longitude']:.5f}",
        "" if rec["latitude"] is None else f"{rec['latitude']:.5f}",
        rec["props"],
    ])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()


def records(zip_path):
    """Yield canonical records for every Ontario address in a release zip."""
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        addr = sorted(n for n in names if ADDR_RE.search(n))
        locs = sorted(n for n in names if LOC_RE.search(n))
        if not addr or not locs:
            raise ValueError(f"{zip_path}: no Ontario Address/Location parts")
        loc = {}
        for m in locs:
            for r in _rows(zf, m):
                extra = {k: r[k] for k in LOC_PROPS if r.get(k)}
                loc[r["LOC_GUID"]] = (_f(r.get("BG_LATITUDE")), _f(r.get("BG_LONGITUDE")), extra)
        print(f"  {len(loc):,} locations")
        for m in addr:
            for r in _rows(zf, m):
                number = (r.get("CIVIC_NO") or "") + (r.get("CIVIC_NO_SUFFIX") or "")
                street = " ".join(x for x in (r.get("OFFICIAL_STREET_NAME"), r.get("OFFICIAL_STREET_TYPE"),
                                              r.get("OFFICIAL_STREET_DIR")) if x)
                unit = r.get("APT_NO_LABEL") or None
                full = f"{number} {street}".strip() + (f" unit {unit}" if unit else "")
                lat, lon, extra = loc.get(r["LOC_GUID"], (None, None, {}))
                props = {k: r[k] for k in PROP_COLS if r.get(k)}
                props.update(extra)
                rec = {"identity_key": r["ADDR_GUID"], "number": number or None,
                       "street": street or None, "unit": unit, "full": full or None,
                       "longitude": lon, "latitude": lat,
                       "props": json.dumps(props, sort_keys=True, ensure_ascii=False)}
                rec["payload_hash"] = payload_hash(rec)
                yield rec


def import_release(zip_path, data_dir):
    """Write one release as a snapshot (SCD-2, the same delta logic as db.import_snapshot)."""
    ds = store(data_dir)
    v = vintage_of(zip_path)
    filename = f"{v}.zip"
    conn = db.init_db(ds)
    # 6M rows keyed on random GUIDs: SQLite's default 2 MB page cache turns every index
    # insert into disk I/O (the first try wrote 4.5 GB of WAL in 10 min without finishing).
    conn.execute("PRAGMA cache_size = -8000000")      # 8 GB
    conn.execute("PRAGMA temp_store = MEMORY")
    if conn.execute("SELECT 1 FROM snapshots WHERE filename = ?", (filename,)).fetchone():
        print(f"{v}: already imported")
        conn.close()
        return None
    last = conn.execute("SELECT filename FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()
    if last and last["filename"] > filename:
        conn.close()
        raise SystemExit(f"{v} is older than the newest release in the store ({last['filename']}); "
                         "rebuild the store from the oldest release to insert history")
    t0 = time.time()
    print(f"{v}: reading {zip_path}")
    best = {}
    for rec in records(zip_path):
        best[rec["identity_key"]] = rec
    recs = sorted(best.values(), key=lambda r: r["identity_key"])   # inserts in key order
    print(f"  {len(recs):,} addresses ({time.time() - t0:.0f} s)")
    content = hashlib.sha1()
    for line in sorted(f"{r['identity_key']}|{r['payload_hash']}" for r in recs):
        content.update(line.encode("utf-8"))
        content.update(b"\n")
    month = f"{v[:4]}-{v[4:6] or '01'}-01T00:00:00"
    prev = db._last_snapshot(conn)
    cur = conn.execute(
        "INSERT INTO snapshots (downloaded, row_count, filename, content_hash) VALUES (?, ?, ?, ?)",
        (month, len(recs), filename, content.hexdigest()))
    curr_id = cur.lastrowid
    conn.execute("DROP TABLE IF EXISTS staging")
    conn.execute(f"CREATE TEMPORARY TABLE staging ({', '.join(COLS)})")
    conn.executemany(f"INSERT INTO staging ({', '.join(COLS)}) VALUES ({', '.join('?' * len(COLS))})",
                     (tuple(r[c] for c in COLS) for r in recs))
    conn.execute("CREATE INDEX idx_staging_key ON staging(identity_key)")
    cols = ", ".join(COLS)
    if prev is None:
        conn.execute(f"INSERT INTO addresses (min_snapshot_id, max_snapshot_id, {cols}) "
                     f"SELECT ?, ?, {cols} FROM staging ORDER BY identity_key", (curr_id, curr_id))
        kept = 0
    else:
        kept = conn.execute("""
            UPDATE addresses SET max_snapshot_id = ?
            WHERE max_snapshot_id = ? AND EXISTS (
                SELECT 1 FROM staging s
                WHERE s.identity_key = addresses.identity_key AND s.payload_hash = addresses.payload_hash)
        """, (curr_id, prev["id"])).rowcount
        conn.execute(f"""
            INSERT INTO addresses (min_snapshot_id, max_snapshot_id, {cols})
            SELECT ?, ?, {cols} FROM staging s
            WHERE s.identity_key NOT IN (SELECT identity_key FROM addresses WHERE max_snapshot_id = ?)
            ORDER BY s.identity_key
        """, (curr_id, curr_id, curr_id))
    conn.execute("DROP TABLE staging")
    conn.commit()
    conn.close()
    print(f"  snapshot {curr_id} ({v}): {len(recs):,} rows, {kept:,} unchanged, "
          f"{len(recs) - kept:,} new or modified ({time.time() - t0:.0f} s)")
    return curr_id


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("zips", nargs="+")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"),
                    help="the stores folder (default: this checkout's data/)")
    args = ap.parse_args(argv)
    for z in sorted(args.zips, key=vintage_of):
        import_release(z, args.data_dir)


if __name__ == "__main__":
    main()
