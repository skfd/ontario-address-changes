"""The quick probe works by overriding the vault fetchers' retry constants in
the worker process. If the vault renames one, this must fail here, not turn
into a crash (or a slow probe) in the 11:00 run."""

import importlib

from src import fetch


def test_every_overridden_constant_exists_in_the_vault():
    for mod_name, attrs in fetch.QUICK_PROBE.items():
        mod = importlib.import_module(f"addressvault.fetch.{mod_name}")
        for attr in attrs:
            assert hasattr(mod, attr), f"addressvault.fetch.{mod_name}.{attr} is gone"


def test_quick_probe_cuts_the_ladder_and_puts_it_back():
    from addressvault.fetch import arcgis, slims, static
    before = (arcgis.FLAKE_WAITS, arcgis.RETRIES, static.RETRIES, slims.RETRIES)
    with fetch.quick_probe():
        assert arcgis.FLAKE_WAITS == (30,)
        assert arcgis.RETRIES == 0
        assert static.RETRIES == 1 and slims.RETRIES == 1
        # slims indexes its waits by attempt: one retry must still have a wait.
        assert len(slims.RETRY_WAITS) >= slims.RETRIES
    assert (arcgis.FLAKE_WAITS, arcgis.RETRIES, static.RETRIES, slims.RETRIES) == before


def test_quick_probe_restores_after_a_failed_pull():
    from addressvault.fetch import arcgis
    before = arcgis.FLAKE_WAITS
    try:
        with fetch.quick_probe():
            raise RuntimeError("arcgis error 500")
    except RuntimeError:
        pass
    assert arcgis.FLAKE_WAITS == before
