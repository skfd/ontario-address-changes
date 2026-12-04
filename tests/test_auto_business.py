"""Auto-business: the pass files `business` itself on three classes of day when
every deterministic check passes, and the owner undoes it afterwards. The
detectors are measured on fake days; GitHub, the vault and the ledger are
faked as in test_standing.py.
"""

import json
import math
import os
import sys
from collections import Counter
from datetime import date

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import auto_business as ab  # noqa: E402
import flag_issues as fi  # noqa: E402
import standing  # noqa: E402
from src import flags  # noqa: E402

TODAY = date(2026, 12, 10)
DAYS = "2026-12-06"

LOC = {"slug": "simcoe", "date": DAYS, "signature": "mass-modified", "fields": ["location"],
       "scope": "40 rows changed the same field set [location]"}
ADD = {"slug": "simcoe", "date": DAYS, "signature": "mass-added", "scope": "60 added in one day"}
RM = {"slug": "simcoe", "date": DAYS, "signature": "mass-removed", "scope": "60 removed"}
AREA = {"slug": "simcoe", "date": DAYS, "signature": "mass-modified", "fields": ["Community"],
        "scope": "60 rows"}
HIST = [dict(LOC, date="2026-11-07", status="reviewed", verdict="business", scope="786 rows",
             note="Owner: Orillia")]


class FakeDay:
    """What evaluate_day reads from a Day, without a store."""

    def __init__(self, added=(), removed=(), modified=(), city=10_000, before=()):
        self.d = {"added": list(added), "removed": list(removed), "modified": list(modified)}
        self.city, self.date, self.ds, self.snaps, self.i = city, DAYS, None, [], 0
        self._before = before

    def before(self):
        return ({(ab._norm(n), ab._norm(s)) for n, s in self._before},
                Counter(ab._norm(s) for _, s in self._before))


@pytest.fixture(autouse=True)
def no_store(monkeypatch):
    """Oscillation reads the store; here it reads ``moved``."""
    moved = set()
    monkeypatch.setattr(ab.standing, "location_moves_before",
                        lambda ds, keys, snaps, i, window=30: set(keys) & moved)
    return moved


def _move(key, i, bearing, unit=None, olat=None, olon=-79.4, m=10.0):
    b = math.radians(bearing)
    o = 44.6 + i * 0.001 if olat is None else olat
    lat, lon = o + m * math.cos(b) / 111_320, olon + m * math.sin(b) / (111_320 * 0.71)
    return {"identity_key": key, "number": str(i), "street": "Gill St", "unit": unit,
            "latitude": lat, "longitude": lon,
            "changes": [{"field": "latitude", "old": o, "new": lat},
                        {"field": "longitude", "old": olon, "new": lon}]}


def _scatter(n, bearing=None):
    return [_move(f"k{i}", i, bearing if bearing is not None else i * 360 / n) for i in range(n)]


def _eval(day, entries, ledger=(), vault=None):
    return ab.evaluate_day(None, "simcoe", DAYS, list(entries), list(ledger), vault, day=day)


def _failed(res):
    return {c["check"] for m in res["entries"] for _, cs in m["tried"] for c in cs if not c["ok"]}


# ---- point corrections ----

def test_point_corrections_pass_a_scattered_campaign_day():
    res = _eval(FakeDay(modified=_scatter(40)), [LOC], HIST)
    assert res["ok"] and res["cls"] == "point-corrections"
    assert res["note"].startswith("[auto:point-corrections] vault: no anomaly row")
    assert "resultant 0.00 over 40 distinct moves" in res["note"]
    assert "786 on 2026-11-07" in res["note"]


@pytest.mark.parametrize("how,check", [
    ("uniform", "uniform"), ("oscillation", "oscillation"), ("giant", "size"),
    ("no-history", "size"), ("rejected-before", "track record"), ("destack", "unit de-stacking"),
])
def test_point_corrections_fail_each_check(no_store, how, check):
    rows, ledger = _scatter(40), list(HIST)
    if how == "uniform":
        rows = _scatter(40, bearing=135)
    elif how == "oscillation":
        no_store.update({"k0", "k1"})
    elif how == "giant":
        ledger = [dict(HIST[0], scope="13 rows")]
    elif how == "no-history":
        ledger = []
    elif how == "rejected-before":
        ledger.append(dict(LOC, date="2026-08-01", status="reviewed", verdict="technical",
                           scope="900 rows"))
    elif how == "destack":
        # mississauga 11-01: units stacked on one point each given their own.
        rows = [_move(f"u{i}", i, i * 360 / 40, unit=str(i), olat=44.7) for i in range(40)]
    res = _eval(FakeDay(modified=rows), [LOC], ledger)
    assert not res["ok"] and _failed(res) == {check}
    assert any(check in f or check.split()[0] in f for f in res["failed"])


def test_a_building_riding_its_point_is_not_de_stacking():
    # york 11-06 (owner: business): 208 unit rows moved together to one new point.
    building = []
    for i in range(30):
        r = _move(f"u{i}", 0, 45, unit=str(i), olat=44.7)
        building.append(r)
    hit, share = ab.stacked_unit_share(building + _scatter(20))
    assert hit == 0 and share == 0.0
    rows = [_move(f"u{i}", i, i * 360 / 30, unit=str(i), olat=44.7) for i in range(30)]
    assert ab.stacked_unit_share(rows)[0] == 30


def test_size_history_is_the_owners_and_strictly_earlier():
    later = dict(HIST[0], date="2026-12-08", scope="9,000 rows")
    auto = dict(HIST[0], date="2026-11-30", scope="9,000 rows", note="[auto:point-corrections] x")
    hist = ab.past_business(HIST + [later, auto], "simcoe", LOC, DAYS)
    assert hist == [("2026-11-07", 786)]


# ---- units listed / subdivision adds ----

def _adds(n, street="Gill St", unit=True, number=lambda i: str(i % 10)):
    return [{"identity_key": f"a{i}", "number": number(i), "street": street,
             "unit": str(i) if unit else None} for i in range(n)]


BEFORE = [(str(i), "Gill St") for i in range(20)] + [(str(i), "Main St") for i in range(500)]


def test_units_listed_passes_guelph_shaped_day():
    res = _eval(FakeDay(added=_adds(100), before=BEFORE), [ADD])
    assert res["ok"] and res["cls"] == "units-listed"
    assert "100.0% of adds (100/100) carry a unit" in res["note"]


@pytest.mark.parametrize("how,check", [
    ("few-units", "units"), ("no-base", "base address"), ("removals", "removals"),
    ("rekey", "re-key"),
])
def test_units_listed_fails_each_check(how, check):
    added, removed, before = _adds(100), [], BEFORE
    if how == "few-units":
        added = _adds(80) + _adds(20, unit=False)
    elif how == "no-base":
        before = [b for b in BEFORE if b != ("3", "Gill St")]
    elif how == "removals":
        removed = [{"number": "999", "street": "Elm St", "unit": None}] * 10
    elif how == "rekey":
        removed = [dict(r, identity_key="old") for r in added[:5]]
    res = _eval(FakeDay(added=added, removed=removed, before=before), [ADD])
    assert not res["ok"]
    units = next(cs for cls, cs in res["entries"][0]["tried"] if cls == "units-listed")
    assert {c["check"] for c in units if not c["ok"]} == {check}


def test_rekey_matching_folds_case_and_punctuation():
    # haliburton 11-14: Trapper's Trail Rd retired, TRAPPERS TRAIL RD added.
    adds = [{"number": "1", "street": "TRAPPERS TRAIL RD", "unit": None}]
    gone = [{"number": "1", "street": "Trapper's Trail Rd", "unit": ""}]
    assert ab.rekey_share(adds, gone) == (1, 1.0)


def test_subdivision_adds_pass_and_fail():
    new = [{"identity_key": f"s{i}", "number": str(i), "street": ["Oak Cres", "Elm Ct"][i % 2],
            "unit": None} for i in range(80)]
    res = _eval(FakeDay(added=new, before=BEFORE), [ADD])
    assert res["ok"] and res["cls"] == "subdivision-adds"
    # Spread over many established streets: not a subdivision.
    spread = [{"identity_key": f"s{i}", "number": str(1000 + i), "street": f"Main St {i % 9}",
               "unit": None} for i in range(80)]
    old = BEFORE + [(str(j), f"Main St {k}") for k in range(9) for j in range(20)]
    res = _eval(FakeDay(added=spread, before=old), [ADD])
    sub = next(cs for cls, cs in res["entries"][0]["tried"] if cls == "subdivision-adds")
    assert not res["ok"] and {c["check"] for c in sub if not c["ok"]} == {"streets", "new streets"}
    # A re-key of the same addresses fails too.
    res = _eval(FakeDay(added=new, removed=[dict(r) for r in new[:10]], before=BEFORE), [ADD])
    assert not res["ok"] and "re-key" in _failed(res) and "removals" in _failed(res)


# ---- the shape: which days are measured at all ----

def test_area_and_other_field_sweeps_have_no_class():
    # Area reassignment is not an auto class (owner, 2026-12-04): an owner
    # business on it becomes a [classes] boundary rule instead.
    for fields in (["Community"], ["Community", "full"], ["street"], ["full", "street"],
                   ["A", "B"], ["PROP_CODE_DESC"]):
        assert ab.candidates(dict(AREA, fields=fields)) == [], fields
    assert ab.candidates(RM) == []
    assert ab.candidates(LOC) == ["point-corrections"]
    assert ab.candidates(ADD) == ["units-listed", "subdivision-adds"]


def test_has_shape_needs_every_entry_to_fit_a_class():
    assert ab.has_shape([LOC]) and ab.has_shape([ADD]) and ab.has_shape([LOC, ADD])
    assert not ab.has_shape([])
    assert not ab.has_shape([RM])                    # barrie removals
    assert not ab.has_shape([AREA])                  # oxford Community
    assert not ab.has_shape([ADD, RM])               # haliburton
    assert not ab.has_shape([LOC, dict(AREA, fields=["PARCELID", "location"])])


def test_evaluate_day_marks_a_near_miss_only_when_the_shape_fits():
    failing = _eval(FakeDay(modified=_scatter(40, bearing=135)), [LOC], HIST)
    assert not failing["ok"] and failing["near_miss"]
    passing = _eval(FakeDay(modified=_scatter(40)), [LOC], HIST)
    assert passing["ok"] and not passing["near_miss"]
    mixed = _eval(FakeDay(modified=_scatter(40), removed=[{"number": "9", "street": "X"}] * 60),
                  [LOC, RM], HIST)
    assert not mixed["ok"] and not mixed["near_miss"]


# ---- the vault ----

GROWTH = {"test": "features", "verdict": None, "why": "+2.4% features",
          "addresses": {"net": 102, "unit": "addresses", "rewritten": 0.011}}


@pytest.mark.parametrize("row,ok,real", [
    (None, True, False),
    (dict(GROWTH, verdict="schema"), True, False),
    (GROWTH, True, True),
    (dict(GROWTH, addresses={"net": 106, "rewritten": 0.011}), False, False),   # 6% apart
    (dict(GROWTH, addresses={"net": 100, "rewritten": 0.02}), False, False),    # 2% rewritten
    (dict(GROWTH, test="churn"), False, False),
    (dict(GROWTH, addresses=None), False, False),
])
def test_vault_growth_rule_on_an_add_day(row, ok, real):
    res = _eval(FakeDay(added=_adds(100), before=BEFORE), [ADD], vault=row)
    assert res["ok"] is ok and res["vault_real"] is real


def test_an_unanswered_vault_row_blocks_a_non_add_class():
    res = _eval(FakeDay(modified=_scatter(40)), [LOC], HIST, vault=GROWTH)
    assert not res["ok"] and "only an add day" in res["failed"][-1]


# ---- mixed days ----

def test_mixed_days_are_never_auto_filed():
    # A passing location sweep with a mass removal riding along.
    res = _eval(FakeDay(modified=_scatter(40), removed=[{"number": "9", "street": "X"}] * 60),
                [LOC, RM], HIST)
    assert not res["ok"] and "mass-removed: no class covers it" in res["failed"]
    # Two entries that each pass, as different classes: still one class a day.
    res = _eval(FakeDay(modified=_scatter(40), added=_adds(100), before=BEFORE), [LOC, ADD], HIST)
    assert [m["cls"] for m in res["entries"]] == ["point-corrections", "units-listed"]
    assert not res["ok"] and any(f.startswith("one class:") for f in res["failed"])
    # A day the owner reversed once is never auto-filed again.
    res = _eval(FakeDay(modified=_scatter(40)), [dict(LOC, overrode="business [auto:x] d")], HIST)
    assert not res["ok"] and "reversed an automatic filing" in res["failed"][0]


def test_the_not_filed_reply_names_the_checks_once_marked():
    res = _eval(FakeDay(modified=_scatter(40, bearing=135)), [LOC], HIST)
    text = ab.not_filed_reply(res)
    assert text.startswith(ab.CHECK_MARK + "\nauto: not filed: mass-modified [location] as "
                           "point corrections: uniform shift: resultant 1.00")


# ---- the day, from a real store ----

class DS:
    def __init__(self, tmp):
        self.slug = "simcoe"
        self.data_dir = str(tmp)
        self.db_path = os.path.join(str(tmp), "simcoe.db")
        self.ignore_fields = []
        self.fields = {}
        self.location_min_move_m = 0.0
        self.classes = {}


def test_a_units_day_measured_from_the_store(tmp_path):
    from src import db
    ds = DS(tmp_path)
    conn = db.init_db(ds)
    for i in (1, 2, 3):
        conn.execute("INSERT INTO snapshots (downloaded, row_count, filename, skipped) VALUES "
                     "(?, 20, ?, 0)", (f"2026-12-0{i + 3}T12:00:00", f"simcoe-2026-12-0{i + 3}.geojson"))

    def ins(key, mn, mx, number, street, unit=None):
        conn.execute("INSERT INTO addresses VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (mn, mx, key, number, street, unit, None, -79.4, 44.6, "{}", key))
    for n in range(20):
        ins(f"b{n}", 1, 3, str(n), "Gill St")
    for u in range(60):  # units listed under existing addresses on the 6th
        ins(f"u{u}", 3, 3, str(u % 20), "GILL ST", unit=str(100 + u))
    conn.commit()
    conn.close()
    day = ab.Day(ds, "2026-12-06")
    assert day.city == 20 and len(day.d["added"]) == 60 and not day.d["removed"]
    pairs, streets = day.before()
    assert ("0", "gillst") in pairs and streets["gillst"] == 20
    res = ab.evaluate_day(ds, "simcoe", "2026-12-06", [ADD], [], None)
    assert res["ok"] and res["cls"] == "units-listed"
    assert "100.0% of the unit rows (60/60)" in res["note"]
    with pytest.raises(ab.Unmeasurable):
        ab.evaluate_day(ds, "simcoe", "2026-12-09", [ADD], [], None)


# ---- flags.override ----

AUTO_LEDGER = '''# header

[[flag]]
slug = "simcoe"
date = "2026-12-06"
signature = "mass-modified"
fields = ["location"]
scope = "40 rows"
detected = "2026-12-06"
status = "reviewed"
verdict = "business"
reviewed = "2026-12-06"
rule = ""
note = "[auto:point-corrections] uniform shift: resultant 0.12"

[[flag]]
slug = "york"
date = "2026-12-06"
signature = "mass-modified"
fields = ["location"]
scope = "50 rows"
detected = "2026-12-06"
status = "reviewed"
verdict = "business"
reviewed = "2026-12-06"
rule = ""
note = "Owner agreed with Claude's reading: Markham"
'''


def _auto_ledger(tmp_path):
    p = str(tmp_path / "flags.toml")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(AUTO_LEDGER)
    return p


def test_override_rewrites_only_an_automatic_business_filing(tmp_path):
    p = _auto_ledger(tmp_path)
    with pytest.raises(LookupError):  # the owner's own business is never rewritten
        flags.override("york", "2026-12-06", "technical", "n", rule="r", path=p)
    with pytest.raises(ValueError):
        flags.override("simcoe", "2026-12-06", "technical", "n", path=p)  # no rule
    with pytest.raises(ValueError):
        flags.override("simcoe", "2026-12-06", "business", "n", path=p)
    assert open(p, encoding="utf-8").read() == AUTO_LEDGER
    keys = flags.override("simcoe", "2026-12-06", "technical", "geocode jitter",
                          rule="location_min_move_m = 10", reviewed="2026-12-08", path=p)
    assert keys == [("simcoe", "2026-12-06", "mass-modified", "location")]
    e = next(f for f in flags.load_ledger(p) if f["slug"] == "simcoe")
    assert (e["status"], e["verdict"], e["reviewed"], e["rule"], e["note"]) == (
        "reviewed", "technical", "2026-12-08", "location_min_move_m = 10", "geocode jitter")
    assert e["overrode"] == "business [auto:point-corrections] 2026-12-06"
    york = next(f for f in flags.load_ledger(p) if f["slug"] == "york")
    assert york["note"] == "Owner agreed with Claude's reading: Markham"
    with pytest.raises(LookupError):  # reversed once: a person edits it from here
        flags.override("simcoe", "2026-12-06", "open", path=p)


def test_override_hold_reopens_and_a_later_verdict_files_normally(tmp_path):
    p = _auto_ledger(tmp_path)
    flags.override("simcoe", "2026-12-06", "open", "wait for the county", path=p)
    e = next(f for f in flags.load_ledger(p) if f["slug"] == "simcoe")
    assert e["status"] == "open" and "verdict" not in e and "note" not in e
    assert e["overrode"] == "business [auto:point-corrections] 2026-12-06"
    assert flags.is_held(e)
    flags.review("simcoe", "2026-12-06", "business", "county confirmed", reviewed="2026-12-09",
                 path=p)
    e = next(f for f in flags.load_ledger(p) if f["slug"] == "simcoe")
    assert e["verdict"] == "business" and e["note"] == "county confirmed"
    assert e["overrode"].startswith("business [auto:")
    assert "\r" not in open(p, encoding="utf-8", newline="").read()


# ---- the GitHub side ----

def _c(body, when, cid="c", login="skfd"):
    return {"id": cid, "body": body, "createdAt": when, "author": {"login": login},
            "url": f"https://u/{cid}"}


PASSING = {"ok": True, "cls": "point-corrections", "vault_real": False, "failed": [],
           "note": "[auto:point-corrections] measured", "city": 1000, "added": 0, "removed": 0,
           "day_checks": [{"check": "vault", "ok": True, "text": "vault: no anomaly row"}],
           "entries": [{"entry": "mass-modified [location]", "rows": 40, "cls": "point-corrections",
                        "tried": [("point-corrections", [{"check": "uniform", "ok": True,
                                                          "text": "uniform shift: 0.12"}])]}]}
FAILING = dict(PASSING, ok=False, cls=None, note="", near_miss=True,
               failed=["mass-modified [location] as point corrections: size: 9,000 rows"])


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(standing, "LEDGER_PATH", str(tmp_path / "standing.toml"))
    monkeypatch.setattr(fi, "_today", lambda: TODAY)
    w = type("W", (), {})()
    w.comments, w.relabels, w.reviewed, w.overrides, w.vaulted, w.cmts = [], [], [], [], [], {}
    w.ledger = []
    w.labels = {"flag", "needs-triage"}
    w.measured = []
    w.result = dict(PASSING)
    monkeypatch.setattr(fi, "comments", lambda n: w.cmts.get(n, []))
    monkeypatch.setattr(fi, "comment", lambda n, b, mention=False: w.comments.append((n, b)))
    monkeypatch.setattr(fi, "relabel", lambda n, add=(), remove=(): w.relabels.append(
        (n, list(add), list(remove))))
    monkeypatch.setattr(fi, "ensure_labels", lambda *a, **k: None)
    monkeypatch.setattr(fi, "_vault_question_open", lambda s, d: False)
    monkeypatch.setattr(fi.flags, "review", lambda *a, **k: w.reviewed.append((a, k)) or [("k",)])
    monkeypatch.setattr(fi.flags, "override",
                        lambda *a, **k: w.overrides.append((a, k)) or [("k",)])
    monkeypatch.setattr(fi.flags, "load_ledger", lambda path=None: list(w.ledger))
    monkeypatch.setattr(fi, "vault_review", lambda *a: w.vaulted.append(a) or "")
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: {})
    monkeypatch.setattr(fi, "_dataset", lambda slug: object())
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": 120, "url": "u", "slug": "simcoe", "date": DAYS, "labels": set(w.labels),
        "state": "OPEN"}])
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", DAYS): [LOC]})
    monkeypatch.setattr(ab, "evaluate_day", lambda *a, **k: w.measured.append(a) or dict(w.result))
    return w


def _args(**kw):
    return type("A", (), dict({"json": False, "dry_run": False}, **kw))()


def test_auto_files_a_passing_day_labels_it_and_says_how_to_undo(world):
    fi.cmd_auto(_args())
    (args, kw), = world.reviewed
    assert args[:4] == ("simcoe", DAYS, "business", "[auto:point-corrections] measured")
    (n, said), = world.comments
    assert said.startswith("Filed `business` automatically (class point corrections): ")
    assert "Publishes at the next render. To reverse, reply `technical`, `bug` or `hold` with " \
           "a note; this issue stays open 7 days for that." in said
    assert not fi._SAY_GO.search(said) and not fi._READING.search(said)
    (n, add, remove), = world.relabels
    assert set(add) == {"auto-business", "verdict:business"} and "needs-triage" in remove
    assert not world.vaulted


def test_auto_answers_the_vault_real_only_in_the_growth_case(world):
    world.result = dict(PASSING, cls="units-listed", vault_real=True,
                        day_checks=[{"check": "vault", "ok": True, "text": "vault: growth +102"}])
    fi.cmd_auto(_args())
    (slug, d, word, note), = world.vaulted
    assert word == "real" and note.startswith("[auto:units-listed] pure growth: vault: growth")
    assert "vault:real" in world.relabels[0][1]


def test_auto_says_not_filed_once_and_never_again(world):
    world.result = dict(FAILING)
    fi.cmd_auto(_args())
    assert not world.reviewed
    (n, said), = world.comments
    assert said.startswith(ab.CHECK_MARK + "\nauto: not filed: mass-modified [location] as "
                           "point corrections: size: 9,000 rows")
    world.cmts[120] = [_c(fi.BOT_MARK + "\n" + said, "2026-12-06T18:00:00Z", cid="b")]
    fi.cmd_auto(_args())
    assert len(world.comments) == 1 and len(world.measured) == 1


@pytest.mark.parametrize("entries", [
    [RM],                                                        # barrie removals
    [dict(AREA, fields=["MXCREATIONSTATE", "ROAD_TYPE", "TYPE_SHORT"])],   # durham
    [dict(AREA, fields=["PROP_CODE_DESC"])],                     # brampton
    [dict(AREA, fields=["Community"])],                          # oxford, area
    [ADD, RM],                                                   # haliburton
    [LOC, dict(AREA, fields=["PARCELID", "location"])],          # a shaped entry is not enough
])
def test_a_day_no_class_fits_is_neither_measured_nor_answered(world, monkeypatch, entries):
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("simcoe", DAYS): entries})
    world.result = dict(FAILING, near_miss=False)
    fi.cmd_auto(_args())
    fi.cmd_auto(_args(dry_run=True))
    assert not world.measured and not world.comments and not world.reviewed
    assert not world.relabels


def test_a_failed_day_that_is_not_a_near_miss_gets_no_comment(world):
    # Belt and braces: the measurement says no near miss, so no reply.
    world.result = dict(FAILING, near_miss=False)
    fi.cmd_auto(_args())
    assert len(world.measured) == 1 and not world.comments and not world.reviewed


def test_auto_dry_run_writes_nothing(world, capsys):
    fi.cmd_auto(_args(dry_run=True))
    world.result = dict(FAILING)
    fi.cmd_auto(_args(dry_run=True))
    assert not world.reviewed and not world.comments and not world.relabels
    out = capsys.readouterr().out
    assert "would file business (point-corrections)" in out and "would not file" in out


@pytest.mark.parametrize("how", ["on-hold", "go", "vault-only", "verdict-filed", "pending",
                                 "unread", "standing-failed", "ruling", "overrode", "vault-down"])
def test_auto_leaves_alone_what_is_not_its_to_file(world, monkeypatch, how):
    if how in ("on-hold", "go", "vault-only"):
        world.labels.add(how)
    elif how == "verdict-filed":
        world.labels.add("verdict:technical")
    elif how == "pending":
        world.cmts[120] = [_c("technical: jitter", "2026-12-06T15:00:00Z")]
    elif how == "unread":
        world.cmts[120] = [_c("is this the same as last week?", "2026-12-06T15:00:00Z")]
    elif how == "standing-failed":
        world.cmts[120] = [_c(fi.BOT_MARK + "\n" + standing.CHECK_MARK + "\nfailed",
                              "2026-12-06T15:00:00Z", cid="b")]
    elif how == "ruling":
        monkeypatch.setattr(standing, "load", lambda path=None: [{
            "id": 1, "slug": "simcoe", "signature": "mass-modified", "fields": ["location"],
            "verdict": "technical", "until": "2027-03-01", "from_date": "2026-12-01"}])
    elif how == "overrode":
        monkeypatch.setattr(fi, "open_ledger_days", lambda: {
            ("simcoe", DAYS): [dict(LOC, overrode="business [auto:point-corrections] x")]})
    elif how == "vault-down":
        monkeypatch.setattr(fi, "vault_changes", lambda days=400: None)
    fi.cmd_auto(_args())
    assert not world.reviewed and not world.comments and not world.measured


# ---- authority ----

def test_file_cannot_give_business_without_the_owners_comment(world):
    with pytest.raises(PermissionError):
        fi._file(120, "simcoe", DAYS, "business", None, "n", "", "", "", "Claude")
    assert not world.reviewed
    # Nor dress a technical up as an override of an automatic filing.
    with pytest.raises(PermissionError):
        fi._file(120, "simcoe", DAYS, "technical", None, "n", "r", "", "", "Claude", override=True)
    world.cmts[120] = [_c("hold: wait", "2026-12-07T10:00:00Z", cid="o")]
    with pytest.raises(PermissionError):  # the owner said hold, not technical
        fi._file(120, "simcoe", DAYS, "technical", None, "n", "r", "", "o", "Claude", override=True)
    with pytest.raises(PermissionError):
        fi._file(120, "simcoe", DAYS, "business", None, "n", "", "", "o", "Claude", override=True)
    assert not world.overrides and not world.reviewed


def test_file_auto_measures_the_day_itself_and_files_nothing_on_a_failure(world):
    world.result = dict(FAILING)
    res, done, problems = fi._file_auto(120, "simcoe", DAYS, object(), {})
    assert not res["ok"] and not done and not world.reviewed
    args = world.measured[0]
    assert args[1:4] == ("simcoe", DAYS, [LOC])  # entries from the ledger, not the caller
    world.result = dict(PASSING)
    res, done, problems = fi._file_auto(120, "simcoe", DAYS, object(), {})
    assert done == ["ledger: `business` on 1 entry"] and world.reviewed[0][0][2] == "business"


def test_the_file_command_has_no_way_to_skip_the_checks():
    with pytest.raises(SystemExit):  # no such flag
        fi.main(["file", "120", "--verdict", "business", "--note", "n", "--auto"])
    src = open(os.path.join(ROOT, "tools", "flag_issues.py"), encoding="utf-8").read()
    assert src.count("flags.review(slug, date, \"business\"") == 1  # _file_auto alone


# ---- undo through apply and file ----

AUTO_FILED = _c(fi.BOT_MARK + "\nFiled `business` automatically (class point corrections): x",
                "2026-12-06T17:05:00Z", cid="bot")


def _undo_world(world, body):
    world.labels = {"flag", "auto-business", "verdict:business", "city:simcoe"}
    world.cmts[120] = [AUTO_FILED, _c(body, "2026-12-07T10:00:00Z", cid="o")]


def test_hold_on_an_automatic_filing_reopens_the_day(world):
    _undo_world(world, "hold: the county has not confirmed this")
    fi.cmd_apply(_args())
    (args, kw), = world.overrides
    assert args == ("simcoe", DAYS, "open")
    (n, said), = world.comments
    assert fi.AUTO_UNDONE_MARK in said and "leaves the site" in said
    (n, add, remove), = world.relabels
    assert add == ["on-hold"] and {"auto-business", "verdict:business"} <= set(remove)
    assert not world.reviewed


def test_technical_on_an_automatic_filing_goes_to_claude_with_override(world, capsys):
    _undo_world(world, "technical: geocode jitter\nrule: floor at 10 m")
    fi.cmd_apply(_args(json=True))
    assert not world.overrides and not world.comments
    left = json.loads(capsys.readouterr().out.split("\napply:")[0])
    assert left[0]["override"] is True and left[0]["verdict"] == "technical"
    # Claude's `file` then reverses it through flags.override, from that comment.
    fi.cmd_file(_args(number=120, verdict="technical", vault=None, note="geocode jitter",
                      rule="location_min_move_m = 10", vault_note="", from_comment="o"))
    (args, kw), = world.overrides
    assert args[:4] == ("simcoe", DAYS, "technical", "geocode jitter")
    assert "reversing the automatic `business`" in world.comments[-1][1]
    assert {"auto-business", "verdict:business"} <= set(world.relabels[-1][2])
    assert not world.reviewed


def test_file_refuses_to_reverse_without_the_owners_comment(world):
    _undo_world(world, "technical: jitter")
    with pytest.raises(SystemExit):
        fi.cmd_file(_args(number=120, verdict="technical", vault=None, note="n", rule="r",
                          vault_note="", from_comment=""))
    assert not world.overrides


def test_business_on_an_automatic_filing_confirms_it(world):
    _undo_world(world, "business")
    fi.cmd_apply(_args())
    assert not world.reviewed and not world.overrides
    (n, said), = world.comments
    assert fi.AUTO_CONFIRMED_MARK in said and "closes at the next publish" in said


# ---- publish: 7 days open for the undo ----

AUTO_ENTRY = dict(LOC, status="reviewed", verdict="business", reviewed="2026-12-06",
                  note="[auto:point-corrections] measured")


def _publish(world, monkeypatch, today, cmts=(), rerender=(), labels=None, open_days=None,
             render_rc=0):
    world.labels = labels or {"flag", "auto-business", "verdict:business"}
    world.ledger = [AUTO_ENTRY]
    world.cmts[120] = list(cmts)
    monkeypatch.setattr(fi, "_today", lambda: today)
    monkeypatch.setattr(fi, "open_ledger_days", lambda: dict(open_days or {}))
    monkeypatch.setattr(fi, "_reviewed_days", lambda: {("simcoe", DAYS)})
    monkeypatch.setattr(fi, "_uncommitted_ledger_slugs", lambda: set(rerender))
    calls = {"gh": [], "git": [], "render": []}
    monkeypatch.setattr(fi, "gh", lambda *a, **k: calls["gh"].append(a) or "")
    monkeypatch.setattr(fi, "_git", lambda *a: calls["git"].append(a) or "sha")

    class P:
        returncode = 1  # "git diff --cached --quiet": something staged
        stdout = stderr = ""

    def run(cmd, **k):
        if "run.py" in cmd:
            calls["render"].append(cmd[-1])
            return type("R", (), {"returncode": render_rc, "stdout": "", "stderr": "boom"})()
        return P()
    monkeypatch.setattr(fi.subprocess, "run", run)
    fi.cmd_publish(None)
    return calls


def _closed(calls):
    return any(a[:2] == ("issue", "close") for a in calls["gh"])


def test_publish_renders_an_automatic_filing_once_and_keeps_it_open_7_days(world, monkeypatch):
    calls = _publish(world, monkeypatch, date(2026, 12, 6))
    assert calls["render"] == ["simcoe"] and not _closed(calls)
    (n, said), = world.comments
    assert said.startswith(fi.AUTO_PUBLISHED_MARK) and "Published in" in said
    assert "stays open until 2026-12-13" in said
    published = _c(fi.BOT_MARK + "\n" + said, "2026-12-06T17:30:00Z", cid="p")
    # Inside the window: no render, no comment, no close.
    calls = _publish(world, monkeypatch, date(2026, 12, 12), cmts=[published])
    assert not calls["render"] and not _closed(calls) and len(world.comments) == 1
    # The first pass after it: closed, nothing re-rendered.
    calls = _publish(world, monkeypatch, date(2026, 12, 13), cmts=[published])
    assert not calls["render"] and _closed(calls)
    assert "7 days passed with no undo" in world.comments[-1][1]


def test_publish_closes_a_confirmed_automatic_filing_at_once(world, monkeypatch):
    published = _c(fi.BOT_MARK + "\n" + fi.AUTO_PUBLISHED_MARK + "\nPublished",
                   "2026-12-06T17:30:00Z", cid="p")
    confirmed = _c(fi.BOT_MARK + "\n" + fi.AUTO_CONFIRMED_MARK + "\nConfirmed",
                   "2026-12-07T07:01:00Z", cid="k")
    calls = _publish(world, monkeypatch, date(2026, 12, 7), cmts=[published, confirmed])
    assert _closed(calls) and not calls["render"]


def test_publish_rerenders_a_city_whose_day_a_hold_reopened(world, monkeypatch):
    # After `hold` the day is open again: no issue is answered, but the city's
    # pages must drop the events.
    calls = _publish(world, monkeypatch, date(2026, 12, 7), rerender={"simcoe"},
                     labels={"flag", "on-hold"}, open_days={("simcoe", DAYS): [LOC]})
    assert calls["render"] == ["simcoe"]
    commit = next(a for a in calls["git"] if a[0] == "commit")
    assert "simcoe (re-rendered)" in commit[2]
    assert not _closed(calls)


def test_a_failed_render_of_a_reopened_day_commits_nothing(world, monkeypatch):
    # Committing would bury the override's diff and the day would stay published.
    calls = _publish(world, monkeypatch, date(2026, 12, 7), rerender={"simcoe"},
                     labels={"flag", "on-hold"}, open_days={("simcoe", DAYS): [LOC]},
                     render_rc=1)
    assert calls["render"] == ["simcoe"] and not calls["git"] and not world.comments


def test_only_an_uncommitted_override_asks_for_a_rerender(world, monkeypatch):
    def entry_toml(e):
        return "[[flag]]\n" + "\n".join(f"{k} = {json.dumps(v)}" for k, v in e.items()) + "\n"
    before = dict(LOC, detected="2026-12-06", status="reviewed", verdict="business")
    head = {"text": entry_toml(before)}
    monkeypatch.setattr(fi, "_git", lambda *a: head["text"] if a == ("show", "HEAD:flags.toml")
                        else "")
    new_open = dict(LOC, slug="york", detected="2026-12-07", status="open")
    world.ledger = [before, new_open]
    assert fi._uncommitted_ledger_slugs() == set()  # a new open flag is not a reason
    held = dict(LOC, detected="2026-12-06", status="open",
                overrode="business [auto:point-corrections] 2026-12-06")
    world.ledger = [held, new_open]
    assert fi._uncommitted_ledger_slugs() == {"simcoe"}
    head["text"] = entry_toml(held)  # committed: quiet again
    assert fi._uncommitted_ledger_slugs() == set()


def test_the_footer_and_guide_explain_auto_business():
    full = fi._how_to_answer(vault_flagged=True, vault_only=False)
    assert "`auto-business`" in full and len(full.strip().splitlines()) <= 16
    guide = open(os.path.join(ROOT, "FLAGS-GUIDE.md"), encoding="utf-8").read()
    assert "## Claude files some business days itself" in guide
    for word in ("Point corrections", "Units listed", "Subdivision adds", "near miss",
                 "Boundary Changes", "overrode", "7 days", "auto: not filed"):
        assert word in guide, word
