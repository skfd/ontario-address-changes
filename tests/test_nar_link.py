"""NAR units (DESIGN.md §7): civic keys, link rules, importer, and an end-to-end link run.

No network, no real stores: synthetic NAR release zips, synthetic city stores under a
temp data dir, and a one-square municipal polygon.
"""

import csv
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import db, nar  # noqa: E402
from tools import nar_import, nar_link  # noqa: E402

M = "TESTVILLE"


def K(num, street, muni=M):
    return nar.our_key(muni, num, street)


def NK(num, name, ty="", d="", suffix="", muni=M):
    return nar.nar_key(muni, num, suffix, name, ty, d)


# --------------------------------------------------------------------------- keys


def test_street_vocabulary_agrees_both_sides():
    assert K("25", "Telegram Mews") == NK("25", "Telegram", "MEWS")
    assert K("115", "Bristol Road East") == NK("115", "Bristol", "RD", "E")
    assert K("046365", "Concession 2") == NK("46365", "2", "CONC")
    assert K("20", "Bamburgh Crcl") == NK("20", "Bamburgh", "CIR")
    assert K("61A", "St. Clair Ave W") == NK("61", "St Clair", "AVE", "W", suffix="A")


def test_bag_tier_handles_word_order_and_type_in_name():
    ours = {K("788266", "Grey Road 13"): [nar.OurRow("a")],
            K("231590", "CONCESSION 2 WGR"): [nar.OurRow("b")],
            K("542", "9th St A East"): [nar.OurRow("c")]}
    nar_civics = {NK("788266", "Grey 13", "RD"): 1, NK("231590", "Concession 2 WGR"): 1,
                  NK("542", "9th A", "ST", "E"): 1}
    pairs = nar.match_civics(nar_civics, ours)
    assert {t for _, t in pairs.values()} == {"bag"}
    assert len(pairs) == 3


def test_name_tier_only_when_unique():
    ours = {K("5255", "GUILDWOOD"): [nar.OurRow("a")], K("10", "MAIN"): [nar.OurRow("b")]}
    nar_civics = {NK("5255", "Guildwood", "WAY"): 1,
                  NK("10", "Main", "ST"): 1, NK("10", "Main", "AVE"): 1}   # ambiguous: left alone
    pairs = nar.match_civics(nar_civics, ours)
    assert pairs == {NK("5255", "Guildwood", "WAY"): (K("5255", "GUILDWOOD"), "name")}


def test_norm_unit():
    assert nar.norm_unit("Unit 0046") == "46"
    assert nar.norm_unit("#12") == "12"
    assert nar.norm_unit("APT") == ""
    assert nar.norm_unit("BSMT") == "BSMT"


# --------------------------------------------------------------------------- link rules


def _loc(g, lat=None, lon=None, units=0):
    return nar.NarLoc(g, lat, lon, {f"{g}-u{i}": str(i + 1) for i in range(units)})


def test_city_units_win_across_stores():
    """A civic where any covering store lists a unit is counted-only for every store."""
    civic_a, civic_b = NK("1", "King", "ST"), NK("2", "King", "ST")
    nar_m = {civic_a: [_loc("LA", units=5)], civic_b: [_loc("LB", units=3)]}
    stores = {
        "city": {K("1", "King St"): [nar.OurRow("c1")], K("2", "King St"): [nar.OurRow("c2")]},
        "region": {K("1", "King St"): [nar.OurRow("r1"), nar.OurRow("r1u", unit="101")],
                   K("2", "King St"): [nar.OurRow("r2")]},
    }
    links, _ = nar.link_municipality(nar_m, stores, {"city", "region"})
    shown = {(l["slug"], l["loc_guid"]): l["shown"] for l in links}
    assert shown == {("city", "LA"): 0, ("region", "LA"): 0, ("city", "LB"): 1, ("region", "LB"): 1}
    # the region's link hangs on its building row, not its unit row
    assert {l["identity_key"] for l in links if l["slug"] == "region" and l["loc_guid"] == "LA"} == {"r1"}


def test_parcel_layer_gets_no_links_but_counts_for_precedence():
    civic = NK("7", "Elm", "ST")
    nar_m = {civic: [_loc("L7", units=2)]}
    stores = {"points": {K("7", "Elm St"): [nar.OurRow("p7")]},
              "parcels": {K("7", "Elm St"): [nar.OurRow("q7"), nar.OurRow("q7u", unit="2")]}}
    links, _ = nar.link_municipality(nar_m, stores, {"points"})
    assert [(l["slug"], l["shown"]) for l in links] == [("points", 0)]


def test_ambiguous_civic_links_each_building_to_nearest_point():
    civic = NK("16", "Alexander", "ST")
    nar_m = {civic: [_loc("WEST", 43.6600, -79.4000, 4), _loc("EAST", 43.6600, -79.3400, 6)]}
    stores = {"city": {K("16", "Alexander St"): [nar.OurRow("e", lat=43.6601, lon=-79.3401),
                                                  nar.OurRow("w", lat=43.6601, lon=-79.4001)]}}
    links, _ = nar.link_municipality(nar_m, stores, {"city"})
    got = {l["loc_guid"]: (l["identity_key"], l["distance_m"]) for l in links}
    assert got["WEST"][0] == "w" and got["EAST"][0] == "e"
    assert got["WEST"][1] < 20 and got["EAST"][1] < 20


def test_no_coordinates_prefers_structure_point():
    civic = NK("5", "Oak", "AVE")
    nar_m = {civic: [_loc("L5", units=2)]}
    stores = {"city": {K("5", "Oak Ave"): [nar.OurRow("a-land"), nar.OurRow("b-struct", structure=True)]}}
    links, _ = nar.link_municipality(nar_m, stores, {"city"})
    assert links[0]["identity_key"] == "b-struct" and links[0]["distance_m"] is None


def test_letter_in_number_links_to_the_unit_row_and_is_counted_only():
    nar_m = {NK("1425", "Block Line", "RD", suffix="A"): [_loc("LA")],
             NK("1425", "Block Line", "RD", suffix="B"): [_loc("LB")]}
    stores = {"city": {K("1425", "BLOCK LINE RD"): [nar.OurRow("base"), nar.OurRow("ua", unit="A"),
                                                    nar.OurRow("ub", unit="B")]}}
    links, _ = nar.link_municipality(nar_m, stores, {"city"})
    got = {l["loc_guid"]: (l["identity_key"], l["tier"], l["shown"]) for l in links}
    assert got == {"LA": ("ua", "letter", 0), "LB": ("ub", "letter", 0)}


def test_quiet_line_buckets():
    assert nar.quiet_line({"a", "b"}, {"a", "b", "c", "d"}) == {"improvement": 2, "withdrawal": 0, "reorganisation": 0}
    assert nar.quiet_line({"a", "b"}, {"a"}) == {"improvement": 0, "withdrawal": 1, "reorganisation": 0}
    assert nar.quiet_line({"a", "b"}, {"a", "c", "d"}) == {"improvement": 1, "withdrawal": 0, "reorganisation": 1}


# --------------------------------------------------------------------------- importer + end to end

ADDR_HDR = ["LOC_GUID", "ADDR_GUID", "APT_NO_LABEL", "CIVIC_NO", "CIVIC_NO_SUFFIX", "OFFICIAL_STREET_NAME",
            "OFFICIAL_STREET_TYPE", "OFFICIAL_STREET_DIR", "PROV_CODE", "CSD_ENG_NAME", "CSD_FRE_NAME",
            "CSD_TYPE_ENG_CODE", "CSD_TYPE_FRE_CODE", "MAIL_STREET_NAME", "MAIL_STREET_TYPE",
            "MAIL_STEET_DIR", "MAIL_MUN_NAME", "MAIL_PROV_ABVN", "MAIL_POSTAL_CODE", "BG_X", "BG_Y",
            "BU_N_CIVIC_ADD", "BU_USE"]
LOC_HDR = ["LOC_GUID", "CSD_CODE", "BG_LATITUDE", "BG_LONGITUDE"]
LOC_HDR_202412 = ["LOC_GUID", "CSD_CODE", "REPPOINT_LATITUDE", "REPPOINT_LONGITUDE"]


def _csv(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow([r.get(h, "") for h in header])
    return "﻿" + buf.getvalue()


def _release(path, addrs, locs, loc_hdr=LOC_HDR):
    if loc_hdr is LOC_HDR_202412:
        locs = [{"LOC_GUID": l["LOC_GUID"], "REPPOINT_LATITUDE": l.get("BG_LATITUDE"),
                 "REPPOINT_LONGITUDE": l.get("BG_LONGITUDE")} for l in locs]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Addresses/Address_35_part_1.csv", _csv(ADDR_HDR, addrs))
        z.writestr("Locations/Location_35_part_1.csv", _csv(loc_hdr, locs))


def _a(loc, guid, num, name, ty, apt=""):
    return {"LOC_GUID": loc, "ADDR_GUID": guid, "APT_NO_LABEL": apt, "CIVIC_NO": num,
            "OFFICIAL_STREET_NAME": name, "OFFICIAL_STREET_TYPE": ty, "PROV_CODE": "35",
            "CSD_ENG_NAME": "Testville", "CSD_TYPE_ENG_CODE": "CY", "BU_USE": "1"}


def _city_store(data_dir, slug, rows):
    ds = SimpleNamespace(slug=slug, data_dir=os.path.join(data_dir, slug),
                         db_path=os.path.join(data_dir, slug, f"{slug}.db"))
    conn = db.init_db(ds)
    conn.execute("INSERT INTO snapshots (downloaded, row_count, filename) VALUES ('2026-12-01', ?, 'x')", (len(rows),))
    for key, num, street, unit, lon, lat in rows:
        conn.execute("INSERT INTO addresses (min_snapshot_id, max_snapshot_id, identity_key, number, street, unit, "
                     "full, longitude, latitude, props, payload_hash) VALUES (1, 1, ?, ?, ?, ?, ?, ?, ?, '{}', 'h')",
                     (key, num, street, unit, f"{num} {street}", lon, lat))
    conn.commit()
    conn.close()


def _polygon(path):
    fc = {"type": "FeatureCollection", "features": [{
        "type": "Feature",
        "properties": {"MUNICIPAL_NAME_SHORTFORM": "Testville", "MUNICIPAL_NAME": "CITY OF TESTVILLE",
                       "MUNID": 1, "MUNICIPAL_TYPE": "SINGLE TIER"},
        "geometry": {"type": "Polygon", "coordinates": [[[-80, 43], [-79, 43], [-79, 44], [-80, 44], [-80, 43]]]}}]}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fc, fh)


def test_import_and_link_end_to_end():
    tmp = tempfile.mkdtemp()
    try:
        data = os.path.join(tmp, "data")
        r1, r2 = os.path.join(tmp, "2025-07.zip"), os.path.join(tmp, "202606.zip")
        tower = [_a("T", "t-base", "100", "King", "ST")] + [_a("T", f"t{i}", "100", "King", "ST", str(i)) for i in range(1, 4)]
        house = [_a("H", "h-base", "8", "Elm", "ST")]
        locs = [{"LOC_GUID": "T", "BG_LATITUDE": "43.5", "BG_LONGITUDE": "-79.5"},
                {"LOC_GUID": "H", "BG_LATITUDE": "43.6", "BG_LONGITUDE": "-79.6"}]
        _release(r1, tower + house, locs, LOC_HDR_202412)   # the old REPPOINT_* header
        # next release: one unit relabelled (t3 gone, t9 new), two new units, the house gains a basement
        tower2 = [r for r in tower if r["ADDR_GUID"] != "t3"] + [
            _a("T", g, "100", "King", "ST", lab) for g, lab in (("t9", "3A"), ("t10", "10"), ("t11", "11"))]
        house2 = house + [_a("H", "h-bsmt", "8", "Elm", "ST", "BSMT")]
        new = [_a("N", "n-base", "50", "Oak", "AVE"), _a("N", "n1", "50", "Oak", "AVE", "1"),
               _a("N", "n2", "50", "Oak", "AVE", "2")]                       # a building new in the NAR
        _release(r2, tower2 + house2 + new, locs + [{"LOC_GUID": "N", "BG_LATITUDE": "43.7", "BG_LONGITUDE": "-79.7"}])

        nar_import.main([r2, r1, "--data-dir", data])   # given out of order: sorted by release
        con = sqlite3.connect(os.path.join(data, "nar", "nar.db"))
        assert [r[0] for r in con.execute("SELECT filename FROM snapshots ORDER BY id")] == ["202507.zip", "202606.zip"]
        assert con.execute("SELECT count(*) FROM addresses WHERE max_snapshot_id = 2").fetchone()[0] == len(tower2 + house2 + new)
        assert con.execute("SELECT count(*) FROM addresses WHERE identity_key = 't1'").fetchone()[0] == 1   # unchanged span
        assert con.execute("SELECT count(*) FROM addresses WHERE latitude IS NULL").fetchone()[0] == 0
        props = json.loads(con.execute("SELECT props FROM addresses WHERE identity_key = 't1'").fetchone()[0])
        assert props["LOC_GUID"] == "T" and "MAIL_STEET_DIR" not in props and "BG_X" not in props
        con.close()
        nar_import.main([r1, "--data-dir", data])        # already imported: no-op

        # toronto: a point layer listing no units; grey: a parcel layer listing a unit at the house
        _city_store(data, "toronto", [("tor-100", "100", "King St", None, -79.5, 43.5),
                                      ("tor-8", "8", "Elm St", None, -79.6, 43.6),
                                      ("tor-50", "50", "Oak Avenue", None, -79.7, 43.7)])
        _city_store(data, "grey", [("g-8", "8", "Elm Street", None, -79.6, 43.6),
                                   ("g-8u", "8", "Elm Street", "1", -79.6, 43.6)])
        poly = os.path.join(tmp, "poly.geojson")
        _polygon(poly)
        logs = os.path.join(tmp, "logs")
        report = nar_link.build(data, logs, poly)

        con = sqlite3.connect(os.path.join(data, "nar", "nar.db"))
        rows = con.execute("SELECT vintage, slug, loc_guid, identity_key, nar_units, shown FROM unit_link "
                           "ORDER BY vintage, loc_guid").fetchall()
        con.close()
        assert rows == [("202507", "toronto", "H", "tor-8", 0, 0), ("202507", "toronto", "T", "tor-100", 3, 1),
                        ("202606", "toronto", "H", "tor-8", 1, 0), ("202606", "toronto", "N", "tor-50", 2, 1),
                        ("202606", "toronto", "T", "tor-100", 5, 1)]
        latest = report["releases"][-1]["stores"]
        assert latest["toronto"]["units_gained"] == 7 and latest["toronto"]["units_counted_only"] == 1
        assert latest["toronto"]["unit_rate"] == 1.0
        assert latest["grey"]["point_layer"] is False and "units_gained" not in latest["grey"]
        assert latest["toronto"]["quiet_line"] == {"improvement": 2, "withdrawal": 0, "reorganisation": 1,
                                                   "buildings_improved": 1, "improvement_new_buildings": 2,
                                                   "new_buildings": 1}
        md = open(os.path.join(logs, "nar-units.md"), encoding="utf-8").read()
        assert "| toronto |" in md and "grey" in md
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_vintage_of():
    assert nar_import.vintage_of("x/2026-06.zip") == "202606"
    assert nar_import.vintage_of("202412.zip") == "202412"
    assert nar_import.vintage_of("2023.zip") == "2023"
