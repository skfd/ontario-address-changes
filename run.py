"""CLI entry point for the Ontario address change tracker."""

import argparse
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from src import registry


def _record_timing(slug, seconds):
    """Append one successful per-city wall-clock sample; progress.ps1 medians
    these to estimate ETA for the cities still pending in a run."""
    path = os.path.join(os.path.dirname(__file__), "logs", "timings.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as f:
        if header:
            f.write("slug,finished_iso,seconds\n")
        f.write(f"{slug},{datetime.now().isoformat(timespec='seconds')},{seconds:.1f}\n")


def _resolve(args):
    """Return the list of datasets a command should act on."""
    if getattr(args, "all", False):
        return registry.load_all()
    if getattr(args, "city", None):
        return [registry.load(args.city)]
    sys.exit("Specify --city SLUG or --all")


def cmd_list(args):
    datasets = registry.load_all()
    print(f"{len(datasets)} dataset(s):\n")
    print(f"  {'slug':<12} {'provider':<24} {'access':<8} {'format':<10} licence")
    print(f"  {'-'*12} {'-'*24} {'-'*8} {'-'*10} {'-'*30}")
    for ds in datasets:
        print(f"  {ds.slug:<12} {ds.provider:<24} {ds.access:<8} "
              f"{ds.format:<10} {ds.license_name}")


def cmd_download(args):
    from src import fetch
    for ds in _resolve(args):
        print(f"\n=== {ds.slug} ===")
        try:
            filepath, features = fetch.fetch(ds, force=args.force)
            count = sum(1 for _ in features)  # a stream: count it, don't hold it
            print(f"  fetched {count:,} features -> {filepath}")
        except Exception as e:
            print(f"  ERROR: {e}")


def cmd_import(args):
    from src import db, fetch
    for ds in _resolve(args):
        print(f"\n=== {ds.slug} ===")
        filepath, features = fetch.fetch(ds, force=args.force)
        db.import_snapshot(ds, filepath, features)


def cmd_diff(args):
    from src import db, diff
    for ds in _resolve(args):
        print(f"\n=== {ds.slug} ===")
        diff.report_latest(ds)


def cmd_report(args):
    from src import report
    report.generate_all(_resolve(args))


def cmd_flags(args):
    """Console view of the flag ledger + regenerate logs/flags.html."""
    from src import flags, report
    ledger = flags.load_ledger()
    open_flags = [f for f in ledger if f.get("status", "open") != "reviewed"]
    if not open_flags:
        print("no open flags")
    else:
        print(f"{len(open_flags)} open flag(s):\n")
        for f in sorted(open_flags, key=lambda f: (f.get("detected", ""), f["slug"])):
            fields = f": {', '.join(f['fields'])}" if f.get("fields") else ""
            print(f"  {f['slug']:<16} {f['date']}  {f['signature']}{fields}")
            print(f"  {'':<16} {f['scope']}")
    report.generate_flags_page()


def _update_serial(datasets, args, tiers=None):
    """(done, failed, refused) -- refused is the subset of failed whose pull
    arrived and was turned away by the import guards (db.DegradedPull).
    ``tiers``: slug -> probe tier ("quick"/"short"); absent means full."""
    tiers = tiers or {}
    from src import db, diff, fetch
    done = []
    failed = []
    refused = []
    for ds in datasets:
        print(f"\n=== {ds.slug} ===")
        try:
            tier = tiers.get(ds.slug)
            if tier:
                print(f"  {tier.upper()}-PROBE {ds.slug}: {PROBE_WHY[tier]}")
                with fetch.probe_tier(tier):
                    filepath = fetch.fetch_path(ds, force=args.force)
            else:
                filepath = fetch.fetch_path(ds, force=args.force)
            # Filename check before the (expensive) full parse: a rerun of an
            # already-imported snapshot never opens the GeoJSON at all.
            if db.already_imported(ds, filepath):
                print(f"  already imported: {os.path.basename(filepath)}")
                db.record_check(ds, filepath, *fetch.latest_check(ds))
            else:
                db.import_snapshot(ds, filepath, fetch.load_features(filepath))
            diff.report_latest(ds)
            done.append(ds)
        except Exception as e:
            print(f"  ERROR ({ds.slug}): {e}")
            failed.append(ds)
            if isinstance(e, db.DegradedPull):
                refused.append(ds)
    return done, failed, refused


# Hosts that serve many tracked sources and should see one pull at a time.
# cgis.com hosts every SLIMS client (timmins, lanark and the viewer-probe
# municipalities, 2026-12-05: 7 sources, heading for ~30); each pull is a ~1 MB
# viewer page plus two whole-dataset exports. Their stores are small, so the
# size-sorted queue put them all at its tail, where six workers would have hit
# the host at once. A serial host's datasets run as one chain on one worker,
# with SERIAL_HOST_PAUSE seconds between pulls.
SERIAL_HOSTS = frozenset({"www.cgis.com", "cgis.com"})
SERIAL_HOST_PAUSE = 5


def _host(ds):
    from urllib.parse import urlsplit
    return (urlsplit(ds.data_url).hostname or "").lower()


def _parallel_tasks(queue):
    """Split a size-ordered queue into worker tasks: one list per dataset,
    except that every dataset on a SERIAL_HOSTS host joins its host's single
    chain. Chains go first: a chain of small pulls is long in total, and it
    holds only one worker."""
    chains, singles = {}, []
    for ds in queue:
        host = _host(ds)
        if host in SERIAL_HOSTS:
            chains.setdefault(host, []).append(ds)
        else:
            singles.append([ds])
    return list(chains.values()) + singles


def _update_parallel(datasets, args, tiers=None):
    """Run each city as a worker subprocess (update --city X --no-report),
    printing each city's output as a block when it finishes. Datasets on a
    SERIAL_HOSTS host run one after another on a single worker."""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor, as_completed

    # Largest DBs first so the slow cities (ottawa, brampton) start immediately.
    def db_size(ds):
        return os.path.getsize(ds.db_path) if os.path.exists(ds.db_path) else 0

    queue = sorted(datasets, key=db_size, reverse=True)
    tiers = tiers or {}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}

    def run_one(ds):
        cmd = [sys.executable, os.path.abspath(__file__),
               "update", "--city", ds.slug, "--no-report",
               "--probe", tiers.get(ds.slug, "full")]
        if args.force:
            cmd.append("--force")
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env)
        return ds, proc, time.perf_counter() - t0

    def worker(task):
        results = []
        for i, ds in enumerate(task):
            if i:
                time.sleep(SERIAL_HOST_PAUSE)
            results.append(run_one(ds))
        return results

    done = []
    failed = []
    refused = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(worker, task) for task in _parallel_tasks(queue)]
        for future in as_completed(futures):
            for ds, proc, secs in future.result():
                print(proc.stdout, end="")
                if proc.returncode == 0:
                    _record_timing(ds.slug, secs)
                    done.append(ds)
                else:
                    if proc.stderr:
                        print(proc.stderr, end="")
                    failed.append(ds)
                    if proc.returncode == EXIT_REFUSED_ONLY:
                        refused.append(ds)
    done.sort(key=lambda ds: ds.slug)
    failed.sort(key=lambda ds: ds.slug)
    return done, failed, refused


# A city whose pulls have failed this many pull days running (today included)
# is a known outage: still pulled every run, in case it is back, but it no
# longer fails the run. Three, so a source that is down over a weekend still
# reads as news on the Monday, and one that has been down since a day before
# yesterday does not redden every run until somebody re-points it
# (west-parry-sound, 2026-09-24..10-15: 21 of 22 runs exited 1, so nothing
# else that broke in those weeks could have turned the run red).
KNOWN_OUTAGE_DAYS = 3
# The exit code for "only known outages failed": the run did what it could and
# nothing new broke. daily-update.ps1 does not retry it and records 'outage'.
EXIT_OUTAGE_ONLY = 3
# The exit code for "something new failed, but only import refusals": the pull
# arrived and db.DegradedPull turned it away. The vault does not re-pull a slug
# the same day, so a retry re-imports the same file and is refused again
# (wellington was refused on all three attempts on 2026-12-01; simcoe's 503
# needed those retries that day anyway, but a refusal alone never does).
# daily-update.ps1 does not retry it, and still fails the run. A worker
# subprocess uses it too, so the parent can tell its refusals apart.
EXIT_REFUSED_ONLY = 4


PROBE_WHY = {
    "quick": "known outage, one try and one 30 s retry instead of the backoff ladder",
    "short": "already failed today, one 30 s flake retry; the 15 min outer sleep "
             "was its wait",
}


def _probe_tiers(datasets):
    """slug -> probe tier, for the cities that should not get the fetchers' full
    backoff (src/fetch.PROBE_TIERS has what each tier cuts). Every tier still
    pulls through the vault, so a failure is recorded and streaks keep counting.

    quick -- the vault's pull streak already makes it a known outage before
        today's pull (middlesex 2026-11-25..12-01, down 3-9 days: a 7.5 min
        flake ladder every attempt, for a 500 that never cleared). Only the
        vault's streak counts: a refusal streak means the pull itself works.
    short -- a pull of it already failed today, i.e. this is daily-update.ps1's
        attempt 2 or 3. It had its flake ladder on attempt 1, and the 15 min
        sleep before this attempt is the wait that lets a flake clear
        (middlesex 2026-11-23/24: attempts 2 and 3 were each one more 7.6 min
        ladder). The 15 min connection-block tier is kept for it.

    An unreadable vault gives nobody a tier: unknown is not 'known'."""
    from src import fetch
    try:
        streaks = fetch.failure_streaks()
        failed_today = fetch.failed_today()
    except Exception as e:
        print(f"  (could not read failure streaks: {e})")
        return {}
    tiers = {}
    for ds in datasets:
        if streaks.get(ds.slug, {}).get("days", 0) >= KNOWN_OUTAGE_DAYS:
            tiers[ds.slug] = "quick"
        elif ds.slug in failed_today:
            tiers[ds.slug] = "short"
    return tiers


def _refusal_days(ds):
    """Distinct days the import guard has refused this city, running (0 if not
    refused now). The vault saw those pulls succeed, so its streak misses them."""
    from src import db
    block = db.active_block(ds)
    return block["days"] if block else 0


def _split_known_outages(failed):
    """(fresh, known) -- known as ``[(ds, days)]``. A streak is the vault's run
    of failed pulls or this store's run of refused imports, whichever is longer:
    wellington's view lost its street names on 2026-11-30, every pull after was
    'done' in the vault and refused here, and without the second count it would
    have failed every run until the county fixed its layer. A crash has neither
    and stays fresh. An unreadable vault counts as no vault streak: unknown is
    not 'known'."""
    from src import fetch
    try:
        streaks = fetch.failure_streaks()
    except Exception as e:
        print(f"  (could not read failure streaks: {e})")
        streaks = {}
    fresh, known = [], []
    for ds in failed:
        days = max(streaks.get(ds.slug, {}).get("days", 0), _refusal_days(ds))
        if days >= KNOWN_OUTAGE_DAYS:
            known.append((ds, days))
        else:
            fresh.append(ds)
    return fresh, known


def cmd_update(args):
    """Fetch -> import -> diff -> report, with per-city failure isolation."""
    datasets = _resolve(args)
    paused = [ds for ds in datasets if not ds.enabled]
    if paused:
        # Not pulled at all. The pages stay as the last good pull left them,
        # which is all a failing city's pages ever show either; `report --all`
        # still renders them.
        print(f"paused (enabled = false): {', '.join(ds.slug for ds in paused)}")
        datasets = [ds for ds in datasets if ds.enabled]
    probe = getattr(args, "probe", "auto")
    if probe == "auto":
        tiers = _probe_tiers(datasets)
    elif probe == "full":
        tiers = {}
    else:
        tiers = {ds.slug: probe for ds in datasets}
    if args.jobs > 1 and len(datasets) > 1:
        done, failed, refused = _update_parallel(datasets, args, tiers)
    else:
        done, failed, refused = _update_serial(datasets, args, tiers)
    # A city that failed is not re-rendered: its pages keep whatever the last
    # good pull left there, which is all the report ever claims to show. Why it
    # failed is an operator question, answered by `addressvault report` against
    # the vault's jobs/leases -- the public report never carries it.
    if done and not args.no_report:
        from src import report
        report.generate_all(done)
    if not failed:
        return
    fresh, known = _split_known_outages(failed)
    if known:
        print("known outage (failing "
              f"{KNOWN_OUTAGE_DAYS}+ pull days, not failing the run): "
              + ", ".join(f"{ds.slug} ({days} days)" for ds, days in known))
    if fresh:
        msg = f"update failed for: {', '.join(ds.slug for ds in fresh)}"
        refused = {ds.slug for ds in refused}
        if all(ds.slug in refused for ds in fresh):
            print(msg + " (import refused; a same-day retry would refuse it again)")
            sys.exit(EXIT_REFUSED_ONLY)
        sys.exit(msg)
    sys.exit(EXIT_OUTAGE_ONLY)


def main():
    p = argparse.ArgumentParser(description="Ontario address change tracker")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_target(sp, with_force=True):
        g = sp.add_mutually_exclusive_group()
        g.add_argument("--city", help="dataset slug")
        g.add_argument("--all", action="store_true", help="all datasets")
        if with_force:
            sp.add_argument("--force", action="store_true",
                            help="re-fetch even if unchanged")

    sub.add_parser("list").set_defaults(func=cmd_list)
    sub.add_parser("flags").set_defaults(func=cmd_flags)
    add_target(sub.add_parser("download")); sub.choices["download"].set_defaults(func=cmd_download)
    add_target(sub.add_parser("import")); sub.choices["import"].set_defaults(func=cmd_import)
    add_target(sub.add_parser("diff", )); sub.choices["diff"].set_defaults(func=cmd_diff)
    add_target(sub.add_parser("report"), with_force=False); sub.choices["report"].set_defaults(func=cmd_report)
    add_target(sub.add_parser("update")); sub.choices["update"].set_defaults(func=cmd_update)
    sub.choices["update"].add_argument("--jobs", type=int, default=1,
                                       help="parallel city workers (subprocesses)")
    sub.choices["update"].add_argument("--no-report", action="store_true",
                                       help="skip site generation after updating")
    sub.choices["update"].add_argument(
        "--probe", choices=("auto", "quick", "short", "full"), default="auto",
        help="quick: one try + one 30 s retry, no connection-block waits; "
             "short: one 30 s flake retry, connection-block waits kept; full: "
             "the fetchers' normal backoff; auto (default): quick for known "
             "outages, short for cities that already failed a pull today")

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
