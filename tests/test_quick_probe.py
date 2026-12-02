"""The probe tiers work by overriding the vault fetchers' retry constants in
the worker process. If the vault renames one, this must fail here, not turn
into a crash (or a slow probe) in the 11:00 run -- and a real vault pull must
actually obey them, and still record the failure the outage streak counts."""

import importlib

import pytest

from src import fetch, registry


def test_every_overridden_constant_exists_in_the_vault():
    for tier, mods in fetch.PROBE_TIERS.items():
        for mod_name, attrs in mods.items():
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


def test_short_tier_keeps_the_connection_block_waits():
    from addressvault.fetch import arcgis
    before = arcgis.RETRIES
    with fetch.probe_tier("short"):
        assert arcgis.FLAKE_WAITS == (30,)
        assert arcgis.RETRIES == before
    assert arcgis.FLAKE_WAITS == (30, 60, 120, 240)


def test_quick_probe_restores_after_a_failed_pull():
    from addressvault.fetch import arcgis
    before = arcgis.FLAKE_WAITS
    with pytest.raises(RuntimeError):
        with fetch.quick_probe():
            raise RuntimeError("arcgis error 500")
    assert arcgis.FLAKE_WAITS == before


# --- through a real Vault, on a throwaway vault dir ---------------------------

@pytest.fixture
def dead_arcgis(monkeypatch, tmp_path):
    """A vault in tmp_path whose arcgis server answers every metadata call with
    middlesex's 2026-12-01 error body. Returns the list of sleeps taken."""
    from addressvault import net
    from addressvault.fetch import arcgis
    monkeypatch.setenv("ADDRESSVAULT_DIR", str(tmp_path / "vault"))
    monkeypatch.setattr(net, "wait_for_link", lambda **kw: None)

    def _meta(session, url):
        raise arcgis.ArcgisError(500, "Error invoking service")

    monkeypatch.setattr(arcgis, "_layer_meta", _meta)
    sleeps = []
    monkeypatch.setattr(arcgis.time, "sleep", sleeps.append)
    return sleeps


def _ds():
    return registry.Dataset(slug="_test_dead", provider="P",
                            data_url="https://example.invalid/arcgis/rest/services/x/MapServer/0",
                            access="arcgis", format="geojson")


@pytest.mark.parametrize("tier, waits", [
    (None, [30, 60, 120, 240]),
    ("short", [30]),
    ("quick", [30]),
])
def test_a_vault_pull_obeys_the_tier_and_still_counts(dead_arcgis, tier, waits):
    ds = _ds()
    with pytest.raises(Exception, match="arcgis error 500"):
        if tier:
            with fetch.probe_tier(tier):
                fetch.fetch_path(ds)
        else:
            fetch.fetch_path(ds)
    assert dead_arcgis == waits
    # The failed job is recorded as usual: the outage streak keeps counting,
    # and a later attempt today sees it as failed_today.
    assert fetch.failure_streaks()[ds.slug]["days"] == 1
    assert ds.slug in fetch.failed_today()
