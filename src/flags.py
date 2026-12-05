"""Event-level flags: algorithmic suspicion, a reviewable ledger, render holds.

The public site publishes on positive identification. A change event that looks
like one upstream sweep rather than city activity — a mass add, a mass removal,
or many rows changing the same field the same way — is *held* off the public
pages until a review files a verdict in flags.toml. Business verdicts publish
(retroactively, since pages are derived from the store); technical and bug
verdicts hold permanently. An open flag holds too: absence of review is not a
clean bill of health.

The discriminator is homogeneity. Real city activity is heterogeneous — a
subdivision here, a renumbering there, mixed streets and mixed fields. Upstream
sweeps are uniform: one field recoded across thousands of rows, a replayed
batch, a bulk re-geocode. Every fabricated story this project has published
(Brant's replayed batch, Renfrew's address restyle, the projected-coords days)
was homogeneous; no genuine one was.

Detection runs inside report generation, so a full re-render retroactively
flags historical days too. The ledger is append-only from this side: reviews
edit flags.toml by hand (or via the review-flags skill), the pipeline never
rewrites an existing entry -- with one exception: ``override`` reverses a
business verdict the auto pass filed (note ``[auto:<class>]``, see
tools/auto_business.py) at the owner's word, keeping it as ``overrode``.
"""

import json
import os
import re
import tomllib
from collections import Counter
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(__file__))
LEDGER_PATH = os.path.join(ROOT_DIR, "flags.toml")

# A sweep must be big in absolute terms AND big for this city (or dominate the
# day's modifications) to flag. Calibrated against the record: the largest real
# day-over-day add on file is well under 1% of a city, while Brant's replayed
# batch was +5.2%; ordinary field churn stays far below 50 same-shaped rows.
FLAG_MIN_ROWS = 50
FLAG_MIN_CITY_SHARE = 0.01     # of the previous snapshot's row count
FLAG_MIN_SECTION_SHARE = 0.25  # of the day's modified rows (mass-modified only)

VERDICTS = ("business", "technical", "bug")
# DESIGN.md §3's words for the same verdicts, accepted on input and filed as the
# ledger's own (news = business, not a change = technical).
VERDICT_ALIASES = {"news": "business", "not a change": "technical",
                   "not-a-change": "technical"}

_HEADER = """\
# Flag ledger: change events held off the public site pending review.
#
# The pipeline appends entries with status = "open" (see src/flags.py for the
# signatures). A review closes one by editing it in place:
#
#   status  = "reviewed"
#   verdict = "business"   the city really changed -> the event publishes
#           | "technical"  the feed changed, the city didn't -> held forever;
#                          `rule` must name the config change that prevents
#                          the same flag recurring (ignore_fields, [classes])
#           | "bug"        the data is wrong -> held forever; `rule` names the
#                          vault verdict / store repair that resolved it
#   reviewed = "YYYY-MM-DD"
#   rule     = what was changed so this never needs review again ("" for
#              business verdicts - a one-off publish needs no rule)
#   note     = one line of evidence for the verdict
#
# An OPEN flag holds its event off the public pages. Holds apply at render
# time, so re-running `python run.py report` after a review is what makes a
# verdict take effect. Never delete entries: reviewed history is the
# calibration record for the signatures.
#
# Licence-blocked cities (publish_reports = false) are flagged too, and their
# flags hold nothing back - those cities publish no report pages at all, so a
# "business" verdict there releases nothing and needs no re-render. They are
# detected anyway because a mass event is the operator's to see either way;
# logs/flags.html marks them so a reviewer is not looking for a page that does
# not exist.

"""


# ---- signatures ----

def _fieldset(m):
    """Canonical changed-field-set of a modified row. latitude/longitude (and
    the combined pseudo-field) collapse to 'location' so detection and holds
    agree whether they run before or after report._combine_location."""
    return tuple(sorted(
        {"location" if c["field"] in ("latitude", "longitude", "location")
         else c["field"] for c in m["changes"]}))


def _class_exempt(fs, classes):
    """Configured change classes (status, boundary, place_name) are deliberate
    per-city publish decisions; a sweep confined to one class's fields is not
    suspicious by definition. ``full`` riding along does not break that: the
    full address is built from the other fields, so a hamlet change rewrites it
    too (oxford 2026-11-11 flagged [Community, full] beside [Community])."""
    fset = {f.lower() for f in fs}
    if len(fset) > 1:
        fset.discard("full")
    return any(fset <= {s.lower() for s in srcs} for srcs in (classes or {}).values())


def _restyle_share(pairs):
    """Share of old->new transitions that only restyle the value: same string
    up to case, whitespace and token order (renfrew's '17883 Highway 60' ->
    '17883 60 Highway'). High share = formatting, not information."""
    if not pairs:
        return 0.0
    def norm(v):
        return tuple(sorted(str(v or "").lower().split()))
    return sum(1 for old, new in pairs if norm(old) == norm(new)) / len(pairs)


def _transition_detail(rows, fs):
    """One line of evidence for a mass-modified flag: the top old->new
    transitions when the sweep is single-field, plus a restyle share."""
    if len(fs) != 1 or fs[0] == "location":
        return ""
    field = fs[0]
    pairs = [(c["old"], c["new"]) for m in rows for c in m["changes"]
             if (c["field"] if c["field"] not in ("latitude", "longitude") else "location") == field]
    top = Counter(pairs).most_common(3)
    parts = [f"{old!r} -> {new!r} ({n:,})" for (old, new), n in top]
    restyle = _restyle_share(pairs)
    tail = f"; {restyle:.0%} value-preserving restyle" if restyle >= 0.5 else ""
    return "top: " + ", ".join(parts) + tail


def detect(ds, d, city_size, known=()):
    """Signatures over one day's diff (compute_diff output, pre-render).

    `city_size` is the previous snapshot's row count — the denominator for
    "big for this city". Returns flag dicts without slug/date/detected; the
    caller stamps those. Baseline diffs must not be passed here.

    `known` is the field sets the ledger already has mass-modified entries for on
    this city-day. A row one of them names (flags._hold_sets: a flag filed before
    change kinds named fills that read as improvements now) is not flagged again,
    so a day already reviewed keeps its verdict (kingston 2026-06-26: [POSTAL_CODE,
    full, unit] ruled business, which would otherwise re-flag as [full, unit]).
    A dict maps each set to the props its flag never saw (late_fields), which the
    row is matched without; a plain set means none.
    """
    if not isinstance(known, dict):
        known = {k: frozenset() for k in known}
    known = {tuple(sorted(k)): frozenset(v) for k, v in known.items()}
    out = []

    def city_mass(n):
        return n >= FLAG_MIN_ROWS and city_size and n >= city_size * FLAG_MIN_CITY_SHARE

    if city_mass(len(d["added"])):
        n = len(d["added"])
        out.append({"signature": "mass-added",
                    "scope": f"{n:,} added in one day ({n / city_size:.1%} of {city_size:,})",
                    "detail": ""})
    if city_mass(len(d["removed"])):
        n = len(d["removed"])
        out.append({"signature": "mass-removed",
                    "scope": f"{n:,} removed in one day ({n / city_size:.1%} of {city_size:,})",
                    "detail": ""})

    groups = {}
    for m in d["modified"]:
        if known and any(k in _hold_sets(m, late) for k, late in known.items()):
            continue
        groups.setdefault(_fieldset(m), []).append(m)
    # A comeback (diff._comebacks: a re-keyed or returning address, compared as one
    # row) was an addition and a removal before; it flags on the addition's bar,
    # big for the city, so a day that never flagged does not start to just because
    # its moved points now read as moves (brantford 2026-06-17: 106 re-keyed).
    n_mod = sum(1 for m in d["modified"] if not m.get("comeback"))
    for fs, rows in sorted(groups.items()):
        n = len(rows)
        regular = sum(1 for m in rows if not m.get("comeback"))
        if n < FLAG_MIN_ROWS:
            continue
        if not ((regular >= FLAG_MIN_ROWS and regular >= n_mod * FLAG_MIN_SECTION_SHARE) or
                (city_size and n >= city_size * FLAG_MIN_CITY_SHARE)):
            continue
        if _class_exempt(fs, ds.classes):
            continue
        out.append({"signature": "mass-modified", "fields": list(fs),
                    "scope": f"{n:,} rows changed the same field set "
                             f"[{', '.join(fs)}] ({n / len(d['modified']):.0%} of the day's "
                             f"{len(d['modified']):,} modifications)",
                    "detail": _transition_detail(rows, fs)})
    return out


# ---- ledger ----

def flag_key(fl):
    return (fl["slug"], fl["date"], fl["signature"],
            ",".join(fl.get("fields", [])))


def load_ledger(path=LEDGER_PATH):
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        return tomllib.load(f).get("flag", [])


def _toml_str(v):
    # json string escapes are a subset of TOML basic-string escapes
    return json.dumps(str(v), ensure_ascii=False)


def _entry_toml(fl):
    lines = ["[[flag]]",
             f"slug = {_toml_str(fl['slug'])}",
             f"date = {_toml_str(fl['date'])}",
             f"signature = {_toml_str(fl['signature'])}"]
    if fl.get("fields"):
        lines.append("fields = [" + ", ".join(_toml_str(f) for f in fl["fields"]) + "]")
    lines += [f"scope = {_toml_str(fl['scope'])}"]
    if fl.get("detail"):
        lines.append(f"detail = {_toml_str(fl['detail'])}")
    lines += [f"detected = {_toml_str(fl['detected'])}",
              'status = "open"', ""]
    return "\n".join(lines) + "\n"


def record(new_flags, path=LEDGER_PATH):
    """Append flags whose key is not already in the ledger. Returns the ones
    actually appended, so callers can log exactly what is new."""
    existing = {flag_key(f) for f in load_ledger(path)}
    fresh, seen = [], set()
    for fl in new_flags:
        k = flag_key(fl)
        if k not in existing and k not in seen:
            fresh.append(fl)
            seen.add(k)
    if not fresh:
        return []
    write_header = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        if write_header:
            f.write(_HEADER)
        for fl in fresh:
            f.write(_entry_toml(fl))
    return fresh


def stamp(flags_out, slug, date):
    """Fill in the identity fields detect() leaves to the caller."""
    today = datetime.now().strftime("%Y-%m-%d")
    for fl in flags_out:
        fl["slug"] = slug
        fl["date"] = date
        fl["detected"] = today
    return flags_out


def review(slug, date, verdict, note, rule="", reviewed=None, path=LEDGER_PATH):
    """File a verdict on every OPEN entry for ``slug``/``date``, editing the
    ledger in place and touching nothing else in the file.

    The ledger is hand-readable history, so this is a text edit, not a
    re-serialisation: each ``[[flag]]`` block is located by parsing it alone,
    and only its ``status = "open"`` line is replaced, by the review fields in
    the order the header documents. Already-reviewed entries are left as they
    are (never rewrite a verdict from code; a person reopens by hand), and a
    day with no open entry raises -- filing against a quiet day is a typo, not
    an intent. Returns the keys of the entries it closed.
    """
    verdict = VERDICT_ALIASES.get(" ".join(str(verdict).lower().split()), verdict)
    if verdict not in VERDICTS:
        raise ValueError(f"verdict must be one of {VERDICTS}, not {verdict!r}")
    note = " ".join(str(note or "").split())
    if not note:
        raise ValueError("a verdict needs a note: one line of evidence")
    if verdict != "business" and not str(rule or "").strip():
        raise ValueError(f"a {verdict} verdict needs a rule that stops the recurrence")
    reviewed = reviewed or datetime.now().strftime("%Y-%m-%d")

    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    # Split keeping the separators, so the file reassembles byte-for-byte.
    parts = re.split(r"(?m)^(\[\[flag\]\][ \t]*\r?\n)", text)
    closed = []
    for i in range(1, len(parts), 2):
        header, body = parts[i], parts[i + 1]
        try:
            entry = tomllib.loads(body)
        except tomllib.TOMLDecodeError:
            continue
        if entry.get("slug") != slug or entry.get("date") != date:
            continue
        if entry.get("status", "open") == "reviewed":
            continue
        m = re.search(r'(?m)^status[ \t]*=[ \t]*"open"[ \t]*$', body)
        if not m:
            continue
        nl = "\r\n" if "\r\n" in body else "\n"
        fields = nl.join([
            'status = "reviewed"',
            f"verdict = {_toml_str(verdict)}",
            f"reviewed = {_toml_str(reviewed)}",
            f"rule = {_toml_str(' '.join(str(rule or '').split()))}",
            f"note = {_toml_str(note)}",
        ])
        parts[i + 1] = body[:m.start()] + fields + body[m.end():]
        closed.append(flag_key(entry))
    if not closed:
        raise LookupError(f"no open flag for {slug} {date}; nothing to file")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(parts))
    return closed


AUTO_NOTE_PREFIX = "[auto:"
_REVIEW_LINE = re.compile(r'(?m)^(status|verdict|reviewed|rule|note)[ \t]*=.*(?:\r?\n|$)')


def override(slug, date, verdict, note="", rule="", reviewed=None, path=LEDGER_PATH):
    """Reverse an automatic ``business`` filing (tools/auto_business.py) on
    every entry for ``slug``/``date`` that carries one, by the same in-place
    text edit as ``review``. The one exception to "never rewrite a verdict
    from code": it touches ONLY entries whose verdict is business and whose
    note starts ``[auto:``, so no verdict a person filed can be rewritten.

    ``verdict`` is ``technical`` or ``bug`` (with note and rule, as review
    asks), or ``open`` for the owner's ``hold``: the entry is open again and
    holds its event at the next render. Either way the old filing is kept as
    ``overrode = "business [auto:<class>] <reviewed date>"``. Returns the keys
    it rewrote; raises LookupError when the day has no automatic filing."""
    if verdict not in ("open", "technical", "bug"):
        raise ValueError(f"override verdict must be open, technical or bug, not {verdict!r}")
    note = " ".join(str(note or "").split())
    if verdict != "open":
        if not note:
            raise ValueError("a verdict needs a note: one line of evidence")
        if not str(rule or "").strip():
            raise ValueError(f"a {verdict} verdict needs a rule that stops the recurrence")
    reviewed = reviewed or datetime.now().strftime("%Y-%m-%d")

    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    parts = re.split(r"(?m)^(\[\[flag\]\][ \t]*\r?\n)", text)
    changed = []
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        try:
            entry = tomllib.loads(body)
        except tomllib.TOMLDecodeError:
            continue
        if entry.get("slug") != slug or entry.get("date") != date:
            continue
        if not (entry.get("status") == "reviewed" and entry.get("verdict") == "business"
                and str(entry.get("note", "")).startswith(AUTO_NOTE_PREFIX)):
            continue
        if "overrode" in entry:
            continue  # reversed once already; a person edits it from here
        m_cls = re.match(r"\[auto:([^\]]*)\]", entry["note"])
        was = f"business [auto:{m_cls.group(1) if m_cls else '?'}] {entry.get('reviewed', '')}"
        nl = "\r\n" if "\r\n" in body else "\n"
        first = _REVIEW_LINE.search(body)
        if not first:
            continue
        if verdict == "open":
            fields = ['status = "open"']
        else:
            fields = ['status = "reviewed"',
                      f"verdict = {_toml_str(verdict)}",
                      f"reviewed = {_toml_str(reviewed)}",
                      f"rule = {_toml_str(' '.join(str(rule or '').split()))}",
                      f"note = {_toml_str(note)}"]
        fields.append(f"overrode = {_toml_str(was)}")
        head, tail = body[:first.start()], _REVIEW_LINE.sub("", body[first.start():])
        parts[i + 1] = head + nl.join(fields) + nl + tail
        changed.append(flag_key(entry))
    if not changed:
        raise LookupError(f"no automatic business filing for {slug} {date}; nothing to override")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(parts))
    return changed


# ---- holds ----

def is_held(fl):
    """Open flags hold (unreviewed is not innocent); technical and bug
    verdicts hold forever; business verdicts release the event."""
    if fl.get("status", "open") != "reviewed":
        return True
    return fl.get("verdict") in ("technical", "bug")


def holds_for(ledger, slug, date):
    return [f for f in ledger
            if f.get("slug") == slug and f.get("date") == date and is_held(f)]


def _without(fs, area):
    """A field set minus boundary fields, or unchanged when nothing else is left."""
    rest = tuple(f for f in fs if f.lower() not in area)
    return rest or tuple(fs)


def late_fields(fl, tracked_since):
    """Lower-cased source props tracked only after flag ``fl`` was filed
    (registry Dataset.tracked_since vs the flag's ``detected`` date). The flag never
    saw them, so its field set is matched against a row with them set aside: toronto's
    [location] days ruled technical keep holding their oscillating points now that
    ADDRESS_CLASS_DESC rides along on them. A flag filed on the tracking day itself
    counts as not having seen them (the noon run may have filed it under the old
    config); setting a prop aside only ever holds more, never less."""
    if not tracked_since:
        return frozenset()
    filed = str(fl.get("detected") or fl.get("date") or "")
    return frozenset(p for p, day in tracked_since.items() if filed <= day)


def _hold_sets(m, late=frozenset()):
    """Every field set a held mass-modified flag may name for row m. A flag filed
    before change kinds (DESIGN.md §2) named the row's whole changed set; one filed
    since names its news and withdrawal changes. Matching any of them keeps every
    row held that was held before, whichever reading filed the flag.

    ``late`` (late_fields): props the flag could not see; each set is offered with
    them removed too, which is the set the row showed when the flag was filed."""
    changes = m["changes"]
    imp = m.get("improvements") or []
    dropped = m.get("dropped") or []
    news = [c for c in changes if c.get("kind", "news") == "news"]
    sets = {_fieldset(m), _fieldset({"changes": changes + imp}),
            _fieldset({"changes": changes + imp + dropped})}
    if dropped:
        sets.add(_fieldset({"changes": changes + dropped}))
    if news:
        sets.add(_fieldset({"changes": news}))
    if late:
        sets |= {s for s in (tuple(f for f in fs if f.lower() not in late) for fs in sets) if s}
    return sets


def apply_holds(d, held, area=(), tracked=None):
    """Filtered copy of a diff with each held flag's rows removed, plus
    (signature, text) operator notes saying what was held (console/log only,
    never the site).

    ``area`` (diff.area_fields): a held mass-modified field set also holds the rows
    whose set differs from it only by boundary fields riding along. Tracking ward
    split windsor 2026-11-26's held [Legal1, Zoning, full, street, street_suffix]
    into a [.., Ward, ..] twin that would otherwise have reached the site unreviewed.

    Improvements (``d["improved"]``) are held with their row: a held row's
    improvements go too, and a held field set holds the improvement-only rows it
    names, so a day ruled technical when its postal fills still read as news stays
    off the site now that they read as improvements.

    ``tracked`` (Dataset.tracked_since): a flag filed before a prop was tracked
    matches rows with that prop set aside (late_fields)."""
    area = {f.lower() for f in area}
    if not held:
        return d, []
    d = dict(d)
    d.setdefault("improved", [])
    notes = []
    held_keys = set()
    for fl in held:
        sig = fl["signature"]
        why = "open" if fl.get("status", "open") != "reviewed" else fl.get("verdict", "")
        if sig == "mass-added" and d["added"]:
            notes.append((sig, f"held {len(d['added']):,} added ({why} {sig} flag)"))
            d["added"] = []
            # an addition read as a comeback is held with the additions it came from
            back = [m for m in d["modified"] if m.get("comeback")]
            if back:
                held_keys |= {m.get("identity_key") for m in back}
                d["modified"] = [m for m in d["modified"] if not m.get("comeback")]
        elif sig == "mass-removed" and d["removed"]:
            notes.append((sig, f"held {len(d['removed']):,} removed ({why} {sig} flag)"))
            d["removed"] = []
        elif sig == "mass-modified":
            fs = tuple(sorted(fl.get("fields", [])))
            target = _without(fs, area)

            late = late_fields(fl, tracked)

            def hit(sets):
                if late:
                    sets = sets | {s for s in (tuple(f for f in x if f.lower() not in late)
                                               for x in sets) if s}
                return any(s == fs or _without(s, area) == target for s in sets)

            def returns_only(m):
                # a value coming back after a clear (diff._value_comebacks) read as a
                # fill when the flag was filed: the flag's field set covers it (kingston
                # 2026-09-13: ward fills ruled technical, six of them refills)
                return all(c.get("comeback") for c in m["changes"]) and \
                    {c["field"] for c in m["changes"] if c["field"].lower() not in late} <= set(fs)
            keep = [m for m in d["modified"] if not (hit(_hold_sets(m)) or returns_only(m))]
            n = len(d["modified"]) - len(keep)
            held_keys |= {m.get("identity_key") for m in d["modified"]} -                 {m.get("identity_key") for m in keep}
            imp_keep = [m for m in d["improved"] if not hit({_fieldset(m)})]
            n_imp = len(d["improved"]) - len(imp_keep)
            # a column note (diff._column_notes) on a column the flag names is part of
            # the held event (lambton 2026-09-15: the NG911 schema switch ruled technical
            # would otherwise list 22 raw column names on the city page)
            named = {f.lower() for f in fs}
            if d.get("dataset_notes") and named:
                d["dataset_notes"] = [x for x in d["dataset_notes"]
                                      if x["field"].lower() not in named
                                      and str(x.get("canonical", "")).lower() not in named]
            if n or n_imp:
                notes.append((sig, f"held {n:,} modified [{', '.join(fs)}]"
                                   + (f" + {n_imp:,} improved" if n_imp else "")
                                   + f" ({why} {sig} flag)"))
                d["modified"] = keep
                d["improved"] = imp_keep
    if held_keys:
        held_keys.discard(None)
        d["improved"] = [m for m in d["improved"] if m.get("identity_key") not in held_keys]
    return d, notes
