"""DESIGN.md §2 change kinds: value groups, improvements, withdrawals, and the
holds and flags that must keep reading the same rows through them."""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import diff, flags, registry  # noqa: E402
from src.registry import Dataset  # noqa: E402

GROUPS = {"prop_code_desc": {"Condo Apartment": "Apartments",
                             "High Rise MultiResidential Apt": "Apartments",
                             "Industrial": "Industrial",
                             "Commercial Condo": "Commercial"}}


def _row(key="k1", **props):
    return {"identity_key": key, "number": "1", "street": "Main St", "unit": None,
            "full": "1 Main St", "longitude": -75.0, "latitude": 45.0,
            "props": json.dumps(props), "payload_hash": json.dumps(props)}


def _ch(old, new, **kw):
    return diff.field_changes(old, new, (), {}, groups=GROUPS, background=kw.get("bg", ()),
                              status=kw.get("st", ()))


def test_move_within_a_group_is_not_a_change():
    assert _ch(_row(PROP_CODE_DESC="Condo Apartment"),
               _row(PROP_CODE_DESC="High Rise MultiResidential Apt")) == []


def test_move_between_groups_is_news():
    ch = _ch(_row(PROP_CODE_DESC="Industrial"), _row(PROP_CODE_DESC="Commercial Condo"))
    assert [(c["field"], c["kind"]) for c in ch] == [("PROP_CODE_DESC", "news")]


def test_value_outside_every_group_is_its_own_group():
    ch = _ch(_row(PROP_CODE_DESC="Condo Apartment"), _row(PROP_CODE_DESC="Spaceport"))
    assert [c["kind"] for c in ch] == ["news"]


def test_background_fill_is_improvement_and_clear_is_withdrawal():
    fill = _ch(_row(), _row(WARD="3"), bg={"ward"})
    clear = _ch(_row(WARD="3"), _row(), bg={"ward"})
    move = _ch(_row(WARD="3"), _row(WARD="4"), bg={"ward"})
    assert [c["kind"] for c in fill] == ["improvement"]
    assert [c["kind"] for c in clear] == ["withdrawal"]
    assert [c["kind"] for c in move] == ["news"]


def test_postal_code_is_background_by_name():
    assert [c["kind"] for c in _ch(_row(), _row(POSTAL_CODE="K7L 1A1"))] == ["improvement"]


def test_status_fill_still_dropped_and_clear_withdrawn():
    assert _ch(_row(), _row(STATUS="Active"), st={"status"}) == []
    assert [c["kind"] for c in _ch(_row(STATUS="Active"), _row(), st={"status"})] == ["withdrawal"]


def test_legacy_mode_unchanged_for_positional_callers():
    old, new = _row(WARD="3"), _row()
    assert diff.field_changes(old, new, (), {}, {"ward"}, {"ward"}) == []
    assert diff.field_changes(_row(), _row(WARD="3"), (), {}, {"ward"}, {"ward"}) == []


def test_split_kinds_separates_withdrawals():
    m = dict(_row(), changes=[{"field": "street", "kind": "news", "old": "a", "new": "b"},
                              {"field": "WARD", "kind": "withdrawal", "old": "3", "new": None}],
             improvements=[])
    only = dict(_row("k2"), changes=[{"field": "WARD", "kind": "withdrawal", "old": "3", "new": None}],
                improvements=[])
    s = diff.split_kinds({"added": [], "removed": [], "modified": [m, only], "improved": []})
    assert [[c["field"] for c in r["changes"]] for r in s["modified"]] == [["street"]]
    assert sorted(r["identity_key"] for r in s["withdrawn"]) == ["k1", "k2"]
    lines = diff.quiet_lines(s["withdrawn"], "no longer published")
    assert lines[0]["text"] == "WARD no longer published for 2 addresses"


def _mod(key, news, imp=()):
    return dict(_row(key), changes=[{"field": f, "kind": "news", "old": 1, "new": 2} for f in news],
                improvements=[{"field": f, "kind": "improvement", "old": None, "new": 2} for f in imp])


def test_hold_filed_before_kinds_still_holds_and_holds_its_improvements():
    """A technical flag named [POSTAL_CODE, full] when postal fills read as news; the
    row now carries full as news and POSTAL_CODE as an improvement. It stays held,
    and so does its improvement."""
    m = _mod("k1", ["full"], ["POSTAL_CODE"])
    imp = dict(_row("k1"), changes=m["improvements"])
    lone = dict(_row("k2"), changes=[{"field": "POSTAL_CODE", "kind": "improvement",
                                      "old": None, "new": "X"}])
    held = [{"signature": "mass-modified", "fields": ["POSTAL_CODE", "full"],
             "status": "reviewed", "verdict": "technical"}]
    d, _ = flags.apply_holds({"added": [], "removed": [], "modified": [m],
                              "improved": [imp, lone]}, held)
    assert d["modified"] == []
    assert [r["identity_key"] for r in d["improved"]] == ["k2"]


def test_detect_skips_rows_a_ledger_entry_already_names():
    ds = Dataset(slug="t", provider="T", data_url="x", access="static", format="geojson")
    rows = [_mod(f"k{i}", ["full", "unit"], ["POSTAL_CODE"]) for i in range(60)]
    d = {"added": [], "removed": [], "modified": rows, "improved": []}
    assert [f["fields"] for f in flags.detect(ds, d, 1000)] == [["full", "unit"]]
    assert flags.detect(ds, d, 1000, known={("POSTAL_CODE", "full", "unit")}) == []


def test_flag_filed_before_a_prop_was_tracked_holds_rows_carrying_it():
    """toronto: [location] ruled technical before ADDRESS_CLASS_DESC was tracked. A
    point that now also changes class keeps being held; a flag filed after the prop
    was tracked saw it and matches exactly."""
    tracked = {"address_class_desc": "2026-12-05"}
    m = _mod("k1", ["ADDRESS_CLASS_DESC", "latitude", "longitude"], [])
    lone = _mod("k2", ["ADDRESS_CLASS_DESC"], [])
    d0 = {"added": [], "removed": [], "modified": [m, lone], "improved": []}
    old = [{"signature": "mass-modified", "fields": ["location"], "detected": "2026-02-12",
            "status": "reviewed", "verdict": "technical"}]
    d, _ = flags.apply_holds(d0, old, (), tracked)
    assert [r["identity_key"] for r in d["modified"]] == ["k2"]
    d, _ = flags.apply_holds(d0, old)                     # without the record: exact sets
    assert len(d["modified"]) == 2
    new = [dict(old[0], detected="2026-12-06")]
    d, _ = flags.apply_holds(d0, new, (), tracked)
    assert len(d["modified"]) == 2
    ds = Dataset(slug="t", provider="T", data_url="x", access="static", format="geojson")
    rows = [_mod(f"k{i}", ["ADDRESS_CLASS_DESC", "latitude"], []) for i in range(60)]
    dd = {"added": [], "removed": [], "modified": rows, "improved": []}
    assert flags.detect(ds, dd, 1000, known={("location",): frozenset()}) != []
    assert flags.detect(ds, dd, 1000, known={("location",): frozenset({"address_class_desc"})}) == []


def test_registry_rejects_a_bad_tracked_since_date(tmp_path):
    p = tmp_path / "x.toml"
    p.write_text('slug = "x"\nprovider = "X"\ndata_url = "u"\naccess = "static"\nformat = "geojson"\n'
                 '[tracked_since]\nNAME = "Dec 5"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        registry._parse(str(p))


def test_registry_rejects_a_value_in_two_groups(tmp_path):
    with pytest.raises(ValueError, match="in both"):
        registry._value_groups("x.toml", {"P": {"A": ["v"], "B": ["v"]}})
    assert registry._value_groups("x.toml", {"P": {"A": ["v", "w"]}}) == {"p": {"v": "A", "w": "A"}}
