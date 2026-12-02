"""A source that has been down for days must not fail every run: the exit code
has to keep meaning "something new broke" (west-parry-sound, 2026-09-24..10-15,
reddened 21 of 22 runs)."""

import argparse

import pytest

import run
from src import fetch, registry


def _ds(slug, **kw):
    return registry.Dataset(slug=slug, provider="P", data_url="http://x/0",
                            access="arcgis", format="geojson", **kw)


def _args(**kw):
    return argparse.Namespace(**{"jobs": 1, "force": False, "no_report": True,
                                 "probe": "auto", **kw})


def _run(monkeypatch, datasets, failing, streaks, refused=None, rejected=(),
         quick_seen=None, **args):
    """``refused``: the store's refusal-day streaks. ``rejected``: slugs whose
    import the guard turns away in this run (db.DegradedPull)."""
    monkeypatch.setattr(run, "_resolve", lambda a: datasets)
    monkeypatch.setattr(fetch, "failure_streaks", lambda: streaks)
    # Never read the real stores: these slugs are real cities.
    monkeypatch.setattr(run, "_refusal_days", lambda ds: (refused or {}).get(ds.slug, 0))
    seen = []

    def _serial(ds_list, args, quick=frozenset()):
        seen.extend(d.slug for d in ds_list)
        if quick_seen is not None:
            quick_seen.update(quick)
        failed = [d for d in ds_list if d.slug in failing]
        return ([d for d in ds_list if d.slug not in failing], failed,
                [d for d in failed if d.slug in rejected])

    monkeypatch.setattr(run, "_update_serial", _serial)
    with pytest.raises(SystemExit) as e:
        run.cmd_update(_args(**args))
        raise SystemExit(0)
    return e.value.code, seen


def test_only_a_known_outage_failed(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("wps"), _ds("guelph")], {"wps"},
                   {"wps": {"days": 15}})
    assert code == run.EXIT_OUTAGE_ONLY


def test_a_fresh_failure_still_fails_the_run(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("wps"), _ds("guelph")], {"wps", "guelph"},
                   {"wps": {"days": 15}, "guelph": {"days": 1}})
    assert code == "update failed for: guelph"


def test_two_days_down_is_still_news(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("simcoe")], {"simcoe"}, {"simcoe": {"days": 2}})
    assert code == "update failed for: simcoe"


def test_a_failure_outside_the_vault_has_no_streak(monkeypatch):
    # A crash fails the city with every vault pull 'done' and nothing refused.
    code, _ = _run(monkeypatch, [_ds("york")], {"york"}, {})
    assert code == "update failed for: york"


def test_a_refusal_streak_ages_into_a_known_outage(monkeypatch):
    # wellington 2026-12-01: every vault pull 'done', every import refused.
    code, _ = _run(monkeypatch, [_ds("wellington")], {"wellington"}, {},
                   refused={"wellington": 3})
    assert code == run.EXIT_OUTAGE_ONLY


def test_a_young_refusal_is_still_news(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("wellington")], {"wellington"}, {},
                   refused={"wellington": 2})
    assert code == "update failed for: wellington"


def test_an_unreadable_vault_counts_nothing_as_known(monkeypatch):
    monkeypatch.setattr(run, "_resolve", lambda a: [_ds("wps")])
    monkeypatch.setattr(run, "_refusal_days", lambda ds: 0)

    def _boom():
        raise RuntimeError("ADDRESSVAULT_DIR not set")

    monkeypatch.setattr(fetch, "failure_streaks", _boom)
    monkeypatch.setattr(run, "_update_serial", lambda l, a, q=(): ([], list(l), []))
    with pytest.raises(SystemExit) as e:
        run.cmd_update(_args())
    assert e.value.code == "update failed for: wps"


def test_a_paused_source_is_not_pulled(monkeypatch):
    code, seen = _run(monkeypatch, [_ds("wps", enabled=False), _ds("guelph")],
                      set(), {})
    assert code == 0
    assert seen == ["guelph"]


def test_enabled_defaults_on_and_parses_from_toml(tmp_path):
    assert all(ds.enabled for ds in registry.load_all())
    p = tmp_path / "wps.toml"
    p.write_text(chr(10).join([
        'slug = "wps"', 'provider = "P"', 'data_url = "http://x/0"',
        'access = "arcgis"', 'format = "geojson"', "enabled = false", ""]))
    assert registry._parse(str(p)).enabled is False


# --- a refusal is not worth a same-day retry (2026-12-02) ----------------------

def test_a_fresh_refusal_alone_says_do_not_retry(monkeypatch):
    # wellington 2026-12-01, refusal day 2: refused on all three attempts.
    code, _ = _run(monkeypatch, [_ds("wellington"), _ds("guelph")], {"wellington"},
                   {}, refused={"wellington": 2}, rejected={"wellington"})
    assert code == run.EXIT_REFUSED_ONLY


def test_a_refusal_beside_a_transient_failure_still_retries(monkeypatch):
    # simcoe's 503 cleared on attempt 3 that same day: the retry is worth it.
    code, _ = _run(monkeypatch, [_ds("wellington"), _ds("simcoe")],
                   {"wellington", "simcoe"}, {"simcoe": {"days": 1}},
                   refused={"wellington": 2}, rejected={"wellington"})
    assert code == "update failed for: wellington, simcoe"


def test_a_refusal_beside_a_known_outage_says_do_not_retry(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("wellington"), _ds("middlesex")],
                   {"wellington", "middlesex"}, {"middlesex": {"days": 9}},
                   refused={"wellington": 2}, rejected={"wellington"})
    assert code == run.EXIT_REFUSED_ONLY


def test_an_aged_refusal_is_still_an_outage_not_a_refusal(monkeypatch):
    code, _ = _run(monkeypatch, [_ds("wellington")], {"wellington"}, {},
                   refused={"wellington": 3}, rejected={"wellington"})
    assert code == run.EXIT_OUTAGE_ONLY


# --- a known outage gets one quick probe, not the backoff ladder ----------------

def test_a_known_outage_is_probed_quickly(monkeypatch):
    quick = set()
    _run(monkeypatch, [_ds("middlesex"), _ds("simcoe"), _ds("guelph")],
         set(), {"middlesex": {"days": 9}, "simcoe": {"days": 2}},
         quick_seen=quick)
    assert quick == {"middlesex"}


def test_a_refusal_streak_does_not_make_the_pull_quick(monkeypatch):
    # wellington's pulls succeed; only its import is refused.
    quick = set()
    _run(monkeypatch, [_ds("wellington")], set(), {}, refused={"wellington": 5},
         quick_seen=quick)
    assert quick == set()


def test_probe_flag_overrides_the_streak(monkeypatch):
    quick = set()
    _run(monkeypatch, [_ds("guelph")], set(), {}, quick_seen=quick, probe="quick")
    assert quick == {"guelph"}
    quick.clear()
    _run(monkeypatch, [_ds("middlesex")], set(), {"middlesex": {"days": 9}},
         quick_seen=quick, probe="full")
    assert quick == set()


def test_an_unreadable_vault_probes_nobody_quickly(monkeypatch):
    def _boom():
        raise RuntimeError("ADDRESSVAULT_DIR not set")
    monkeypatch.setattr(fetch, "failure_streaks", _boom)
    assert run._quick_probe_slugs([_ds("middlesex")]) == frozenset()


def test_parallel_workers_get_their_probe_and_report_refusals(monkeypatch):
    import subprocess
    calls = {}
    codes = {"middlesex": 1, "wellington": run.EXIT_REFUSED_ONLY, "guelph": 0}

    def _fake_run(cmd, **kw):
        slug = cmd[cmd.index("--city") + 1]
        calls[slug] = cmd[cmd.index("--probe") + 1]
        return subprocess.CompletedProcess(cmd, codes[slug], stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", _fake_run)
    monkeypatch.setattr(run, "_record_timing", lambda *a: None)
    ds = [_ds("middlesex"), _ds("wellington"), _ds("guelph")]
    done, failed, refused = run._update_parallel(ds, _args(jobs=3),
                                                 frozenset({"middlesex"}))
    assert calls == {"middlesex": "quick", "wellington": "full", "guelph": "full"}
    assert [d.slug for d in done] == ["guelph"]
    assert [d.slug for d in failed] == ["middlesex", "wellington"]
    assert [d.slug for d in refused] == ["wellington"]


def test_serial_marks_a_guard_refusal_apart_from_a_fetch_error(monkeypatch):
    from src import db, diff
    ds = [_ds("wellington"), _ds("simcoe")]

    def _path(d, force=False):
        if d.slug == "simcoe":
            raise RuntimeError("503 Server Error")
        return "wellington-2026-12-01.geojson"

    def _import(d, path, feats):
        raise db.DegradedPull("'street' populated on 0 rows")

    monkeypatch.setattr(fetch, "fetch_path", _path)
    monkeypatch.setattr(fetch, "load_features", lambda p: iter(()))
    monkeypatch.setattr(db, "already_imported", lambda d, p: False)
    monkeypatch.setattr(db, "import_snapshot", _import)
    monkeypatch.setattr(diff, "report_latest", lambda d: None)
    done, failed, refused = run._update_serial(ds, _args())
    assert done == []
    assert [d.slug for d in failed] == ["wellington", "simcoe"]
    assert [d.slug for d in refused] == ["wellington"]
