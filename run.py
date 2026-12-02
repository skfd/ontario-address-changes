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


def _update_serial(datasets, args):
    from src import db, diff, fetch
    done = []
    failed = []
    for ds in datasets:
        print(f"\n=== {ds.slug} ===")
        try:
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
    return done, failed


def _update_parallel(datasets, args):
    """Run each city as a worker subprocess (update --city X --no-report),
    printing each city's output as a block when it finishes."""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor, as_completed

    # Largest DBs first so the slow cities (ottawa, brampton) start immediately.
    def db_size(ds):
        return os.path.getsize(ds.db_path) if os.path.exists(ds.db_path) else 0

    queue = sorted(datasets, key=db_size, reverse=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}

    def worker(ds):
        cmd = [sys.executable, os.path.abspath(__file__),
               "update", "--city", ds.slug, "--no-report"]
        if args.force:
            cmd.append("--force")
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env)
        return ds, proc, time.perf_counter() - t0

    done = []
    failed = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(worker, ds) for ds in queue]):
            ds, proc, secs = future.result()
            print(proc.stdout, end="")
            if proc.returncode == 0:
                _record_timing(ds.slug, secs)
                done.append(ds)
            else:
                if proc.stderr:
                    print(proc.stderr, end="")
                failed.append(ds)
    done.sort(key=lambda ds: ds.slug)
    failed.sort(key=lambda ds: ds.slug)
    return done, failed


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
    if args.jobs > 1 and len(datasets) > 1:
        done, failed = _update_parallel(datasets, args)
    else:
        done, failed = _update_serial(datasets, args)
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
        sys.exit(f"update failed for: {', '.join(ds.slug for ds in fresh)}")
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

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
