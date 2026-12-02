"""Fetch dispatch -> address-vault.

The tracker no longer pulls city sites directly. ``fetch`` pulls the dataset's
latest snapshot through address-vault (the central tiered store) and returns the
same ``(filepath, features)`` contract the importer and diff expect: the saved
GeoJSON path plus an iterator over its features (EPSG:4326), streamed one at a
time rather than parsed whole. The dataset's
data-source keys are byte-compatible with the vault's Source, so it is seeded
straight from the dataset config.

Requires ADDRESSVAULT_DIR to point at the vault folder.
"""

import json
from contextlib import contextmanager
from itertools import islice

import ijson


def _vault(ds):
    from addressvault import Source, Vault
    # link_wait=False: the vault would otherwise wait an offline or metered link
    # out in 15-min cycles until its 22:30 cutoff, inside each of the six
    # parallel city workers. daily-update.ps1 already owns that decision -- it
    # gates on Test-Online/Test-Metered and retries three times -- so the pull
    # should fail fast and let the outer loop schedule the next attempt.
    v = Vault(link_wait=False)  # uses ADDRESSVAULT_DIR
    v.add_source(Source(
        slug=ds.slug, provider=ds.provider, data_url=ds.data_url,
        access=ds.access, format=ds.format, source_crs=ds.source_crs,
        fields=ds.fields, license_name=ds.license_name,
    ))
    return v


def fetch_path(ds, force=False):
    """Pull (or reuse) the latest snapshot and return its hot path, unparsed.
    Lets callers check "already imported" by filename before paying for a
    full parse of the (possibly ~590 MB) GeoJSON."""
    from addressvault import Archived
    v = _vault(ds)
    # wait=True: coalesce onto an in-flight pull of this slug rather than erroring
    # or starting a duplicate download.
    v.pull(ds.slug, force=force, wait=True)
    try:
        return v.path(ds.slug, "latest")
    except Archived:  # latest is an unchanged day pointing at a cold canonical
        v.thaw(ds.slug, v.snapshot(ds.slug, "latest").date, wait=True)
        return v.path(ds.slug, "latest")


# What each probe tier (run._probe_tiers picks one per city) overrides in the
# vault's fetchers. Module constants, read at call time, so setting them in this
# (per-city worker) process is enough. Done here rather than as a vault option
# to keep the change inside this repo; a rename in the vault fails
# tests/test_quick_probe.py instead of silently probing slowly.
#   quick -- known outages: one try plus one 30 s retry, and no 15 min
#            connection-block waits. The cost: a recovering source gets a weaker
#            pull too -- a mid-pull block fails at once instead of resuming, and
#            the count probe falls back to "unverified" after one flake, not
#            four (the import guards still catch a short pull).
#   short -- failed earlier today: one 30 s flake retry; the connection-block
#            tier (ottawa's F5, resumable) is kept.
PROBE_TIERS = {
    "quick": {
        "arcgis": {"FLAKE_WAITS": (30,), "RETRIES": 0},
        "static": {"RETRIES": 1},
        "slims": {"RETRIES": 1},
    },
    "short": {
        "arcgis": {"FLAKE_WAITS": (30,)},
    },
}


def quick_probe():
    return probe_tier("quick")


@contextmanager
def probe_tier(tier):
    """Run a pull with the vault's retry tiers cut down as PROBE_TIERS[tier]
    says: for a source where the full ladder (7.5 min of flake waits, or
    3 x 15 min for a connection that will not open) only lengthens every run it
    fails in. A recovered source still answers the probe."""
    import importlib
    saved = []
    try:
        for mod_name, attrs in PROBE_TIERS[tier].items():
            mod = importlib.import_module(f"addressvault.fetch.{mod_name}")
            for attr, value in attrs.items():
                saved.append((mod, attr, getattr(mod, attr)))
                setattr(mod, attr, value)
        yield
    finally:
        for mod, attr, value in reversed(saved):
            setattr(mod, attr, value)


def latest_check(ds):
    """(date, local fetch time) of the vault's newest pull for this dataset.

    Differs from the date in ``fetch_path``'s filename on an unchanged day,
    which resolves to the file the content last changed in."""
    from datetime import datetime
    snap = _vault(ds).snapshot(ds.slug, "latest")
    fetched = (datetime.fromisoformat(snap.fetched_at).astimezone().replace(tzinfo=None)
               if snap.fetched_at else datetime.now())
    return snap.date, fetched.isoformat()


def failure_streaks():
    """``slug -> {"days", "since", "last_good", "detail"}`` from the vault: every
    city whose latest pull day failed, and for how many pull days in a row."""
    from addressvault import Vault
    return Vault(link_wait=False).cat.failure_streaks()


def failed_today(today=None):
    """Slugs with a failed vault pull dated today: daily-update.ps1's earlier
    attempts. The vault dates jobs by ``date.today()``, as here."""
    from datetime import date
    from addressvault import Vault
    day = today or date.today().isoformat()
    rows = Vault(link_wait=False).cat.conn.execute(
        "SELECT DISTINCT slug FROM jobs WHERE kind='pull' AND date=? AND state='failed'",
        (day,))
    return {r[0] for r in rows}


def load_features(path):
    """Stream the features of a GeoJSON FeatureCollection, one at a time.

    An iterator, not a list: one pass only. A caller that needs ``len``,
    indexing or a second pass must wrap it in ``list()``. Nothing but
    ``features`` is read from the collection (no caller wants ``crs`` etc.).

    Values come out exactly as ``json.load`` would give them -- they feed the
    payload and content hashes, so any drift is a phantom mass event.
    ``use_float=True`` keeps ijson from yielding ``Decimal`` for non-integers.
    Where yajl refuses what ``json.load`` accepts (NaN/Infinity, integers past
    int64, float overflow) the file is re-read with ``json.load`` for the rest,
    so those come out identical too, just without the memory saving. The one
    silent difference left is a lone *high* surrogate escape (a backslash-u
    D800..DBFF with no low half), which yajl turns into ``?`` (a lone low one
    raises, so it falls back like the rest); none of the 227
    hot vault pulls carries a surrogate escape at all (2026-10-23).
    """
    done = 0
    try:
        with open(path, "rb") as f:
            for feat in ijson.items(f, "features.item", use_float=True):
                yield feat
                done += 1
    except ijson.JSONError:
        with open(path, encoding="utf-8") as f:
            features = json.load(f).get("features", [])
        yield from islice(features, done, None)


def fetch(ds, force=False):
    path = fetch_path(ds, force=force)
    return path, load_features(path)
