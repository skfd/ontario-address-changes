"""NAR units on our address points (DESIGN.md §7): civic keys and the link rules.

The StatCan National Address Register lives in its own store (data/nar/nar.db, built by
tools/nar_import.py). tools/nar_link.py attaches its buildings (LOC_GUID) to the points of
every point-layer city store through the rules here, which are pure functions over small
in-memory structures so tests can drive them directly.

Rules, from DESIGN.md §7 and prototype-nar/UNITS.md:

- **Key.** A civic address is (municipality, number+suffix, street name, type, direction),
  with street types and directions mapped to one vocabulary on both sides.
- **Tiers**, each 1:1 among what earlier tiers left, an ambiguous key left unmatched:
  ``exact``; ``bag`` (street tokens as a sorted bag: word order, type inside the name,
  ordinals, leading zeros); ``name`` (type and direction ignored: stores whose street
  column is the bare name). Then ``letter``: a NAR civic number with a trailing letter
  ("1425A") whose letter our store lists as a unit at the bare number; many-to-one.
- **Nearest point.** A matched NAR location links to our nearest building row (a row with
  no unit) at that civic; without coordinates, a ``Structure`` row, then the lowest key.
  A ``letter`` match links to the unit row carrying the letter.
- **The city's units win.** A NAR civic where any store covering the municipality lists a
  unit (or a ``letter`` match) is ``shown = 0`` for every store: its NAR units are only
  counted. Elsewhere ``shown = 1``.
- **Point layers only.** Stores with ``nar_units = false`` (parcel layers) take part in the
  precedence check but get no links.
"""
from __future__ import annotations

import collections
import math
import re
import unicodedata
from dataclasses import dataclass, field

# --------------------------------------------------------------------------- vocabulary

TYPES = {
    "STREET": "ST", "ST": "ST", "STR": "ST", "AVENUE": "AVE", "AVE": "AVE", "AV": "AVE",
    "ROAD": "RD", "RD": "RD", "DRIVE": "DR", "DR": "DR", "CRESCENT": "CRES", "CRES": "CRES",
    "CR": "CRES", "CRESC": "CRES", "COURT": "CRT", "CRT": "CRT", "CT": "CRT", "BOULEVARD": "BLVD",
    "BLVD": "BLVD", "LANE": "LANE", "LN": "LANE", "PLACE": "PL", "PL": "PL", "WAY": "WAY",
    "CIRCLE": "CIR", "CIR": "CIR", "CRCL": "CIR", "CIRCT": "CIRCT", "CIRCUIT": "CIRCT",
    "CRCT": "CIRCT", "LANEWAY": "LANEWY", "LANEWY": "LANEWY", "LINE": "LINE",
    "TRAIL": "TRAIL", "TRL": "TRAIL", "TR": "TRAIL", "HIGHWAY": "HWY", "HWY": "HWY",
    "TERRACE": "TERR", "TERR": "TERR", "TER": "TERR", "PRIVATE": "PVT", "PVT": "PVT",
    "PARKWAY": "PKY", "PKY": "PKY", "PKWY": "PKY", "SQUARE": "SQ", "SQ": "SQ", "GATE": "GATE",
    "GATEWAY": "GATE", "SIDEROAD": "SIDERD", "SIDERD": "SIDERD", "SDRD": "SIDERD", "SRD": "SIDERD",
    "GARDENS": "GDNS", "GDNS": "GDNS", "GARDEN": "GDNS", "PATH": "PATH", "HEIGHTS": "HTS",
    "HTS": "HTS", "GROVE": "GROVE", "GRV": "GROVE", "GROV": "GROVE", "WALK": "WALK",
    "RIDGE": "RIDGE", "RDGE": "RIDGE", "MEWS": "MEWS", "CLOSE": "CLOSE", "RUN": "RUN",
    "BAY": "BAY", "COMMON": "COMMON", "COMMONS": "COMMON", "CONCESSION": "CONC", "CONC": "CONC",
    "CON": "CONC", "HILL": "HILL", "PARK": "PK", "PK": "PK", "POINT": "PT", "PT": "PT",
    "VIEW": "VIEW", "WOOD": "WOOD", "WOODS": "WOODS", "ESPLANADE": "ESPL", "ESPL": "ESPL",
    "PROMENADE": "PROM", "PROM": "PROM", "ROW": "ROW", "TOWNLINE": "TLINE", "TLINE": "TLINE",
    "GREEN": "GREEN", "GRN": "GREEN", "LANDING": "LANDNG", "LANDNG": "LANDNG", "CHASE": "CHASE",
    "CROSSING": "CROSS", "CROSS": "CROSS", "GLEN": "GLEN", "TRACE": "TRACE", "VALE": "VALE",
    "PASSAGE": "PASS", "PASS": "PASS", "KEY": "KEY", "ISLAND": "ISLAND", "FIELD": "FIELD",
    "QUAY": "QUAY", "WHARF": "WHARF", "MALL": "MALL", "PLATEAU": "PLAT", "ACRES": "ACRES",
    "ALLEY": "LANE", "VILLAGE": "VILLGE", "VILLGE": "VILLGE", "FREEWAY": "FWY",
    "EXPRESSWAY": "EXPY", "EXPY": "EXPY", "BEND": "BEND", "LOOP": "LOOP", "ROUTE": "RTE",
    "RTE": "RTE", "FRRTE": "FRRTE", "GRNWAY": "GRNWAY", "GREENWAY": "GRNWAY", "PTWAY": "PTWAY",
    "PATHWAY": "PTWAY", "DRVWAY": "DRVWAY", "DRIVEWAY": "DRVWAY", "TRUNK": "TRUNK",
    "AUT": "AUT", "AUTOROUTE": "AUT", "CH": "CH", "CHEMIN": "CH", "RUE": "RUE",
}
DIRS = {"NORTH": "N", "N": "N", "SOUTH": "S", "S": "S", "EAST": "E", "E": "E", "WEST": "W",
        "W": "W", "NORTHEAST": "NE", "NE": "NE", "NORTHWEST": "NW", "NW": "NW",
        "SOUTHEAST": "SE", "SE": "SE", "SOUTHWEST": "SW", "SW": "SW"}
NAME_WORDS = {"SAINT": "ST", "STE": "ST", "MOUNT": "MT", "FORT": "FT"}
# Stores whose canonical street is the bare name, with type and direction in their own props.
# Without the rebuild a number on both halves of a road (Bristol Rd E / W) collapses to one key
# and the name tier leaves it unmatched (prototype: mississauga 99.5% with it, peel 94.8% without).
STREET_FROM_PROPS = {
    "mississauga": ("STNAME", "SUFFIX", "DIRECTION"),
    "peel-region": ("STREETNAME", "STREETTYPE", "STREETDIRECTION"),
}

# Types that lead the name in Ontario ("Highway 6", "Concession 2", "Sideroad 10").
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
    """Our street string -> (name, type, direction): 'Muskoka Ave' -> ('MUSKOKA', 'AVE', '');
    'Concession 2' -> ('2', 'CONC', ''); 'Bristol Road East' -> ('BRISTOL', 'RD', 'E')."""
    t = _tokens(street)
    d = ""
    if len(t) > 1 and t[-1] in DIRS:
        d = DIRS[t.pop()]
    ty = ""
    if len(t) > 1 and t[-1] in TYPES:
        ty = TYPES[t.pop()]
    elif len(t) > 1 and TYPES.get(t[0]) in PREFIX_TYPES:
        ty = TYPES[t.pop(0)]
    return _name(t), ty, d


def nar_street_parts(name, ty, d):
    """The NAR's OFFICIAL_STREET_NAME / _TYPE / _DIR, in the same vocabulary."""
    ty, d = (ty or "").upper(), (d or "").upper()
    return _name(_tokens(name)), TYPES.get(ty, ty), DIRS.get(d, d)


def norm_number(n):
    if n is None:
        return ""
    s = re.sub(r"\s+", "", str(n).upper().strip())
    s = re.sub(r"\.0$", "", s)
    return re.sub(r"^0+(?=\d)", "", s)          # grey "046365"


def norm_unit(u):
    if u is None:
        return ""
    s = str(u).upper().strip()
    s = re.sub(r"^(UNIT|APT|APARTMENT|SUITE|STE|NO|#)\s*[-#:]?\s*", "", s)
    s = re.sub(r"[\s#.\-]", "", s)
    if s.isdigit():
        s = s.lstrip("0") or "0"
    return s


def bag(key):
    """A civic key's street tokens as a sorted bag, every token through the type and
    direction vocabularies: 'Grey 13 RD' == 'GREY ROAD 13', '9th A ST E' == '9TH ST A EAST'."""
    out = []
    for t in key[2].split() + [x for x in (key[3], key[4]) if x]:
        t = TYPES.get(t, DIRS.get(t, t))
        t = re.sub(r"^0*(\d+)(ST|ND|RD|TH)?$", r"\1", t)
        if t != "THE":
            out.append(t)
    return tuple(sorted(out))


def hav(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# --------------------------------------------------------------------------- structures


@dataclass
class NarLoc:
    loc_guid: str
    lat: float | None = None
    lon: float | None = None
    units: dict = field(default_factory=dict)   # ADDR_GUID -> normalized unit label
    base: int = 0                               # rows with no unit


@dataclass
class OurRow:
    identity_key: str
    unit: str = ""                              # normalized
    lat: float | None = None
    lon: float | None = None
    structure: bool = False                     # a 'Structure'-type point (toronto)


def nar_key(muni, civic_no, suffix, sname, stype, sdir):
    name, ty, d = nar_street_parts(sname, stype, sdir)
    return (muni, norm_number(civic_no) + norm_number(suffix), name, ty, d)


def our_key(muni, number, street):
    name, ty, d = street_parts(street or "")
    return (muni, norm_number(number), name, ty, d)


# --------------------------------------------------------------------------- matching


def _unique_pairs(nar_keys, our_keys, pairs, keyfn, tier):
    taken = {v[0] for v in pairs.values()}
    nb, ob = collections.defaultdict(list), collections.defaultdict(list)
    for k in nar_keys:
        if k not in pairs:
            nb[keyfn(k)].append(k)
    for k in our_keys:
        if k not in taken:
            ob[keyfn(k)].append(k)
    for core, nks in nb.items():
        oks = ob.get(core)
        if oks and len(nks) == 1 and len(oks) == 1:
            pairs[nks[0]] = (oks[0], tier)


_LETTER = re.compile(r"^(\d+)([A-Z])$")


def match_civics(nar, ours):
    """nar: {civic key: anything}; ours: {civic key: [OurRow]} -> {nar key: (our key, tier)}."""
    pairs = {k: (k, "exact") for k in nar if k in ours}
    _unique_pairs(nar, ours, pairs, lambda k: (k[0], k[1], bag(k)), "bag")
    _unique_pairs(nar, ours, pairs, lambda k: k[:3], "name")
    for k in nar:
        if k in pairs:
            continue
        m = _LETTER.match(k[1])
        if not m:
            continue
        bare = (k[0], m.group(1)) + k[2:]
        rows = ours.get(bare)
        if rows and any(r.unit == m.group(2) for r in rows):
            pairs[k] = (bare, "letter")
    return pairs


def pick_row(loc, rows, letter=None):
    """The row of `rows` (one civic of ours) a NAR location links to, and the distance."""
    if letter:
        cands = [r for r in rows if r.unit == letter]
    else:
        cands = [r for r in rows if not r.unit] or list(rows)
    if loc.lat is not None:
        located = [(hav(loc.lat, loc.lon, r.lat, r.lon), r) for r in cands if r.lat is not None]
        if located:
            d, r = min(located, key=lambda x: (x[0], x[1].identity_key))
            return r, d
    r = min(cands, key=lambda r: (not r.structure, r.identity_key))
    d = hav(loc.lat, loc.lon, r.lat, r.lon) if loc.lat is not None and r.lat is not None else None
    return r, d


def link_municipality(nar, stores, link_slugs):
    """Links for one municipality.

    nar:        {civic key: [NarLoc]}
    stores:     {slug: {civic key: [OurRow]}}, every store with rows here, parcel layers too
    link_slugs: the slugs that get links (point layers)

    Returns (links, matched) where links is a list of dicts with slug, loc_guid,
    identity_key, tier, distance_m, nar_units, shown, and matched is
    {slug: {nar key: (our key, tier)}}."""
    matched = {slug: match_civics(nar, ours) for slug, ours in stores.items()}
    listed = set()
    for slug, pairs in matched.items():
        ours = stores[slug]
        for nk, (ok, tier) in pairs.items():
            if tier == "letter" or any(r.unit for r in ours[ok]):
                listed.add(nk)
    links = []
    for slug in sorted(link_slugs & set(stores)):
        ours = stores[slug]
        for nk, (ok, tier) in matched[slug].items():
            letter = _LETTER.match(nk[1]).group(2) if tier == "letter" else None
            for loc in nar[nk]:
                row, d = pick_row(loc, ours[ok], letter)
                links.append({
                    "slug": slug, "loc_guid": loc.loc_guid, "identity_key": row.identity_key,
                    "tier": tier, "distance_m": None if d is None else round(d, 1),
                    "nar_units": len(loc.units), "shown": 0 if nk in listed else 1,
                    "civic": nk,
                })
    return links, matched


def quiet_line(prev_units, cur_units):
    """One vintage's unit changes at one linked building, bucketed under DESIGN.md §2.

    prev_units, cur_units: sets of ADDR_GUIDs listed with a unit at the location in the
    previous and the current vintage. A removal and an addition at one building in one
    vintage pair is a relabel (reorganisation); what is left over is an improvement (added)
    or a withdrawal (removed)."""
    added = len(cur_units - prev_units)
    removed = len(prev_units - cur_units)
    reorg = min(added, removed)
    return {"improvement": added - reorg, "withdrawal": removed - reorg, "reorganisation": reorg}
