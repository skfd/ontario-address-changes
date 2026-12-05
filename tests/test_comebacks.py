"""DESIGN.md §2 check 3: an address that leaves and comes back was never retired.

Judged by number, street and unit, not the city's id: a re-key in one pull is one
row compared with itself, a blink is erased, and a return after a gap reads as the
change between the row before the gap and the row after it."""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import db, diff  # noqa: E402
from src.registry import Dataset  # noqa: E402

SLUG = "_test_comebacks"


def _ds(key_field="ID"):
    return Dataset(slug=SLUG, provider="Test", data_url="x", access="static",
                   format="geojson", key_field=key_field, synth_fields=["full"],
                   fields={"number": "NUM", "street": "ST", "full": "FULL"},
                   classes={"status": ["STATUS"]})


def _feat(fid, num, st, lon=-75.0, lat=45.0, **extra):
    props = {"ID": fid, "NUM": num, "ST": st, "FULL": f"{num} {st}", **extra}
    return {"type": "Feature", "properties": props,
            "geometry": {"type": "Point", "coordinates": [lon, lat]}}


def _run(days, ds=None):
    ds = ds or _ds()
    if os.path.isdir(ds.data_dir):
        shutil.rmtree(ds.data_dir)
    diff._SPANS.clear()
    # stable rows keep each day's drop under the degraded-pull guard
    filler = [_feat(f"f{n}", str(100 + n), "Filler Rd", -76.0 - n / 100) for n in range(40)]
    for i, feats in enumerate(days, 1):
        db.import_snapshot(ds, f"snap-2026-02-{i:02d}.geojson", list(feats) + filler)
    ids = [s["id"] for s in diff.nonskipped(ds)]
    return ds, [diff.compute_diff(ds, ids[i - 1], ids[i]) for i in range(1, len(ids))]


def _cleanup(ds):
    diff._SPANS.clear()
    if os.path.isdir(ds.data_dir):
        shutil.rmtree(ds.data_dir)


def test_rekey_in_one_pull_is_one_row_and_the_id_is_not_news():
    other = _feat("9", "9", "Oak Ave", -75.9)
    ds, (d,) = _run([[_feat("1", "10", "Main St"), other],
                     [_feat("2", "10", "Main St", -75.001), other]])
    try:
        assert d["added"] == [] and d["removed"] == []
        assert [sorted({c["field"] for c in m["changes"]}) for m in d["modified"]] == \
            [["longitude"]]
        assert d["modified"][0]["comeback"] is True
    finally:
        _cleanup(ds)


def test_blink_is_erased_both_ways():
    a, b = _feat("1", "10", "Main St"), _feat("2", "12", "Main St", -75.1)
    ds, (gone, back) = _run([[a, b], [a], [a, b]])
    try:
        assert gone["removed"] == [] and back["added"] == [] and back["modified"] == []
    finally:
        _cleanup(ds)


def test_return_after_gap_reads_as_the_change_across_it():
    """barrie 2026-10-26: Pending -> gone -> Current is a status change."""
    a = _feat("1", "10", "Main St")
    pend = _feat("5", "20", "Main St", -75.2, STATUS="Pending")
    cur = _feat("6", "20", "Main St", -75.2, STATUS="Current")
    ds, (gone, back) = _run([[a, pend], [a], [a, cur]])
    try:
        assert gone["removed"] == []
        assert back["added"] == []
        assert [[(c["field"], c["old"], c["new"]) for c in m["changes"]]
                for m in back["modified"]] == [[("STATUS", "Pending", "Current")]]
    finally:
        _cleanup(ds)


def test_a_real_retirement_stays():
    a, b = _feat("1", "10", "Main St"), _feat("2", "12", "Main St", -75.1)
    ds, (d, later) = _run([[a, b], [a], [a, _feat("3", "14", "Main St", -75.3)]])
    try:
        assert [r["full"] for r in d["removed"]] == ["12 Main St"]
        assert [r["full"] for r in later["added"]] == ["14 Main St"]
    finally:
        _cleanup(ds)


def test_a_value_cleared_and_refilled_was_never_withdrawn():
    """brampton 2026-07-12 cleared a postal code that came back on 07-20."""
    a = _feat("1", "10", "Main St", POSTAL_CODE="L6W1K5")
    blank = _feat("1", "10", "Main St")
    other = _feat("2", "10", "Main St", POSTAL_CODE="L6W9Z9")
    ds, (clear, back) = _run([[a], [blank], [a]])
    try:
        assert clear["modified"] == [] and back["improved"] == [] and back["modified"] == []
    finally:
        _cleanup(ds)
    ds, (clear, back) = _run([[a], [blank], [dict(other, properties=dict(other["properties"], ID="1"))]])
    try:
        assert clear["modified"] == []
        assert [[(c["field"], c["old"], c["new"], c["kind"]) for c in m["changes"]]
                for m in back["modified"]] == [[("POSTAL_CODE", "L6W1K5", "L6W9Z9", "news")]]
        assert back["improved"] == []
    finally:
        _cleanup(ds)


def test_rows_without_an_address_are_never_paired():
    a = _feat("1", "10", "Main St")
    ds, (d,) = _run([[a, _feat("7", "", "", -75.5)], [a, _feat("8", "", "", -75.6)]])
    try:
        assert len(d["added"]) == 1 and len(d["removed"]) == 1
    finally:
        _cleanup(ds)


def test_a_fill_held_on_its_day_is_not_shown_back_in_time():
    """peel-region 2026-10-24: a HOUSESTYLE fill ruled technical stays off that day's
    page, so the address's first appearance must not say it was filled in later."""
    ds = Dataset(slug=SLUG, provider="Test", data_url="x", access="static",
                 format="geojson", key_field="ID", synth_fields=["full"],
                 fields={"number": "NUM", "street": "ST", "full": "FULL"},
                 background=["STYLE"])
    ds, _ = _run([[_feat("1", "10", "Main St")],
                  [_feat("1", "10", "Main St", STYLE="Detached")]], ds)
    try:
        snaps = diff.nonskipped(ds)
        first, day = snaps[0]["id"], diff.snap_date(snaps[1])
        key = next(k for k in diff.later_improvements(ds, ["1"], first))
        assert diff.later_improvements(ds, [key], first) == {key: [{"date": day, "field": "STYLE"}]}
        assert diff.later_improvements(ds, [key], first, held={(day, key)}) == {}
    finally:
        _cleanup(ds)
