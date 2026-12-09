"""run._update_parallel keeps a SERIAL_HOSTS host to one pull at a time."""
import argparse
import subprocess
import threading
import time

import run
from src import registry


def _ds(slug, url):
    return registry.Dataset(slug=slug, provider="P", data_url=url,
                            access="slims" if "cgis" in url else "arcgis",
                            format="geojson")


def _cgis(slug):
    return _ds(slug, f"https://www.cgis.com/api2/public/{slug}/geometry/1.geobuf?join=2")


def test_cgis_pulls_never_overlap_while_others_run_alongside(monkeypatch):
    lock = threading.Lock()
    live = {"cgis": 0, "all": 0}
    peak = {"cgis": 0, "all": 0}
    hosts = {}

    def _fake_run(cmd, **kw):
        slug = cmd[cmd.index("--city") + 1]
        kind = "cgis" if hosts[slug] == "www.cgis.com" else "other"
        with lock:
            live["all"] += 1
            peak["all"] = max(peak["all"], live["all"])
            if kind == "cgis":
                live["cgis"] += 1
                peak["cgis"] = max(peak["cgis"], live["cgis"])
        time.sleep(0.05)
        with lock:
            live["all"] -= 1
            if kind == "cgis":
                live["cgis"] -= 1
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", _fake_run)
    monkeypatch.setattr(run, "_record_timing", lambda *a: None)
    monkeypatch.setattr(run, "SERIAL_HOST_PAUSE", 0)
    ds = [_cgis(f"c{i}") for i in range(6)] + \
         [_ds(f"o{i}", f"https://services{i}.arcgis.com/x/FeatureServer/0") for i in range(4)]
    hosts.update({d.slug: run._host(d) for d in ds})
    args = argparse.Namespace(jobs=6, force=False, no_report=True, probe="auto")
    done, failed, refused = run._update_parallel(ds, args)
    assert sorted(d.slug for d in done) == sorted(d.slug for d in ds)
    assert failed == [] and refused == []
    assert peak["cgis"] == 1
    assert peak["all"] > 1          # the rest still ran in parallel


def test_chains_group_by_host_and_go_first():
    ds = [_ds("big", "https://a.example/0"), _cgis("t1"), _ds("mid", "https://b.example/0"),
          _cgis("t2")]
    tasks = run._parallel_tasks(ds)
    assert [[d.slug for d in t] for t in tasks] == [["t1", "t2"], ["big"], ["mid"]]
