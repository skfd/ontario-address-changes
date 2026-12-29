"""Standing rulings: the owner's `standing business|technical` comment files its
own day and covers the campaign's later days, which the pass files only when
every safety check passes -- and never without a ruling traced back to the
owner's comment. GitHub, the vault and the ledger are all faked here.
"""

import json
import math
import os
import sqlite3
import sys
from datetime import date

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import flag_issues as fi  # noqa: E402
import standing  # noqa: E402
from src import db  # noqa: E402

TODAY = date(2026, 12, 4)


def _c(body, when, cid="c", login="skfd"):
    return {"id": cid, "body": body, "createdAt": when, "author": {"login": login},
            "url": f"https://github.com/x/issues/1#issuecomment-{cid}"}


# ---- parsing ----

def test_first_line_terms_where_lines_and_the_note():
    v = standing.parse("standing business until 2027-01-31\n"
                       "where MUNI=ORILLIA\n"
                       "where  street = Gill St \n"
                       "The Orillia point correction, street by street.")
    assert v["verdict"] == "business" and v["bare"] is False and v["vault"] is None
    assert v["standing"] == {"until": "2027-01-31", "where": ["MUNI=ORILLIA", "street=Gill St"]}
    assert v["note"] == "The Orillia point correction, street by street."


def test_until_is_optional_and_the_first_line_can_carry_the_note():
    v = standing.parse("**Standing** Technical -- ARN recode again")
    assert v["verdict"] == "technical" and v["standing"]["until"] is None
    assert v["note"] == "ARN recode again" and v["standing"]["where"] == []
    v = standing.parse("standing business until 2027-01-31: Orillia again")
    assert v["standing"]["until"] == "2027-01-31" and v["note"] == "Orillia again"


def test_vault_and_rule_lines_are_picked_out_too():
    v = standing.parse("standing technical\nrule: ignore ARN\nvault: schema -- recode\nnote")
    assert v["rule"] == "ignore ARN" and v["vault"] == "schema" and v["vault_note"] == "recode"
    assert v["note"] == "note"


def test_a_standing_comment_that_cannot_be_read_is_an_error_not_silence():
    for body in ("standing", "standing bug: replayed", "standing hold", "standing business until soon",
                 "standing business until 2027-02-30", "standing business\nwhere MUNI="):
        v = standing.parse(body)
        assert "error" in v, body
    assert "YYYY-MM-DD" in standing.parse("standing business until 31/01/2027")["error"]


def test_other_comments_are_not_standing():
    assert standing.parse("business: Orillia again") is None
    assert standing.parse("standingroom only") is None
    assert standing.parse("") is None
    assert not standing.is_standing("I think a standing ruling would help")


def test_parse_verdict_reads_standing_and_it_counts_as_pending():
    v = fi.parse_verdict("standing business\nOrillia correction")
    assert v["verdict"] == "business" and v["standing"]["where"] == []
    assert "error" in fi.parse_verdict("standing business\nx", vault_only=True)
    owner = _c("standing business\nOrillia", "2026-12-04T15:00:00Z", cid="o")
    assert fi.pending_operator_comment([owner])["id"] == "o"
    stranger = _c("standing business\nOrillia", "2026-12-04T15:00:00Z", cid="x", login="eve")
    assert fi.pending_operator_comment([stranger]) is None


def test_terms_default_limits_and_past_dates():
    assert standing.terms({"until": None}, TODAY) == ("2027-03-04", None)
    assert standing.terms({"until": "2027-06-02"}, TODAY) == ("2027-06-02", None)  # 180 days
    until, err = standing.terms({"until": "2027-06-03"}, TODAY)
    assert until is None and "at most 180 days" in err and "2027-06-02" in err
    until, err = standing.terms({"until": "2026-12-03"}, TODAY)
    assert until is None and "past" in err
    assert standing.terms({"until": "2026-12-04"}, TODAY) == ("2026-12-04", None)


# ---- the ledger ----

LOC = {"slug": "simcoe", "date": "2026-12-02", "signature": "mass-modified",
       "fields": ["location"], "scope": "188 rows changed the same field set [location]"}
ADD = {"slug": "simcoe", "date": "2026-12-02", "signature": "mass-added",
       "scope": "60 added in one day"}


def _record(path, entries=(LOC,), cid="IC_1", verdict="business", where=("MUNI=ORILLIA",),
            until="2027-03-04", issue=104, day="2026-12-02"):
    return standing.record("simcoe", day, list(entries), verdict, list(where), until,
                           "Orillia point correction", issue, cid, f"https://u/{cid}",
                           "2026-12-04", path=path)


def test_record_appends_one_ruling_per_scope_and_is_idempotent(tmp_path):
    p = str(tmp_path / "standing.toml")
    made = _record(p, entries=(LOC, ADD))
    assert [r["id"] for r in made] == [1, 2]
    text = open(p, encoding="utf-8").read()
    assert text.startswith("# Standing rulings") and "\r" not in text
    (a, b) = standing.load(p)
    assert a == {"id": 1, "slug": "simcoe", "signature": "mass-modified", "fields": ["location"],
                 "verdict": "business", "where": ["MUNI=ORILLIA"], "until": "2027-03-04",
                 "note": "Orillia point correction", "created": "2026-12-04", "from_issue": 104,
                 "from_date": "2026-12-02", "from_comment_id": "IC_1",
                 "comment_url": "https://u/IC_1"}
    assert b["signature"] == "mass-added" and b["fields"] == []
    # The same comment read again (a technical waiting for Claude) appends nothing.
    assert [r["id"] for r in _record(p, entries=(LOC, ADD))] == [1, 2]
    assert open(p, encoding="utf-8").read() == text
    # A new comment appends after, without touching what is there.
    _record(p, cid="IC_2")
    after = open(p, encoding="utf-8").read()
    assert after.startswith(text) and [r["id"] for r in standing.load(p)] == [1, 2, 3]


def test_revoked_by_hand_and_expired_rulings_are_not_active(tmp_path):
    p = str(tmp_path / "standing.toml")
    _record(p)
    _record(p, cid="IC_2", until="2026-12-03")
    text = open(p, encoding="utf-8").read()
    # The documented revoke: add a line to the block by text edit.
    text = text.replace('from_comment_id = "IC_1"', 'from_comment_id = "IC_1"\nrevoked = "2026-12-05"')
    open(p, "w", encoding="utf-8", newline="\n").write(text)
    rs = standing.load(p)
    assert rs[0]["revoked"] == "2026-12-05"
    assert standing.active(rs, TODAY) == []
    assert standing.is_active({"until": "2026-12-04"}, TODAY)


# ---- matching ----

def _ruling(id_=1, fields=("location",), sig="mass-modified", verdict="business", slug="simcoe",
            from_date="2026-12-02", where=()):
    return {"id": id_, "slug": slug, "signature": sig, "fields": list(fields), "verdict": verdict,
            "where": list(where), "until": "2027-03-04", "note": "Orillia", "from_issue": 104,
            "from_date": from_date, "from_comment_id": f"IC_{id_}",
            "comment_url": f"https://u/{id_}"}


def test_cover_needs_same_city_signature_and_fieldset_on_or_after_the_origin_day():
    r = _ruling()
    day = dict(LOC, date="2026-12-05")
    assert standing.cover([day], [r], "simcoe", "2026-12-05") == [(day, [r])]
    assert standing.cover([day], [r], "york", "2026-12-05") is None
    assert standing.cover([dict(day, fields=["location", "MUNI"])], [r], "simcoe", "2026-12-05") is None
    assert standing.cover([dict(day, signature="mass-added", fields=[])], [r], "simcoe",
                          "2026-12-05") is None
    assert standing.cover([dict(day, date="2026-12-01")], [r], "simcoe", "2026-12-01") is None
    # Field order does not matter.
    r2 = _ruling(fields=("b", "a"))
    assert standing.cover([dict(day, fields=["a", "b"])], [r2], "simcoe", "2026-12-05")


def test_a_day_is_covered_only_when_every_entry_is():
    # A location ruling must not carry a mass-added riding on the same day.
    r = _ruling()
    assert standing.cover([LOC, ADD], [r], "simcoe", "2026-12-05") is None
    both = standing.cover([LOC, ADD], [r, _ruling(2, fields=(), sig="mass-added")],
                          "simcoe", "2026-12-05")
    assert [[r["id"] for r in x[1]] for x in both] == [[1], [2]]


def test_every_matching_ruling_is_a_candidate_newest_first():
    old, new = _ruling(1), _ruling(5)
    assert [r["id"] for r in standing.cover([LOC], [old, new], "simcoe", "2026-12-05")[0][1]] == [5, 1]


# ---- the checks ----

def test_vault_check():
    assert standing.check_vault(None)["ok"]
    assert standing.check_vault({"verdict": "schema"})["ok"]
    c = standing.check_vault({"verdict": None, "test": "features", "why": "1.2% rewritten"})
    assert not c["ok"] and "features: 1.2% rewritten" in c["text"]


def _row(key, props=None, street="Gill St", lat=44.6, lon=-79.4, olat=None, olon=None):
    changes = []
    if olat is not None:
        changes.append({"field": "latitude", "old": olat, "new": lat})
    if olon is not None:
        changes.append({"field": "longitude", "old": olon, "new": lon})
    return {"identity_key": key, "street": street, "latitude": lat, "longitude": lon,
            "props": json.dumps(props or {}), "changes": changes}


def test_where_matches_props_and_canonical_fields_case_insensitively():
    rows = [_row(str(i), {"MUNI": "ORILLIA"}) for i in range(19)] + [_row("x", {"MUNI": "TAY"})]
    c = standing.check_where(rows, "muni=Orillia")
    assert c["ok"] and "95.0%" in c["text"] and "19/20" in c["text"]
    rows.append(_row("y", {"MUNI": "TAY"}))
    c = standing.check_where(rows, "MUNI=ORILLIA")
    assert not c["ok"] and "19/21" in c["text"]
    assert standing.check_where(rows, "STREET=gill st")["ok"]
    assert not standing.check_where(rows, "NOSUCH=x")["ok"]


def _scatter(n, bearing=None, m=10.0):
    """n rows moved m metres: on spread bearings, or all on one."""
    out = []
    for i in range(n):
        b = math.radians(bearing if bearing is not None else i * 360 / n)
        dlat = m * math.cos(b) / 111_320
        dlon = m * math.sin(b) / (111_320 * math.cos(math.radians(44.6)))
        o = 44.6 + i * 0.001  # each its own point, as in a real datum shift
        out.append(_row(f"k{i}", lat=o + dlat, lon=-79.4 + dlon, olat=o, olon=-79.4))
    return out


def test_uniform_shift_passes_scattered_moves_and_fails_a_datum_shift():
    ratio, n, rows = standing.uniform_ratio(_scatter(40))
    assert n == rows == 40 and ratio < 0.01
    assert standing.check_uniform(_scatter(40))["ok"]
    c = standing.check_uniform(_scatter(40, bearing=135))
    assert not c["ok"] and "resultant 1.00 over 40 distinct moves" in c["text"]
    # A latitude-only move uses the row's own longitude as the old one.
    r = _row("a", lat=44.6001, olat=44.6)
    assert standing.uniform_ratio([r]) == (1.0, 1, 1)
    assert not standing.check_uniform([_row("b")])["ok"]  # nothing measurable


def test_unit_rows_riding_one_building_count_as_one_move():
    # york 11-05: one building's 208 unit rows moved together, beside a scatter.
    building = [_row(f"u{i}", lat=44.7001, lon=-79.4, olat=44.7, olon=-79.4) for i in range(208)]
    ratio, n, rows = standing.uniform_ratio(building + _scatter(20))
    assert n == 21 and rows == 228 and ratio < 0.5
    assert standing.check_uniform(building + _scatter(20))["ok"]


def test_oscillation_check():
    keys = [f"k{i}" for i in range(100)]
    assert standing.check_oscillation(keys, {"k1", "k2", "k3", "k4"})["ok"]
    c = standing.check_oscillation(keys, {f"k{i}" for i in range(5)})
    assert not c["ok"] and "5.0% of keys (5/100)" in c["text"]


def test_size_check_against_the_campaigns_business_days():
    ledger = [
        dict(LOC, date="2026-11-07", status="reviewed", verdict="business",
             scope="786 rows changed the same field set [location]"),
        dict(LOC, date="2026-11-08", status="reviewed", verdict="technical", scope="9,999 rows"),
        dict(LOC, date="2026-11-09", fields=["MUNI"], status="reviewed", verdict="business",
             scope="5,000 rows"),
        dict(LOC, date="2026-11-10", status="open", scope="4,000 rows"),
        {"slug": "york", "date": "2026-11-11", "signature": "mass-modified", "fields": ["location"],
         "status": "reviewed", "verdict": "business", "scope": "1,690 rows"},
    ]
    hist = standing.business_history(ledger, "simcoe", LOC, "2026-12-05")
    assert hist == [("2026-11-07", 786)]
    assert standing.check_size(2358, hist)["ok"]
    c = standing.check_size(2359, hist)
    assert not c["ok"] and "786 on 2026-11-07" in c["text"] and "2,358" in c["text"]
    assert not standing.check_size(10, [])["ok"]
    # The day itself is not its own precedent.
    assert standing.business_history(ledger, "simcoe", LOC, "2026-11-07") == []


# ---- the day, from a store ----

class DS:
    def __init__(self, tmp):
        self.slug = "simcoe"
        self.data_dir = str(tmp)
        self.db_path = os.path.join(str(tmp), "simcoe.db")
        self.ignore_fields = []
        self.fields = {}
        self.location_min_move_m = 0.0
        self.classes = {}


def _store(tmp, uniform=False, oscillating=0, muni_tay=0):
    """Six daily snapshots; 40 keys whose points move on the last day, some of
    which (``oscillating``) also moved location-only on day 3. One more key
    changed its street on day 3, which is not a location-only change."""
    ds = DS(tmp)
    conn = db.init_db(ds)
    for i in range(1, 7):
        conn.execute("INSERT INTO snapshots (downloaded, row_count, filename, skipped) VALUES "
                     "(?, 41, ?, 0)", (f"2026-12-0{i}T12:00:00", f"simcoe-2026-12-0{i}.geojson"))

    def ins(key, mn, mx, lat, lon, street="Gill St", muni="ORILLIA"):
        props = json.dumps({"MUNI": muni})
        conn.execute("INSERT INTO addresses VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (mn, mx, key, "1", street, None, None, lon, lat, props,
                      f"{key}-{mn}-{lat}-{lon}-{street}"))

    for i, r in enumerate(_scatter(40, bearing=135 if uniform else None)):
        k = r["identity_key"]
        muni = "TAY" if i < muni_tay else "ORILLIA"
        olat = next(c["old"] for c in r["changes"] if c["field"] == "latitude")
        if i < oscillating:
            ins(k, 1, 2, olat + 0.0002, -79.4, muni=muni)
            ins(k, 3, 5, olat, -79.4, muni=muni)
        else:
            ins(k, 1, 5, olat, -79.4, muni=muni)
        ins(k, 6, 6, r["latitude"], r["longitude"], muni=muni)
    ins("renamed", 1, 2, 44.7, -79.4, street="Old Rd")
    ins("renamed", 3, 6, 44.7, -79.4, street="New Rd")
    conn.commit()
    conn.close()
    return ds


DAY = dict(LOC, date="2026-12-06", scope="40 rows changed the same field set [location]")
HIST = [dict(LOC, date="2026-11-07", status="reviewed", verdict="business", scope="786 rows")]


def test_location_moves_before_finds_only_location_only_changes_in_the_window(tmp_path):
    ds = _store(tmp_path, oscillating=3)
    old, new, snaps, i = standing.day_pair(ds, "2026-12-06")
    keys = [f"k{n}" for n in range(40)] + ["renamed"]
    assert standing.location_moves_before(ds, keys, snaps, i) == {"k0", "k1", "k2"}
    # Outside the window (only the last 2 snapshots), day 3 is not counted.
    assert standing.location_moves_before(ds, keys, snaps, i, window=2) == set()


def test_measure_passes_a_scattered_campaign_day(tmp_path):
    ds = _store(tmp_path, oscillating=1)
    checks = standing.measure(ds, "simcoe", "2026-12-06",
                              [(DAY, _ruling(where=["MUNI=ORILLIA"]))], HIST, None)
    assert [c["check"] for c in checks] == ["vault", "where MUNI=ORILLIA", "uniform",
                                            "oscillation", "size"]
    assert all(c["ok"] for c in checks), checks
    note = standing.filing_note([(DAY, _ruling(where=["MUNI=ORILLIA"]))], checks)
    assert note.startswith("Standing ruling S-1 (business, until 2027-03-04, where MUNI=ORILLIA): "
                           "Orillia Checks passed")
    assert "100.0% of rows (40/40" in note and "2.5% of keys (1/40)" in note


@pytest.mark.parametrize("kw,vault,failed", [
    ({"uniform": True}, None, {"uniform"}),
    ({"oscillating": 2}, None, {"oscillation"}),
    ({"muni_tay": 3}, None, {"where MUNI=ORILLIA"}),
    ({}, {"verdict": None, "test": "features"}, {"vault"}),
])
def test_measure_fails_each_check(tmp_path, kw, vault, failed):
    ds = _store(tmp_path, **kw)
    checks = standing.measure(ds, "simcoe", "2026-12-06",
                              [(DAY, _ruling(where=["MUNI=ORILLIA"]))], HIST, vault)
    assert {c["check"] for c in checks if not c["ok"]} == failed


def test_measure_fails_a_giant_day_and_skips_location_checks_for_technical(tmp_path):
    ds = _store(tmp_path, uniform=True)
    small = [dict(HIST[0], scope="13 rows")]
    checks = standing.measure(ds, "simcoe", "2026-12-06", [(DAY, _ruling())], small, None)
    assert {c["check"] for c in checks if not c["ok"]} == {"size", "uniform"}
    checks = standing.measure(ds, "simcoe", "2026-12-06", [(DAY, _ruling(verdict="technical"))],
                              HIST, None)
    assert [c["check"] for c in checks] == ["vault", "size"]


def test_an_unmeasurable_day_is_not_a_failure(tmp_path):
    ds = DS(tmp_path)
    with pytest.raises(standing.Unmeasurable):
        standing.measure(ds, "simcoe", "2026-12-06", [(DAY, _ruling())], HIST, None)
    assert not os.path.exists(ds.db_path)  # and no empty store was made
    ds = _store(tmp_path)
    with pytest.raises(standing.Unmeasurable):
        standing.measure(ds, "simcoe", "2026-12-09", [(DAY, _ruling())], HIST, None)


# ---- authority: no business without the owner's ruling ----

ORIGIN = _c("standing business\nwhere MUNI=ORILLIA\nOrillia point correction",
            "2026-12-04T15:00:00Z", cid="IC_1")


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A ledger file, the owner's ruling on #104, and every GitHub write faked."""
    p = str(tmp_path / "standing.toml")
    monkeypatch.setattr(standing, "LEDGER_PATH", p)
    monkeypatch.setattr(fi, "_today", lambda: TODAY)
    w = type("W", (), {})()
    w.path, w.comments, w.relabels, w.filed = p, [], [], []
    w.cmts = {104: [ORIGIN]}
    monkeypatch.setattr(fi, "comments", lambda n: w.cmts.get(n, []))
    monkeypatch.setattr(fi, "comment", lambda n, b, mention=False: w.comments.append((n, b)))
    monkeypatch.setattr(fi, "relabel", lambda n, add=(), remove=(): w.relabels.append((n, list(add))))
    monkeypatch.setattr(fi, "ensure_labels", lambda *a, **k: None)
    monkeypatch.setattr(fi, "_vault_question_open", lambda s, d: False)
    monkeypatch.setattr(fi.flags, "review",
                        lambda *a, **k: w.filed.append((a, k)) or [("k",)])
    return w


def test_a_ruling_on_disk_traced_to_the_owner_authorizes_business(world):
    (r,) = _record(world.path)
    done, problems = fi._file(110, "simcoe", "2026-12-05", "business", None, "n", "", "", "",
                              "the operator's standing ruling S-1", standing_rulings=[r])
    assert done and not problems and world.filed[0][0][2] == "business"


def test_business_without_a_ruling_or_comment_is_still_refused(world):
    with pytest.raises(PermissionError):
        fi._file(110, "simcoe", "2026-12-05", "business", None, "n", "", "", "", "Claude")
    assert not world.filed


@pytest.mark.parametrize("break_it", ["made_up", "revoked", "expired", "other_city",
                                      "stranger", "comment_gone", "says_technical", "vault"])
def test_a_ruling_that_does_not_trace_back_is_refused(world, break_it):
    (r,) = _record(world.path, until="2026-12-03" if break_it == "expired" else "2027-03-04")
    slug, vault = "simcoe", None
    if break_it == "made_up":
        r = dict(r, from_comment_id="IC_forged")
    elif break_it == "revoked":
        with open(world.path, "a", encoding="utf-8", newline="\n") as f:
            f.write('revoked = "2026-12-04"\n')
    elif break_it == "other_city":
        slug = "york"
    elif break_it == "stranger":
        world.cmts[104] = [dict(ORIGIN, author={"login": "eve"})]
    elif break_it == "comment_gone":
        world.cmts[104] = []
    elif break_it == "says_technical":
        world.cmts[104] = [dict(ORIGIN, body="standing technical\nrecode")]
    elif break_it == "vault":
        vault = "real"
    with pytest.raises(PermissionError):
        fi._file(110, slug, "2026-12-05", "business", vault, "n", "", "", "", "x",
                 standing_rulings=[r])
    assert not world.filed


# ---- the ruling comment through apply ----

def _apply_world(monkeypatch, world, body, number=104, day="2026-12-02", entries=(LOC,)):
    owner = _c(body, "2026-12-04T15:00:00Z", cid="IC_9")
    world.cmts[number] = [owner]
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": number, "url": "u", "slug": "simcoe", "date": day,
        "labels": {"flag", "needs-triage"}, "state": "OPEN"}])
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", day): list(entries)})


def _args(**kw):
    return type("A", (), dict({"json": False}, **kw))()


def test_standing_business_files_its_day_and_records_the_ruling(monkeypatch, world):
    _apply_world(monkeypatch, world, "standing business until 2027-02-01\nwhere MUNI=ORILLIA\n"
                                     "Orillia point correction")
    fi.cmd_apply(_args())
    (r,) = standing.load(world.path)
    assert (r["id"], r["until"], r["where"], r["from_issue"], r["from_comment_id"]) == \
        (1, "2027-02-01", ["MUNI=ORILLIA"], 104, "IC_9")
    assert world.filed[0][0][:4] == ("simcoe", "2026-12-02", "business", "Orillia point correction")
    (n, said), = world.comments
    assert n == 104 and "ledger: `business`" in said
    assert "standing ruling S-1 recorded: `business` for simcoe mass-modified [location], " \
           "where MUNI=ORILLIA, until 2027-02-01" in said


def test_standing_technical_records_the_ruling_and_leaves_the_day_for_claude(monkeypatch, world):
    _apply_world(monkeypatch, world, "standing technical\nrule: ignore ARN\nARN recode again")
    fi.cmd_apply(_args())
    (r,) = standing.load(world.path)
    assert r["verdict"] == "technical" and r["until"] == "2027-03-04"
    assert not world.comments and not world.filed  # still pending: Claude makes the rule
    fi.cmd_apply(_args())                             # read again next pass
    assert len(standing.load(world.path)) == 1


@pytest.mark.parametrize("body,said", [
    ("standing business until 2027-12-31\nOrillia", "at most 180 days"),
    ("standing business until 2026-11-30\nOrillia", "past"),
    ("standing business", "needs a note"),
    ("standing bug\nreplayed", "could not read"),
])
def test_a_refused_ruling_records_and_files_nothing_and_says_why(monkeypatch, world, body, said):
    _apply_world(monkeypatch, world, body)
    fi.cmd_apply(_args())
    assert not os.path.exists(world.path) or standing.load(world.path) == []
    assert not world.filed
    (n, text), = world.comments
    assert said in text


def test_claude_filing_a_standing_technical_mentions_the_ruling(monkeypatch, world):
    _record(world.path, cid="IC_9", verdict="technical")
    world.cmts[104] = [_c("standing technical\nARN recode", "2026-12-04T15:00:00Z", cid="IC_9")]
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": 104, "slug": "simcoe", "date": "2026-12-02", "labels": {"flag"}, "state": "OPEN"}])
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", "2026-12-02"): [LOC]})
    fi.cmd_file(_args(number=104, verdict="technical", vault=None, note="ARN recode",
                      rule="ignore ARN", vault_note="", from_comment="IC_9"))
    assert "standing ruling S-1 recorded" in world.comments[-1][1]


# ---- the auto-filing pass ----

PASS = [{"check": "vault", "ok": True, "text": "vault: no anomaly row for the day"},
        {"check": "uniform", "ok": True, "text": "uniform shift: resultant 0.12 over 188 moves"}]
FAIL = [{"check": "vault", "ok": True, "text": "vault: no anomaly row for the day"},
        {"check": "size", "ok": False, "text": "size: 9,000 rows (cap ... = 2,358)"}]


def _pass_world(monkeypatch, world, checks, labels=("flag", "needs-triage"), cmts=(),
                vault=None, entries=(DAY,)):
    _record(world.path)  # S-1, from IC_1 on #104 (ORIGIN)
    world.cmts[110] = list(cmts)
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": 110, "url": "u", "slug": "simcoe", "date": "2026-12-06",
        "labels": set(labels), "state": "OPEN"}])
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", "2026-12-06"): list(entries)})
    monkeypatch.setattr(fi.flags, "load_ledger", lambda path=None: [])
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: {} if vault is None else vault)
    monkeypatch.setattr(fi, "_dataset", lambda slug: object())
    measured = []
    monkeypatch.setattr(standing, "choose", lambda ds, slug, date, cands, ledger, vrow: (
        measured.append(cands) or ([(e, rs[0]) for e, rs in cands], [dict(c) for c in checks],
                                   all(c["ok"] for c in checks))))
    return measured


def test_the_pass_files_a_covered_day_that_passes_every_check(monkeypatch, world):
    _pass_world(monkeypatch, world, PASS)
    fi.cmd_standing(None)
    (args, kw), = world.filed
    assert args[:3] == ("simcoe", "2026-12-06", "business")
    assert args[3].startswith("Standing ruling S-1 (business, until 2027-03-04, where "
                              "MUNI=ORILLIA): Orillia point correction Checks passed")
    assert "resultant 0.12" in args[3]
    (n, said), = world.comments
    assert n == 110 and "Filed by the operator's standing ruling S-1 (https://u/IC_1)" in said
    assert any("verdict:business" in add for _, add in world.relabels)


def test_a_failed_check_gets_one_reply_and_is_not_retried(monkeypatch, world):
    measured = _pass_world(monkeypatch, world, FAIL)
    fi.cmd_standing(None)
    assert not world.filed
    (n, said), = world.comments
    assert standing.CHECK_MARK in said and "**failed** size: 9,000 rows" in said
    assert "passed vault" in said
    # The next pass sees the marker: no second reply, no second measurement.
    world.cmts[110].append(_c(fi.BOT_MARK + "\n" + said, "2026-12-06T18:00:00Z", cid="b"))
    fi.cmd_standing(None)
    assert len(world.comments) == 1 and len(measured) == 1


@pytest.mark.parametrize("how", ["on-hold", "go", "pending", "unread", "vault-down",
                                 "uncovered", "verdict-filed"])
def test_the_pass_leaves_alone_what_is_not_its_to_file(monkeypatch, world, how):
    labels, cmts, entries = ["flag", "needs-triage"], [], [DAY]
    if how in ("on-hold", "go"):
        labels.append(how)
    elif how == "verdict-filed":
        labels.append("verdict:business")
    elif how == "pending":
        cmts = [_c("business: Orillia", "2026-12-06T15:00:00Z", cid="o")]
    elif how == "unread":
        cmts = [_c("hm, is this the same?", "2026-12-06T15:00:00Z", cid="o")]
    elif how == "uncovered":
        entries = [DAY, dict(ADD, date="2026-12-06")]
    _pass_world(monkeypatch, world, PASS, labels=labels, cmts=cmts, entries=entries)
    if how == "vault-down":
        monkeypatch.setattr(fi, "vault_changes", lambda days=400: None)
    fi.cmd_standing(None)
    assert not world.filed and not world.comments


def _two_rulings(monkeypatch, world, tmp_path, newer_where, older_where="MUNI=ORILLIA", **store):
    """S-1 (older) and S-2 (newer) on the same city, signature and field set,
    with different `where` lines -- york's Markham and Vaughan -- and a real
    store under the pass."""
    world.cmts[104] = [
        _c("\n".join(["standing business", f"where {older_where}", "Orillia"]),
           "2026-12-04T15:00:00Z", cid="IC_1"),
        _c("\n".join(["standing business", f"where {newer_where}", "Tay"]),
           "2026-12-04T16:00:00Z", cid="IC_2")]
    _record(world.path, cid="IC_1", where=(older_where,))
    _record(world.path, cid="IC_2", where=(newer_where,))
    world.cmts[110] = []
    ds = _store(tmp_path, **store)
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": 110, "url": "u", "slug": "simcoe", "date": "2026-12-06",
        "labels": {"flag", "needs-triage"}, "state": "OPEN"}])
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", "2026-12-06"): [DAY]})
    monkeypatch.setattr(fi.flags, "load_ledger", lambda path=None: list(HIST))
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: {})
    monkeypatch.setattr(fi, "_dataset", lambda slug: ds)
    return ds


def test_an_older_ruling_files_a_day_the_newer_one_does_not_fit(monkeypatch, world, tmp_path):
    ds = _two_rulings(monkeypatch, world, tmp_path, newer_where="MUNI=TAY")
    cands = standing.cover([DAY], standing.load(), "simcoe", "2026-12-06")
    pairs, checks, ok = standing.choose(ds, "simcoe", "2026-12-06", cands, HIST, None)
    assert ok and pairs[0][1]["id"] == 1
    fi.cmd_standing(None)
    (args, kw), = world.filed
    assert args[2] == "business" and args[3].startswith("Standing ruling S-1 ")
    assert "Filed by the operator's standing ruling S-1 (https://u/IC_1)" in world.comments[0][1]


def test_when_no_ruling_fits_the_reply_names_each_attempt(monkeypatch, world, tmp_path):
    _two_rulings(monkeypatch, world, tmp_path, newer_where="MUNI=TAY", older_where="MUNI=RAMA")
    fi.cmd_standing(None)
    assert not world.filed
    (n, said), = world.comments
    assert "Standing rulings S-1, S-2 cover this day" in said
    assert "**failed** S-2: where MUNI=TAY: 0.0% of rows" in said
    assert "**failed** S-1: where MUNI=RAMA: 0.0% of rows" in said


# ---- rulings together: york 12-18 and 12-25, Vaughan and Markham on one day ----

def test_two_rulings_together_file_a_day_neither_fits_alone(monkeypatch, world, tmp_path):
    ds = _two_rulings(monkeypatch, world, tmp_path, newer_where="MUNI=TAY")
    # Every third key, so each town's moves scatter (_scatter turns in order).
    conn = sqlite3.connect(ds.db_path)
    conn.executemany("UPDATE addresses SET props = ? WHERE identity_key = ?",
                     [(json.dumps({"MUNI": "TAY"}), f"k{i}") for i in range(0, 40, 3)])
    conn.commit()
    conn.close()
    fi.cmd_standing(None)
    (args, kw), = world.filed
    assert args[2] == "business"
    assert "Standing ruling S-1 (" in args[3] and "Standing ruling S-2 (" in args[3]
    assert "where MUNI=TAY or MUNI=ORILLIA: 100.0% of rows (40/40" in args[3]
    said = world.comments[0][1]
    assert "https://u/IC_1" in said and "https://u/IC_2" in said


def test_together_they_must_still_cover_the_day(monkeypatch, world, tmp_path):
    ds = _two_rulings(monkeypatch, world, tmp_path, newer_where="MUNI=TAY", muni_tay=15)
    conn = sqlite3.connect(ds.db_path)
    conn.execute("UPDATE addresses SET props = ? WHERE identity_key IN ('k37', 'k38', 'k39')",
                 (json.dumps({"MUNI": "RAMA"}),))
    conn.commit()
    conn.close()
    fi.cmd_standing(None)
    assert not world.filed
    assert ("**failed** S-2+S-1: where MUNI=TAY or MUNI=ORILLIA: 92.5% of rows (37/40"
            in world.comments[0][1])


def _day_rows(monkeypatch, rows):
    monkeypatch.setattr(standing, "_load_day", lambda ds, date: (
        {"added": [], "removed": [], "modified": []}, [], 1))
    monkeypatch.setattr(standing, "rows_for", lambda d, e: rows)
    monkeypatch.setattr(standing, "location_moves_before", lambda *a, **k: set())


@pytest.mark.parametrize("shifted,ok", [(12, False), (4, True)])
def test_one_towns_shift_cannot_hide_in_the_others_scatter(monkeypatch, shifted, ok):
    # 12 Tay points all moved the same way among 60 scattered Orillia ones. The
    # whole day looks scattered; Tay on its own does not. Four are too few to say.
    rows = [dict(r, props={"MUNI": "ORILLIA"}) for r in _scatter(60)]
    for i, r in enumerate(_scatter(shifted, bearing=135)):
        rows.append(dict(r, identity_key=f"t{i}", props={"MUNI": "TAY"}))
    _day_rows(monkeypatch, rows)
    assert standing.check_uniform(rows)["ok"]
    cands = [(DAY, [_ruling(2, where=["MUNI=TAY"]), _ruling(1, where=["MUNI=ORILLIA"])])]
    pairs, checks, got = standing.choose(None, "simcoe", "2026-12-06", cands, HIST, None)
    assert got is ok
    if ok:
        assert [r["id"] for _, r in pairs] == [2, 1]
    else:
        assert any(not c["ok"] and c["text"].startswith("MUNI=TAY alone, uniform shift")
                   for c in checks)


def test_only_rulings_that_agree_and_say_where_combine(monkeypatch):
    rows = [dict(r, props={"MUNI": "TAY" if i < 15 else "ORILLIA"})
            for i, r in enumerate(_scatter(40))]
    _day_rows(monkeypatch, rows)
    tay = _ruling(2, where=["MUNI=TAY"], verdict="technical")
    cands = [(DAY, [tay, _ruling(1, where=["MUNI=ORILLIA"])])]
    pairs, checks, ok = standing.choose(None, "simcoe", "2026-12-06", cands, HIST, None)
    assert not ok and not any("+" in c.get("ruling", "") for c in checks)


def test_the_pass_skips_quietly_when_the_store_cannot_answer(monkeypatch, world):
    _pass_world(monkeypatch, world, PASS)

    def boom(*a, **k):
        raise standing.Unmeasurable("no store")
    monkeypatch.setattr(standing, "choose", boom)
    fi.cmd_standing(None)
    assert not world.filed and not world.comments


def test_a_hand_edited_ruling_cannot_file_business(monkeypatch, world):
    # Someone adds a ruling to standing.toml by hand, citing a comment that is
    # not the owner's: the pass measures, passes, and _file refuses it.
    _pass_world(monkeypatch, world, PASS)
    world.cmts[104] = [dict(ORIGIN, author={"login": "eve"})]
    fi.cmd_standing(None)
    assert not world.filed and not world.comments


def test_a_technical_ruling_reuses_the_origin_days_rule(monkeypatch, world):
    world.cmts[104] = [dict(ORIGIN, body="standing technical\nrecode")]
    _pass_world(monkeypatch, world, PASS)
    open(world.path, "w").close()
    _record(world.path, verdict="technical")
    fi.cmd_standing(None)
    assert not world.filed  # the origin day has no rule filed yet
    origin = dict(LOC, status="reviewed", verdict="technical", rule="ignore ARN")
    monkeypatch.setattr(fi.flags, "load_ledger", lambda path=None: [origin])
    fi.cmd_standing(None)
    (args, kw), = world.filed
    assert args[2] == "technical" and kw["rule"] == "ignore ARN"
