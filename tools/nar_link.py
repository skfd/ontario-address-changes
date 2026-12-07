"""Attach the NAR's buildings to our points and write the back-office report (DESIGN.md §7).

    python tools/nar_link.py [--data-dir DIR] [--logs-dir DIR] [--polygons GEOJSON]

Rebuilds table `unit_link` in data/nar/nar.db for every NAR release in the store, against
the current active rows of every city store (rules in src/nar.py), then writes
logs/nar-units.md and logs/nar-units.json. Run it after tools/nar_import.py loads a
release, and after a city store is re-keyed or re-baselined. Reads city stores read-only.

unit_link: one row per (release, store, NAR location) that attaches to a point.
  vintage       the release, e.g. 202606
  slug          the city store
  loc_guid      the NAR building (LOC_GUID)
  identity_key  the store row it hangs on
  tier          exact / bag / name / letter (src/nar.match_civics)
  distance_m    NAR building point to our point, metres (NULL without coordinates)
  nar_units     NAR unit rows at the building
  shown         1: NAR units show here; 0: a store covering the municipality lists units
                at this civic, so the NAR's are only counted
  municipality  LIO short name

Stores with `nar_units = false` (parcel layers) get no links but count for precedence.
The per-release quiet line (DESIGN.md §2 buckets) is computed for the report only; the
public line and the improvement/withdrawal display belong to the design-recalc work.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sqlite3
import sys
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import nar, registry  # noqa: E402

COVER_SHARE = 0.05   # a store "covers" a municipality holding >= 5% of the NAR's buildings there

LINK_SCHEMA = """
CREATE TABLE IF NOT EXISTS unit_link (
    vintage       TEXT NOT NULL,
    slug          TEXT NOT NULL,
    loc_guid      TEXT NOT NULL,
    identity_key  TEXT NOT NULL,
    tier          TEXT NOT NULL,
    distance_m    REAL,
    nar_units     INTEGER NOT NULL,
    shown         INTEGER NOT NULL,
    municipality  TEXT,
    PRIMARY KEY (vintage, slug, loc_guid, identity_key)
);
CREATE INDEX IF NOT EXISTS idx_link_slug ON unit_link(slug, vintage);
CREATE INDEX IF NOT EXISTS idx_link_key ON unit_link(slug, identity_key);
CREATE TABLE IF NOT EXISTS link_runs (
    vintage              TEXT NOT NULL,
    slug                 TEXT NOT NULL,
    store_snapshot_id    INTEGER,
    store_snapshot_date  TEXT,
    built_at             TEXT NOT NULL,
    links                INTEGER NOT NULL,
    PRIMARY KEY (vintage, slug)
);
"""


# --------------------------------------------------------------------------- loading


def municipalities(polygons):
    sys.path.insert(0, os.path.join(ROOT, "priorart"))
    import muni  # priorart/muni.py: LIO polygons + name resolution
    if not os.path.exists(polygons):
        raise SystemExit(f"no municipal polygons at {polygons} (priorart/measure.py fetches them)")
    return muni.Municipalities(polygons)


def load_nar_release(conn, sid, munis):
    """-> ({municipality: {civic key: [NarLoc]}}, {municipality: (buildings, unit rows)})."""
    resolved = {}
    out = collections.defaultdict(lambda: collections.defaultdict(dict))
    for addr_guid, unit, lat, lon, props in conn.execute(
            "SELECT identity_key, unit, latitude, longitude, props FROM addresses "
            "WHERE min_snapshot_id <= ? AND max_snapshot_id >= ?", (sid, sid)):
        p = json.loads(props)
        csd = (p.get("CSD_ENG_NAME"), p.get("CSD_TYPE_ENG_CODE"))
        if csd not in resolved:
            resolved[csd] = munis.resolve(*csd) if csd[0] else None
        m = resolved[csd]
        if m is None:
            continue
        key = nar.nar_key(m, p.get("CIVIC_NO"), p.get("CIVIC_NO_SUFFIX"), p.get("OFFICIAL_STREET_NAME"),
                          p.get("OFFICIAL_STREET_TYPE"), p.get("OFFICIAL_STREET_DIR"))
        g = p["LOC_GUID"]
        locs = out[m][key]
        loc = locs.get(g)
        if loc is None:
            loc = locs[g] = nar.NarLoc(g, lat, lon)
        u = nar.norm_unit(unit)
        if u:
            loc.units[addr_guid] = u
        else:
            loc.base += 1
    result, counts = {}, {}
    for m, civics in out.items():
        result[m] = {k: list(v.values()) for k, v in civics.items()}
        counts[m] = (sum(len(v) for v in civics.values()),
                     sum(len(l.units) for v in civics.values() for l in v.values()))
    return result, counts


def load_store(path, munis, street_props=None):
    """-> (snapshot id, date, {municipality: {civic key: [OurRow]}}, {municipality: rows}).
    street_props: (name, type, direction) props to rebuild a bare-name street from."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    snap = con.execute("SELECT id, downloaded FROM snapshots WHERE coalesce(skipped, 0) = 0 "
                       "ORDER BY id DESC LIMIT 1").fetchone()
    if not snap:
        con.close()
        return None
    sid, sdate = snap
    rows = con.execute(
        "SELECT identity_key, number, street, unit, longitude, latitude, "
        "instr(coalesce(props, ''), ': \"Structure') > 0, "
        + ("props" if street_props else "NULL") + " FROM addresses "
        "WHERE min_snapshot_id <= ? AND max_snapshot_id >= ?", (sid, sid)).fetchall()
    con.close()
    names = munis.assign([r[4] if r[4] is not None else float("nan") for r in rows],
                         [r[5] if r[5] is not None else float("nan") for r in rows])
    civics = collections.defaultdict(lambda: collections.defaultdict(list))
    per_muni = collections.Counter()
    for (key, number, street, unit, lon, lat, structure, props), m in zip(rows, names):
        if m is None or not number:
            continue
        if street_props and props:
            p = json.loads(props)
            street = " ".join(str(p[k]) for k in street_props if p.get(k)) or street
        per_muni[m] += 1
        civics[m][nar.our_key(m, number, street)].append(
            nar.OurRow(key, nar.norm_unit(unit), lat, lon, bool(structure)))
    return sid, sdate, {m: dict(c) for m, c in civics.items()}, per_muni


# --------------------------------------------------------------------------- build


def build(data_dir, logs_dir, polygons):
    t0 = time.time()
    munis = municipalities(polygons)
    nar_path = os.path.join(data_dir, "nar", "nar.db")
    if not os.path.exists(nar_path):
        raise SystemExit(f"no NAR store at {nar_path}: run tools/nar_import.py first")
    conn = sqlite3.connect(nar_path)
    conn.executescript(LINK_SCHEMA)
    releases = [(sid, fn[:-4]) for sid, fn in conn.execute(
        "SELECT id, filename FROM snapshots WHERE coalesce(skipped, 0) = 0 ORDER BY id")]

    datasets = registry.load_all()
    stores, meta = {}, {}
    for ds in datasets:
        path = os.path.join(data_dir, ds.slug, f"{ds.slug}.db")
        if not os.path.exists(path):
            continue
        got = load_store(path, munis, nar.STREET_FROM_PROPS.get(ds.slug))
        if got is None:
            continue
        sid, sdate, civics, per_muni = got
        stores[ds.slug] = civics
        meta[ds.slug] = {"snapshot_id": sid, "snapshot_date": sdate, "point_layer": ds.nar_units,
                         "rows_by_muni": per_muni, "publish_reports": ds.publish_reports}
    link_slugs = {s for s in stores if meta[s]["point_layer"]}
    print(f"{len(stores)} stores loaded ({len(link_slugs)} point layers), {time.time() - t0:.0f} s")

    by_muni = collections.defaultdict(dict)
    for slug, civics in stores.items():
        for m, c in civics.items():
            by_muni[m][slug] = c

    report = {"built_at": datetime.now().isoformat(timespec="seconds"), "releases": [], "stores": {}}
    prev_units = None      # loc_guid -> frozenset(unit ADDR_GUIDs), previous release
    prev_shown = None      # slug -> {loc_guid}, previous release's shown links
    for sid, vintage in releases:
        t1 = time.time()
        nar_rel, counts = load_nar_release(conn, sid, munis)
        links = []
        for m in sorted(set(nar_rel) & set(by_muni)):
            got, _ = nar.link_municipality(nar_rel[m], by_muni[m], link_slugs)
            for l in got:
                l["municipality"] = m
            links.extend(got)
        conn.execute("DELETE FROM unit_link WHERE vintage = ?", (vintage,))
        conn.execute("DELETE FROM link_runs WHERE vintage = ?", (vintage,))
        conn.executemany(
            "INSERT OR REPLACE INTO unit_link (vintage, slug, loc_guid, identity_key, tier, distance_m, "
            "nar_units, shown, municipality) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ((vintage, l["slug"], l["loc_guid"], l["identity_key"], l["tier"], l["distance_m"],
              l["nar_units"], l["shown"], l["municipality"]) for l in links))
        per_slug = collections.Counter(l["slug"] for l in links)
        now = datetime.now().isoformat(timespec="seconds")
        conn.executemany("INSERT INTO link_runs VALUES (?, ?, ?, ?, ?, ?)",
                         ((vintage, s, meta[s]["snapshot_id"], meta[s]["snapshot_date"], now, per_slug[s])
                          for s in sorted(link_slugs)))
        conn.commit()

        cur_units = {l.loc_guid: frozenset(l.units) for civics in nar_rel.values()
                     for locs in civics.values() for l in locs}
        rel = summarise(vintage, links, counts, meta, link_slugs, cur_units, prev_units, prev_shown)
        report["releases"].append(rel)
        prev_units = cur_units
        prev_shown = collections.defaultdict(set)
        for l in links:
            if l["shown"]:
                prev_shown[l["slug"]].add(l["loc_guid"])
        print(f"{vintage}: {len(links):,} links ({time.time() - t1:.0f} s)")
        del nar_rel
    conn.close()
    for s, mt in meta.items():
        report["stores"][s] = {k: v for k, v in mt.items() if k != "rows_by_muni"}
    write_report(report, logs_dir)
    print(f"done in {time.time() - t0:.0f} s")
    return report


def summarise(vintage, links, counts, meta, link_slugs, cur_units, prev_units, prev_shown):
    """Per-store numbers for one release."""
    by_slug = collections.defaultdict(list)
    for l in links:
        by_slug[l["slug"]].append(l)
    out = {"vintage": vintage, "stores": {}}
    seen = set()
    total_gained = 0
    for slug in sorted(meta):
        rows_by_muni = meta[slug]["rows_by_muni"]
        covered = sorted(m for m, n in rows_by_muni.items()
                         if m in counts and counts[m][0] and n >= COVER_SHARE * counts[m][0])
        nar_units = sum(counts[m][1] for m in covered)
        nar_bldgs = sum(counts[m][0] for m in covered)
        rec = {"municipalities": covered, "nar_buildings": nar_bldgs, "nar_unit_rows": nar_units,
               "point_layer": slug in link_slugs}
        if slug in link_slugs:
            ls = by_slug.get(slug, [])
            inside = [l for l in ls if l["municipality"] in set(covered)]
            attached = sum(l["nar_units"] for l in inside)
            rec.update({
                "buildings_linked": len({l["loc_guid"] for l in inside}),
                "building_rate": round(len({l["loc_guid"] for l in inside}) / nar_bldgs, 4) if nar_bldgs else None,
                "unit_rows_attached": attached,
                "unit_rate": round(attached / nar_units, 4) if nar_units else None,
                "units_gained": sum(l["nar_units"] for l in ls if l["shown"]),
                "units_counted_only": sum(l["nar_units"] for l in ls if not l["shown"]),
                "buildings_gaining": len({l["loc_guid"] for l in ls if l["shown"] and l["nar_units"]}),
                "tiers": dict(collections.Counter(l["tier"] for l in ls)),
            })
            for l in ls:
                if l["shown"] and l["loc_guid"] not in seen:
                    seen.add(l["loc_guid"])
                    total_gained += l["nar_units"]
            if prev_units is not None:
                q = {"improvement": 0, "withdrawal": 0, "reorganisation": 0, "buildings_improved": 0,
                     "improvement_new_buildings": 0, "new_buildings": 0}
                shown_now = {l["loc_guid"] for l in ls if l["shown"]}
                for g in shown_now:
                    b = nar.quiet_line(prev_units.get(g, frozenset()), cur_units.get(g, frozenset()))
                    if g not in prev_units:          # a building new in the NAR this release
                        if b["improvement"]:
                            q["improvement_new_buildings"] += b["improvement"]
                            q["new_buildings"] += 1
                        continue
                    for k, v in b.items():
                        q[k] += v
                    if b["improvement"]:
                        q["buildings_improved"] += 1
                for g in prev_shown.get(slug, set()) - shown_now:
                    if g not in cur_units:              # the building left the NAR
                        q["withdrawal"] += len(prev_units.get(g, ()))
                rec["quiet_line"] = q
        out["stores"][slug] = rec
    out["units_gained_distinct"] = total_gained
    return out


# --------------------------------------------------------------------------- report


def _pct(x):
    return "" if x is None else f"{x:.1%}"


def write_report(report, logs_dir):
    os.makedirs(logs_dir, exist_ok=True)
    with open(os.path.join(logs_dir, "nar-units.json"), "w", newline="\n", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    rels = report["releases"]
    latest = rels[-1]
    L = [f"# NAR units on our points — back-office ({report['built_at']})", "",
         "Built by `tools/nar_link.py` (DESIGN.md §7). Back-office only: nothing here reaches the site.",
         "Units **gained** show on our point; **counted only** sit at a civic where a store covering",
         "the municipality lists units itself. Match rate: the NAR's unit rows in the municipalities",
         "the store covers that attach to one of its points.", "",
         f"## Latest release: {latest['vintage']}", "",
         f"Distinct units gained across all stores (overlapping stores counted once): "
         f"**{latest['units_gained_distinct']:,}**.", "",
         "| store | NAR unit rows | match rate | buildings linked | units gained | counted only | buildings gaining | store snapshot |",
         "|---|---|---|---|---|---|---|---|"]
    stores = report["stores"]
    skipped = []
    rows = sorted(latest["stores"].items(), key=lambda kv: -(kv[1].get("units_gained") or 0))
    for slug, r in rows:
        if not r["point_layer"]:
            skipped.append(slug)
            continue
        if not r["nar_unit_rows"] and not r.get("units_gained"):
            continue
        L.append(f"| {slug} | {r['nar_unit_rows']:,} | {_pct(r.get('unit_rate'))} | "
                 f"{r.get('buildings_linked', 0):,} ({_pct(r.get('building_rate'))}) | "
                 f"{r.get('units_gained', 0):,} | {r.get('units_counted_only', 0):,} | "
                 f"{r.get('buildings_gaining', 0):,} | {stores[slug]['snapshot_id']}, "
                 f"{(stores[slug]['snapshot_date'] or '')[:10]} |")
    L += ["", f"Parcel layers, no links (`nar_units = false`): {', '.join(sorted(skipped)) or 'none'}.", ""]
    for rel in rels[1:]:
        L += [f"## Quiet line, {rels[rels.index(rel) - 1]['vintage']} → {rel['vintage']}", "",
              "At buildings where NAR units show. All improvements, withdrawals or reorganisations",
              "(a removal and an addition at one building: a relabel) under DESIGN.md §2; never news.",
              "Units of a building new in the NAR attach to the city's own \"new\" event, if any.", "",
              "| store | units listed at standing buildings | buildings | units at buildings new in the NAR | new buildings | no longer listed (withdrawal) | relabelled |",
              "|---|---|---|---|---|---|---|"]
        for slug, r in sorted(rel["stores"].items(), key=lambda kv: -((kv[1].get("quiet_line") or {}).get("improvement", 0))):
            q = r.get("quiet_line")
            if not q or not any(q.values()):
                continue
            L.append(f"| {slug} | {q['improvement']:,} | {q['buildings_improved']:,} | "
                     f"{q['improvement_new_buildings']:,} | {q['new_buildings']:,} | "
                     f"{q['withdrawal']:,} | {q['reorganisation']:,} |")
        L.append("")
    with open(os.path.join(logs_dir, "nar-units.md"), "w", newline="\n", encoding="utf-8") as fh:
        fh.write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--logs-dir", default=os.path.join(ROOT, "logs"))
    ap.add_argument("--polygons", default=os.path.join(ROOT, "priorart", "cache",
                                                       "lio_municipal_lower_single.geojson"))
    args = ap.parse_args(argv)
    build(args.data_dir, args.logs_dir, args.polygons)


if __name__ == "__main__":
    main()
