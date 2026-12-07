"""Attach NAR unit rows to our municipal address points (prototype, read-only).

    python prototype-nar/units/units.py extract --nar-dir <prototype-nar/data> --vintage 202606 --vintage 202507 toronto kitchener ...
    python prototype-nar/units/units.py match --data-dir <repo>/data --vintage 202606 --prev 202507 toronto kitchener ...

`extract` streams the NAR Ontario CSVs once per vintage and writes, per slug, the rows of
the census subdivisions that slug covers (cache/<vintage>/<slug>.csv) plus the
coordinates of their locations; rows with a blank CSD go to cache/<vintage>/_blank_csd.csv.
Which CSDs a slug covers comes from priorart/coverage.csv: the municipalities where our
dataset holds at least 5% of the NAR's locations.

`match` reads one store read-only (mode=ro, active rows of the last non-skipped snapshot),
builds a civic key on both sides (municipality, number+suffix, street name, type,
direction), matches in tiers, and writes results/<slug>.json and results/summary.md.

Never writes to data/, datasets/ or the vault. Text output is LF.
"""
from __future__ import annotations

import argparse
import collections
import csv
import difflib
import json
import math
import os
import re
import sqlite3
import statistics
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, "cache")
RESULTS = os.path.join(HERE, "results")
COVERAGE = os.path.join(REPO, "priorart", "coverage.csv")
ALIASES = os.path.join(REPO, "priorart", "muni_aliases.csv")

csv.field_size_limit(1 << 24)

# --------------------------------------------------------------------------- names


def norm_name(s):
    """priorart/muni.norm_name, copied to avoid its shapely import."""
    if s is None:
        return None
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.upper().replace(".", "").replace("’", "'")
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def load_aliases():
    out = {}
    if os.path.exists(ALIASES):
        with open(ALIASES, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("alias") and row.get("municipality"):
                    out[norm_name(row["alias"])] = norm_name(row["municipality"])
    return out


ALIAS = load_aliases()


def muni_of(name):
    n = norm_name(name)
    if not n:
        return None
    n = re.sub(r"^(THE CORPORATION OF THE |CORPORATION OF THE )", "", n)
    n = re.sub(r"^(CITY|TOWN|TOWNSHIP|MUNICIPALITY|VILLAGE) OF (THE )?", "", n)
    n = ALIAS.get(n, n)
    if n == "BLUE MOUNTAINS":
        n = "THE BLUE MOUNTAINS"
    return n


def slug_munis(slug, share=0.05):
    """Municipalities the slug covers: our rows >= share of NAR 202606 locations there."""
    ours, nar = {}, {}
    with open(COVERAGE, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["comparator"] == "ours" and r["source"] == slug:
                ours[r["municipality"]] = int(r["rows"])
            elif r["comparator"] == "nar" and r["vintage"] == "202606":
                nar[r["municipality"]] = int(r["locations"] or r["rows"])
    return sorted(m for m, n in ours.items() if nar.get(m) and n >= share * nar[m])


# --------------------------------------------------------------------------- street keys

TYPES = {
    "STREET": "ST", "ST": "ST", "STR": "ST", "AVENUE": "AVE", "AVE": "AVE", "AV": "AVE",
    "ROAD": "RD", "RD": "RD", "DRIVE": "DR", "DR": "DR", "CRESCENT": "CRES", "CRES": "CRES",
    "CR": "CRES", "CRESC": "CRES", "COURT": "CRT", "CRT": "CRT", "CT": "CRT", "BOULEVARD": "BLVD",
    "BLVD": "BLVD", "LANE": "LANE", "LN": "LANE", "PLACE": "PL", "PL": "PL", "WAY": "WAY",
    "CIRCLE": "CIR", "CIR": "CIR", "CRCL": "CIR", "CRCT": "CIRCT", "LANEWAY": "LANEWY", "LANEWY": "LANEWY", "CIRCT": "CIRCT", "CIRCUIT": "CIRCT", "LINE": "LINE",
    "TRAIL": "TRAIL", "TRL": "TRAIL", "TR": "TRAIL", "HIGHWAY": "HWY", "HWY": "HWY",
    "TERRACE": "TERR", "TERR": "TERR", "TER": "TERR", "PRIVATE": "PVT", "PVT": "PVT",
    "PARKWAY": "PKY", "PKY": "PKY", "PKWY": "PKY", "SQUARE": "SQ", "SQ": "SQ", "GATE": "GATE",
    "GATEWAY": "GATE", "SIDEROAD": "SIDERD", "SIDERD": "SIDERD", "SDRD": "SIDERD", "SRD": "SIDERD",
    "GARDENS": "GDNS", "GDNS": "GDNS", "GARDEN": "GDNS", "PATH": "PATH", "HEIGHTS": "HTS",
    "HTS": "HTS", "GROVE": "GROVE", "GRV": "GROVE", "WALK": "WALK", "RIDGE": "RIDGE",
    "MEWS": "MEWS", "CLOSE": "CLOSE", "RUN": "RUN", "BAY": "BAY", "COMMON": "COMMON",
    "COMMONS": "COMMON", "CONCESSION": "CONC", "CONC": "CONC", "CON": "CONC", "HILL": "HILL",
    "PARK": "PK", "PK": "PK", "POINT": "PT", "PT": "PT", "VIEW": "VIEW", "WOOD": "WOOD",
    "WOODS": "WOODS", "CRESCENT.": "CRES", "ESPLANADE": "ESPL", "ESPL": "ESPL",
    "PROMENADE": "PROM", "PROM": "PROM", "ROW": "ROW", "SQUARE.": "SQ", "TOWNLINE": "TLINE",
    "TLINE": "TLINE", "GREEN": "GREEN", "GRN": "GREEN", "LANDING": "LANDNG", "LANDNG": "LANDNG",
    "CHASE": "CHASE", "CROSSING": "CROSS", "CROSS": "CROSS", "GLEN": "GLEN", "TRACE": "TRACE",
    "VALE": "VALE", "PASSAGE": "PASS", "PASS": "PASS", "KEY": "KEY", "ISLAND": "ISLAND",
    "FIELD": "FIELD", "QUAY": "QUAY", "WHARF": "WHARF", "CIRCLE.": "CIR", "MALL": "MALL",
    "PLATEAU": "PLAT", "ACRES": "ACRES", "ALLEY": "LANE", "VILLAGE": "VILLGE", "VILLGE": "VILLGE",
    "FREEWAY": "FWY", "EXPRESSWAY": "EXPY", "EXPY": "EXPY", "BEND": "BEND", "LOOP": "LOOP",
    "ROUTE": "RTE", "RTE": "RTE", "FRRTE": "FRRTE", "GRNWAY": "GRNWAY", "GREENWAY": "GRNWAY",
    "PTWAY": "PTWAY", "PATHWAY": "PTWAY", "DRVWAY": "DRVWAY", "DRIVEWAY": "DRVWAY",
    "TRUNK": "TRUNK", "AUT": "AUT", "AUTOROUTE": "AUT", "CH": "CH", "CHEMIN": "CH", "RUE": "RUE",
}
DIRS = {"NORTH": "N", "N": "N", "SOUTH": "S", "S": "S", "EAST": "E", "E": "E", "WEST": "W",
        "W": "W", "NORTHEAST": "NE", "NE": "NE", "NORTHWEST": "NW", "NW": "NW",
        "SOUTHEAST": "SE", "SE": "SE", "SOUTHWEST": "SW", "SW": "SW"}
NAME_WORDS = {"SAINT": "ST", "STE": "ST", "MOUNT": "MT", "FORT": "FT"}
# Types that lead the name in Ontario ("Highway 6", "Concession 2", "County Road 40").
PREFIX_TYPES = {"HWY", "CONC", "SIDERD", "LINE", "RD", "TLINE", "RTE", "CH", "RUE", "AUT"}


def _tokens(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).upper()
    s = re.sub(r"[.,'’`]", "", s)
    s = re.sub(r"[-/]", " ", s)
    return s.split()


def _name(tokens):
    return " ".join(NAME_WORDS.get(t, t) for t in tokens)


def street_parts(street):
    """'Muskoka Ave' -> ('MUSKOKA', 'AVE', ''); 'Concession 2' -> ('2', 'CONC', '');
    'Bristol Road East' -> ('BRISTOL', 'RD', 'E')."""
    t = _tokens(street)
    d = ""
    if len(t) > 1 and t[-1] in DIRS:
        d = DIRS[t.pop()]
    ty = ""
    if len(t) > 1 and t[-1] in TYPES:
        ty = TYPES[t.pop()]
    elif len(t) > 1 and TYPES.get(t[0]) in PREFIX_TYPES:
        ty = TYPES[t.pop(0)]
    if not d and len(t) > 1 and t[0] in DIRS and t[0] in ("NORTH", "SOUTH", "EAST", "WEST"):
        pass  # 'East Street', 'North Shore Rd': a leading direction word is part of the name
    return _name(t), ty, d


def nar_street_parts(name, ty, d):
    return _name(_tokens(name)), TYPES.get((ty or "").upper(), (ty or "").upper()), DIRS.get((d or "").upper(), (d or "").upper())


def norm_number(n):
    if n is None:
        return ""
    s = str(n).upper().strip()
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"^0+(?=\d)", "", s)          # grey "046365 Southgate Road 04"
    return s


def norm_unit(u):
    if u is None:
        return ""
    s = str(u).upper().strip()
    s = re.sub(r"^(UNIT|APT|APARTMENT|SUITE|STE|NO|#)\s*[-#:]?\s*", "", s)
    s = re.sub(r"[\s#.\-]", "", s)
    if s.isdigit():
        s = s.lstrip("0") or "0"
    return s


# --------------------------------------------------------------------------- extract

NAR_COLS = ["ADDR_GUID", "LOC_GUID", "APT_NO_LABEL", "CIVIC_NO", "CIVIC_NO_SUFFIX",
            "OFFICIAL_STREET_NAME", "OFFICIAL_STREET_TYPE", "OFFICIAL_STREET_DIR",
            "CSD_ENG_NAME", "MAIL_MUN_NAME", "MAIL_POSTAL_CODE", "BU_USE"]


def cmd_extract(args):
    targets = {}  # municipality -> slug
    for slug in args.slugs:
        ms = slug_munis(slug)
        print(f"{slug}: {len(ms)} municipalities: {', '.join(ms)}")
        for m in ms:
            if m in targets:
                print(f"  ! {m} claimed by {targets[m]} and {slug}; keeping {targets[m]}")
                continue
            targets[m] = slug
    for vintage in args.vintage:
        src = os.path.join(args.nar_dir, vintage)
        out = os.path.join(CACHE, vintage)
        os.makedirs(out, exist_ok=True)
        fhs, writers = {}, {}
        for slug in args.slugs:
            fhs[slug] = open(os.path.join(out, f"{slug}.csv"), "w", newline="", encoding="utf-8")
            writers[slug] = csv.writer(fhs[slug], lineterminator="\n")
            writers[slug].writerow(NAR_COLS + ["MUNI"])
        bfh = open(os.path.join(out, "_blank_csd.csv"), "w", newline="", encoding="utf-8")
        bw = csv.writer(bfh, lineterminator="\n")
        bw.writerow(NAR_COLS)
        locs = {}  # LOC_GUID -> slug
        seen_csd = collections.Counter()
        n = 0
        for part in sorted(f for f in os.listdir(src) if f.startswith("Address_35_part_")):
            with open(os.path.join(src, part), newline="", encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    n += 1
                    csd = row["CSD_ENG_NAME"]
                    vals = [row.get(c, "") for c in NAR_COLS]
                    if not csd:
                        bw.writerow(vals)
                        continue
                    m = muni_of(csd)
                    slug = targets.get(m)
                    if slug:
                        seen_csd[(slug, csd)] += 1
                        writers[slug].writerow(vals + [m])
                        locs[row["LOC_GUID"]] = slug
            print(f"  {vintage} {part}: {n:,} rows read")
        for fh in fhs.values():
            fh.close()
        bfh.close()
        for (slug, csd), c in sorted(seen_csd.items()):
            print(f"  {vintage} {slug} <- {csd}: {c:,}")
        lfhs = {s: open(os.path.join(out, f"{s}_loc.csv"), "w", newline="", encoding="utf-8") for s in args.slugs}
        lws = {s: csv.writer(fh, lineterminator="\n") for s, fh in lfhs.items()}
        for w in lws.values():
            w.writerow(["LOC_GUID", "LAT", "LON"])
        for part in sorted(f for f in os.listdir(src) if f.startswith("Location_35_part_")):
            with open(os.path.join(src, part), newline="", encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    s = locs.get(row["LOC_GUID"])
                    if s:
                        lws[s].writerow([row["LOC_GUID"], row["BG_LATITUDE"], row["BG_LONGITUDE"]])
        for fh in lfhs.values():
            fh.close()
        print(f"  {vintage}: done")


# --------------------------------------------------------------------------- match

# Per-slug knobs. `muni_prop`: the prop naming the municipality in a multi-municipality
# store. `street`: how to rebuild a street with its type when the canonical column lacks it.
SLUG_CONF = {
    # grey's `city` is hand-typed: abbreviations, hamlets, typos, 4,473 blank (2026-12-05).
    # peel-region holds Mississauga's units too (116k vs the mississauga store's 70k): match
    # its Mississauga rows against the NAR rows extracted for `mississauga`.
    "peel-region": {"muni_prop": "MUNICIPALITY", "only_munis": ["MISSISSAUGA"], "nar_cache": "mississauga"},
    "grey": {"muni_prop": "city", "muni_fix": {
        "GH": "GREY HIGHLANDS", "SG": "SOUTHGATE", "OS": "OWEN SOUND", "OWEN": "OWEN SOUND",
        "WG": "WEST GREY", "CH": "CHATSWORTH", "DUNDALK": "SOUTHGATE", "DURHAM": "WEST GREY",
        "NEUSTADT": "WEST GREY", "MARKDALE": "GREY HIGHLANDS", "SHALLOW LAKE": "GEORGIAN BLUFFS"}},
    "mississauga": {"street": lambda p, s: " ".join(x for x in (p.get("STNAME"), p.get("SUFFIX"), p.get("DIRECTION")) if x)},
}


def hav(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def pct(vals, q):
    if not vals:
        return None
    vals = sorted(vals)
    k = min(len(vals) - 1, max(0, int(round(q / 100 * (len(vals) - 1)))))
    return vals[k]


def load_nar(vintage, slug):
    path = os.path.join(CACHE, vintage, f"{slug}.csv")
    loc = {}
    with open(os.path.join(CACHE, vintage, f"{slug}_loc.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["LAT"] and r["LON"]:
                loc[r["LOC_GUID"]] = (float(r["LAT"]), float(r["LON"]))
    civ = {}
    rows = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows += 1
            name, ty, d = nar_street_parts(r["OFFICIAL_STREET_NAME"], r["OFFICIAL_STREET_TYPE"], r["OFFICIAL_STREET_DIR"])
            num = norm_number(r["CIVIC_NO"]) + norm_number(r["CIVIC_NO_SUFFIX"])
            key = (r["MUNI"], num, name, ty, d)
            c = civ.get(key)
            if c is None:
                c = civ[key] = {"locs": set(), "units": {}, "base": 0, "guids": set(), "label":
                                f"{r['CIVIC_NO']}{r['CIVIC_NO_SUFFIX']} {r['OFFICIAL_STREET_NAME']} {r['OFFICIAL_STREET_TYPE']} {r['OFFICIAL_STREET_DIR']}".strip()}
            c["locs"].add(r["LOC_GUID"])
            c["guids"].add(r["ADDR_GUID"])
            u = norm_unit(r["APT_NO_LABEL"])
            if u:
                c["units"][r["ADDR_GUID"]] = u
            else:
                c["base"] += 1
    for c in civ.values():
        pts = [loc[g] for g in c["locs"] if g in loc]
        c["pt"] = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else None
    return rows, civ


def load_ours(data_dir, slug, munis):
    db = os.path.join(data_dir, slug, f"{slug}.db")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    sid, sdate = con.execute(
        "select id, downloaded from snapshots where coalesce(skipped,0)=0 order by id desc limit 1").fetchone()
    first = dict(con.execute("select id, downloaded from snapshots").fetchall())
    conf = SLUG_CONF.get(slug, {})
    single = munis[0] if len(munis) == 1 else None
    civ = {}
    rows = 0
    bad_muni = collections.Counter()
    # first-seen per identity key: the earliest min_snapshot_id of any range
    fs = dict(con.execute("select identity_key, min(min_snapshot_id) from addresses group by identity_key").fetchall())
    for key, number, street, unit, full, lon, lat, props in con.execute(
            "select identity_key, number, street, unit, full, longitude, latitude, props from addresses where max_snapshot_id=?", (sid,)):
        rows += 1
        p = json.loads(props) if props else {}
        if "street" in conf:
            street = conf["street"](p, street) or street
        if single and "muni_prop" not in conf:
            m = single
        else:
            raw = p.get(conf.get("muni_prop", ""), "")
            m = muni_of(raw)
            if m not in munis:
                m = conf.get("muni_fix", {}).get(m) or (difflib.get_close_matches(m or "", munis, n=1, cutoff=0.75) or [None])[0]
            if conf.get("only_munis") and m not in munis:
                rows -= 1          # another municipality of a regional store: out of scope
                continue
            if m is None:
                bad_muni[raw] += 1
        name, ty, d = street_parts(street or "")
        k = (m, norm_number(number), name, ty, d)
        c = civ.get(k)
        if c is None:
            c = civ[k] = {"units": set(), "base_pts": [], "unit_pts": [], "rows": 0, "first": None,
                          "label": f"{number} {street}"}
        c["rows"] += 1
        f = first.get(fs.get(key), "")
        if f and (c["first"] is None or f < c["first"]):
            c["first"] = f
        u = norm_unit(unit)
        if u:
            c["units"].add(u)
            if lat is not None:
                c["unit_pts"].append((lat, lon))
        elif lat is not None:
            c["base_pts"].append((lat, lon))
    for c in civ.values():
        pts = c["base_pts"] or c["unit_pts"]
        c["pt"] = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else None
        c["n_base"] = len(c["base_pts"])
        del c["base_pts"], c["unit_pts"]
    return {"snapshot_id": sid, "snapshot_date": sdate, "rows": rows,
            "bad_muni": bad_muni.most_common(10)}, civ


def bag(k):
    """Street tokens as a sorted bag, every token mapped through the type and direction
    vocabularies: 'Grey 13 RD' == 'GREY ROAD 13', '9th A ST E' == '9TH ST A EAST',
    'Concession 2 WGR' (type in the name) == 'CONCESSION 2 WGR' (type parsed out)."""
    toks = []
    for t in k[2].split() + [x for x in (k[3], k[4]) if x]:
        t = TYPES.get(t, DIRS.get(t, t))
        t = re.sub(r"^0*(\d+)(ST|ND|RD|TH)?$", r"\1", t)   # '08' == '8', '4TH' == '4'
        if t != "THE":                                      # 'The Blue Mountains-Meaford'
            toks.append(t)
    return tuple(sorted(toks))


def _unique_pairs(nar, ours, pairs, keyfn, tier, guard=None):
    taken = {v[0] for v in pairs.values()}
    nb, ob = collections.defaultdict(list), collections.defaultdict(list)
    for k in nar:
        if k not in pairs:
            nb[keyfn(k)].append(k)
    for k in ours:
        if k not in taken:
            ob[keyfn(k)].append(k)
    for core, nks in nb.items():
        oks = ob.get(core)
        if oks and len(nks) == 1 and len(oks) == 1 and (guard is None or guard(nks[0], oks[0])):
            pairs[nks[0]] = (oks[0], tier)


def match(nar, ours):
    """Tiers, each only among what earlier tiers left, each 1:1 (a key ambiguous on either
    side is left unmatched rather than guessed):
      exact    municipality, number, name, type, direction
      bag      municipality, number, street tokens as a bag (word order, type inside the name)
      name     municipality, number, name (type and direction ignored)
      no-muni  number + bag, any municipality (our municipality blank, wrong or misspelt)"""
    pairs = {k: (k, "exact") for k in nar if k in ours}
    _unique_pairs(nar, ours, pairs, lambda k: (k[0], k[1], bag(k)), "bag")
    _unique_pairs(nar, ours, pairs, lambda k: k[:3], "name")
    _unique_pairs(nar, ours, pairs, lambda k: (k[1], bag(k)), "no-muni", guard=lambda a, b: a[0] != b[0])
    return pairs


def cmd_match(args):
    os.makedirs(RESULTS, exist_ok=True)
    summary = []
    for slug in args.slugs:
        conf = SLUG_CONF.get(slug, {})
        munis = conf.get("only_munis") or slug_munis(slug)
        nrows, nar = load_nar(args.vintage, conf.get("nar_cache", slug))
        meta, ours = load_ours(args.data_dir, slug, munis)
        pairs = match(nar, ours)
        res = {"slug": slug, "vintage": args.vintage, "municipalities": munis, "store": meta}
        nar_units = sum(len(c["units"]) for c in nar.values())
        ours_units = sum(len(c["units"]) for c in ours.values())
        res["nar"] = {"rows": nrows, "civics": len(nar), "unit_rows": nar_units,
                      "civics_with_units": sum(1 for c in nar.values() if c["units"]),
                      "locations": len({g for c in nar.values() for g in c["locs"]})}
        res["ours"] = {"rows": meta["rows"], "civics": len(ours), "unit_rows": ours_units,
                       "civics_with_units": sum(1 for c in ours.values() if c["units"])}
        # cardinality: LOC_GUID <-> civic
        loc_civ = collections.Counter()
        for c in nar.values():
            for g in c["locs"]:
                loc_civ[g] += 1
        res["cardinality"] = {
            "nar_civics_with_gt1_loc": sum(1 for c in nar.values() if len(c["locs"]) > 1),
            "nar_locs_with_gt1_civic": sum(1 for v in loc_civ.values() if v > 1),
            "ours_civics_with_gt1_base_point": sum(1 for c in ours.values() if c["n_base"] > 1),
            "ours_civics_units_only_no_base": sum(1 for c in ours.values() if c["units"] and c["n_base"] == 0),
        }
        tiers = collections.Counter(t for _, t in pairs.values())
        matched_ours = {o for o, _ in pairs.values()}
        res["match"] = {"nar_civics_matched": len(pairs), "by_tier": dict(tiers),
                        "nar_civic_rate": round(len(pairs) / len(nar), 4) if nar else None,
                        "ours_civics_matched": len(matched_ours),
                        "ours_civic_rate": round(len(matched_ours) / len(ours), 4) if ours else None}
        # unit-weighted
        att_units = sum(len(nar[k]["units"]) for k in pairs)
        res["match"]["nar_unit_rows_attachable"] = att_units
        res["match"]["nar_unit_rate"] = round(att_units / nar_units, 4) if nar_units else None
        # distances
        dist = collections.defaultdict(list)
        far = []
        for nk, (ok, t) in pairs.items():
            a, b = nar[nk]["pt"], ours[ok]["pt"]
            if a and b:
                dd = hav(a[0], a[1], b[0], b[1])
                dist[t].append(dd)
                if dd > 500 and len(far) < 8:
                    far.append({"nar": nar[nk]["label"], "ours": ours[ok]["label"], "m": round(dd)})
        res["distance_m"] = {t: {"n": len(v), "p50": round(pct(v, 50)), "p90": round(pct(v, 90)),
                                 "p99": round(pct(v, 99)), "gt500": sum(1 for x in v if x > 500)}
                             for t, v in dist.items()}
        res["far_samples"] = far
        # units per matched building
        both = nar_only = ours_only = 0
        gain_bare = gain_partial = 0   # NAR-only units at civics where we hold no unit / some units
        multi_loc_units = 0            # NAR units at a civic key with >1 NAR location (ambiguous)
        gains = []
        top = []
        disagree = []
        bld_gain = 0
        for nk, (ok, _) in pairs.items():
            nu = set(nar[nk]["units"].values())
            ou = ours[ok]["units"]
            if not nu and not ou:
                continue
            b, no, oo = len(nu & ou), len(nu - ou), len(ou - nu)
            both += b
            nar_only += no
            if ou:
                gain_partial += no
            else:
                gain_bare += no
            if len(nar[nk]["locs"]) > 1 or ours[ok]["n_base"] > 1:
                multi_loc_units += len(nu)
            ours_only += oo
            if no:
                bld_gain += 1
                gains.append(no)
                top.append((no, nar[nk]["label"], len(ou)))
            if nu and ou and b == 0 and len(disagree) < 8:
                disagree.append({"addr": ours[ok]["label"], "nar": sorted(nu)[:6], "ours": sorted(ou)[:6]})
        top.sort(reverse=True)
        res["units"] = {
            "in_both": both, "nar_only": nar_only, "ours_only": ours_only,
            "nar_only_where_we_hold_no_unit": gain_bare, "nar_only_where_we_hold_some_units": gain_partial,
            "units_at_ambiguous_civics": multi_loc_units,
            "buildings_gaining": bld_gain,
            "gain_per_building": {"p50": pct(gains, 50), "p90": pct(gains, 90), "max": max(gains) if gains else 0,
                                  "eq1": sum(1 for g in gains if g == 1), "2to9": sum(1 for g in gains if 2 <= g <= 9),
                                  "10to99": sum(1 for g in gains if 10 <= g <= 99), "ge100": sum(1 for g in gains if g >= 100)},
            "top_gainers": [{"addr": a, "nar_units_new": n, "ours_units": o} for n, a, o in top[:8]],
            "label_disagreements": disagree,
        }
        # unmatched, both ways
        um_nar = [k for k in nar if k not in pairs]
        um_ours = [k for k in ours if k not in matched_ours]
        res["unmatched"] = {
            "nar_civics": len(um_nar),
            "nar_unit_rows_unattached": sum(len(nar[k]["units"]) for k in um_nar),
            "nar_samples": [nar[k]["label"] for k in sorted(um_nar, key=lambda k: -len(nar[k]["units"]))[:10]],
            "ours_civics": len(um_ours),
            "ours_by_first_seen": dict(collections.Counter((ours[k]["first"] or "")[:7] for k in um_ours).most_common()),
            "ours_samples": [ours[k]["label"] for k in um_ours[:: max(1, len(um_ours) // 10)][:10]],
        }
        # street-level: are unmatched NAR civics on streets we have at all?
        our_streets = {(k[0], k[2]) for k in ours}
        res["unmatched"]["nar_civics_on_known_street"] = sum(1 for k in um_nar if (k[0], k[2]) in our_streets)
        # vintage churn of units at matched civics
        if args.prev:
            _, prev = load_nar(args.prev, conf.get("nar_cache", slug))
            prev_guid_unit = {}
            for c in prev.values():
                prev_guid_unit.update(c["units"])
            added = removed = relabelled = 0
            added_new_civic = added_old_civic = 0
            first_units = 0
            for nk, (ok, _) in pairs.items():
                cur = nar[nk]["units"]
                pc = prev.get(nk)
                pu = pc["units"] if pc else {}
                a = [g for g in cur if g not in pu]
                r = [g for g in pu if g not in cur]
                relabelled += sum(1 for g in cur if g in pu and pu[g] != cur[g])
                added += len(a)
                removed += len(r)
                if a:
                    if pc is None:
                        added_new_civic += len(a)
                    else:
                        added_old_civic += len(a)
                        if not pu:
                            first_units += 1
            res["vintage_churn"] = {"from": args.prev, "to": args.vintage, "unit_rows_added": added,
                                    "added_at_civic_new_in_nar": added_new_civic,
                                    "added_at_civic_already_in_nar": added_old_civic,
                                    "civics_listing_units_for_first_time": first_units,
                                    "unit_rows_removed": removed, "unit_labels_changed": relabelled}
        with open(os.path.join(RESULTS, f"{slug}.json"), "w", newline="\n", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        summary.append(res)
        m, u = res["match"], res["units"]
        print(f"{slug}: NAR civics {res['nar']['civics']:,} matched {m['nar_civic_rate']:.1%} "
              f"(ours {m['ours_civic_rate']:.1%}); NAR units attachable {m['nar_unit_rate'] or 0:.1%}; "
              f"gain {u['nar_only']:,} units in {u['buildings_gaining']:,} buildings")
    write_summary(summary, args)


def write_summary(summary, args):
    L = [f"# NAR units vs our points — {args.vintage}", "",
         "Generated by `units.py match`; numbers per slug in `<slug>.json`.", "",
         "| slug | store rows | our units | NAR rows | NAR units | NAR civics matched | our civics matched | NAR units attachable | units gained | buildings gaining | in both | ours only |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in summary:
        m, u = r["match"], r["units"]
        L.append(f"| {r['slug']} | {r['ours']['rows']:,} | {r['ours']['unit_rows']:,} | {r['nar']['rows']:,} | "
                 f"{r['nar']['unit_rows']:,} | {m['nar_civic_rate']:.1%} | {m['ours_civic_rate']:.1%} | "
                 f"{m['nar_unit_rows_attachable']:,} ({(m['nar_unit_rate'] or 0):.1%}) | {u['nar_only']:,} | "
                 f"{u['buildings_gaining']:,} | {u['in_both']:,} | {u['ours_only']:,} |")
    L.append("")
    with open(os.path.join(RESULTS, "summary.md"), "w", newline="\n", encoding="utf-8") as fh:
        fh.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--nar-dir", default=os.path.join(REPO, "prototype-nar", "data"))
    e.add_argument("--vintage", action="append", required=True)
    e.add_argument("slugs", nargs="+")
    m = sub.add_parser("match")
    m.add_argument("--data-dir", default=os.path.join(REPO, "data"))
    m.add_argument("--vintage", required=True)
    m.add_argument("--prev")
    m.add_argument("slugs", nargs="+")
    args = ap.parse_args()
    {"extract": cmd_extract, "match": cmd_match}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
