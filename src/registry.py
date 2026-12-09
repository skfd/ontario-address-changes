"""Dataset registry: load and validate per-city configs from datasets/*.toml."""

import os
import tomllib
from dataclasses import dataclass, field

DATASETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datasets")

_REQUIRED = ("slug", "provider", "data_url", "access", "format")
_VALID_ACCESS = ("arcgis", "static", "slims")  # slims: CGIS SLIMS Viewer geobuf export (address-vault fetch/slims.py)
_VALID_FORMAT = ("geojson", "shapefile")
_VALID_CLASSES = ("place_name", "status", "boundary")
_VALID_PROFILES = ("background",)


def _value_groups(path, raw):
    """[value_groups.<PROP>] group = [values] -> {prop lower: {value: group}}.

    A value may sit in one group only: a value in two would make the same move both
    news and not a change. Values outside every group count as a group of their own
    (diff.field_changes), so a list need not be exhaustive to be safe."""
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: value_groups must be a table of [value_groups.<PROP>]")
    out = {}
    for prop, groups in raw.items():
        if not isinstance(groups, dict) or not groups:
            raise ValueError(f"{path}: value_groups.{prop} must be a table of group = [values]")
        seen = {}
        for group, values in groups.items():
            if not isinstance(values, list) or not values or                     not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError(f"{path}: value_groups.{prop}.{group} must be a "
                                 "non-empty list of strings")
            for v in values:
                if v in seen:
                    raise ValueError(f"{path}: value_groups.{prop}: {v!r} is in both "
                                     f"{seen[v]!r} and {group!r}")
                seen[v] = group
        out[prop.lower()] = seen
    return out


def _tracked_since(path, raw):
    """[tracked_since] PROP = "YYYY-MM-DD" -> {prop lower: date}: the day a source
    prop came out of ignore_fields. A flag filed before it never saw the prop, so its
    hold matches a row with the prop set aside (flags.late_fields)."""
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: tracked_since must be a table of PROP = \"YYYY-MM-DD\"")
    out = {}
    for prop, day in raw.items():
        day = str(day)
        if len(day) != 10 or day[4] != "-" or day[7] != "-" or not day.replace("-", "").isdigit():
            raise ValueError(f"{path}: tracked_since.{prop} must be a YYYY-MM-DD date, not {day!r}")
        out[prop.lower()] = day
    return out


@dataclass
class Dataset:
    slug: str
    provider: str
    data_url: str
    access: str
    format: str
    license_name: str = ""
    osm_compatible: str = ""
    source_crs: str = ""  # e.g. "EPSG:2952"; reproject to WGS84 when coords are out of lon/lat range
    publish_reports: bool = True  # false: licence forbids republication — keep tracking, publish no report pages
    enabled: bool = True  # false: source paused (e.g. a dead endpoint awaiting a re-point) — `update` skips the pull, pages keep the last snapshot
    location_min_move_m: float = 0.0  # drop location-only modifications moving less than this (metres); 0 = off
    street_from_full: bool = False  # no street column: derive street from full minus the number (normalize.street_from_full)
    number_unit_from_full: bool = False  # no number/unit columns: split them out of full around the mapped street (normalize.number_unit_from_full)
    number_from_full: bool = False  # number column drops the suffix: take the leading civic number of full (normalize.number_from_full)
    unit_from_number: bool = False  # units published as "<unit>-<number>" in the number column: split them (normalize.unit_from_number)
    unit_from_full: bool = False  # units published inside full, between number and street or after the street: take them out (normalize.unit_from_full)
    key_field: str = ""
    synth_fields: list = field(default_factory=lambda: ["full"])
    synth_props: list = field(default_factory=list)  # source props added to the synth basis
    use_geometry: bool = True  # include rounded lon/lat in the synth basis
    prefer: tuple = ()  # (source prop, value): among rows sharing an identity_key, keep one carrying it (db._records)
    fields: dict = field(default_factory=dict)
    ignore_fields: list = field(default_factory=list)  # source props excluded from change detection
    keep_fields: list = field(default_factory=list)  # ignored fields still stored in props for consumers
    classes: dict = field(default_factory=dict)  # change class -> source props (see _VALID_CLASSES)
    retired_values: list = field(default_factory=list)  # status values meaning retired: such a flip reads as a removal (diff.compute_diff)
    value_groups: dict = field(default_factory=dict)  # lower-cased source prop -> {value: group}; a move within a group is not a change (diff.field_changes)
    background: list = field(default_factory=list)  # [profiles] background: source props whose fill is an improvement and clear a withdrawal (diff.field_kinds)
    tracked_since: dict = field(default_factory=dict)  # lower-cased source prop -> YYYY-MM-DD it left ignore_fields; older flags hold with it set aside (flags.late_fields)
    nar_units: bool = True  # false: a parcel layer -- no NAR unit links (DESIGN.md §7, tools/nar_link.py)

    @property
    def has_street(self):
        """True when canonical street is populated, mapped or derived."""
        return bool(self.fields.get("street")) or self.street_from_full

    @property
    def data_dir(self):
        root = os.path.dirname(DATASETS_DIR)
        return os.path.join(root, "data", self.slug)

    @property
    def db_path(self):
        return os.path.join(self.data_dir, f"{self.slug}.db")


def _parse(path):
    with open(path, "rb") as f:
        raw = tomllib.load(f)

    missing = [k for k in _REQUIRED if not raw.get(k)]
    if missing:
        raise ValueError(f"{os.path.basename(path)}: missing required keys: {missing}")
    if raw["access"] not in _VALID_ACCESS:
        raise ValueError(f"{path}: access must be one of {_VALID_ACCESS}")
    if raw["format"] not in _VALID_FORMAT:
        raise ValueError(f"{path}: format must be one of {_VALID_FORMAT}")
    classes = raw.get("classes", {})
    bad = [k for k in classes if k not in _VALID_CLASSES]
    if bad:
        raise ValueError(f"{path}: unknown classes {bad}; valid: {_VALID_CLASSES}")

    # A keep_fields entry that isn't ignored would be stored anyway, but would
    # still be dropped from payload_hash — silently removing a live field from
    # change detection. Almost always a typo, so reject it.
    keep = raw.get("keep_fields", [])
    stray = sorted(set(keep) - set(raw.get("ignore_fields", [])))
    if stray:
        raise ValueError(f"{path}: keep_fields not in ignore_fields: {stray}")

    floor = raw.get("location_min_move_m", 0.0)
    if not isinstance(floor, (int, float)) or floor < 0:
        raise ValueError(f"{path}: location_min_move_m must be a non-negative number")

    # A top-level option, not a [fields] entry: [fields] is a str->str map that
    # report.py and the vault's Source both iterate as source column names.
    street_from_full = raw.get("street_from_full", False)
    if not isinstance(street_from_full, bool):
        raise ValueError(f"{path}: street_from_full must be true or false")
    if street_from_full:
        fmap = raw.get("fields", {})
        if fmap.get("street"):
            raise ValueError(f"{path}: street_from_full = true with a mapped "
                             "[fields] street - pick one")
        if not fmap.get("full"):
            raise ValueError(f"{path}: street_from_full = true needs a mapped "
                             "[fields] full")

    number_unit_from_full = raw.get("number_unit_from_full", False)
    if not isinstance(number_unit_from_full, bool):
        raise ValueError(f"{path}: number_unit_from_full must be true or false")
    if number_unit_from_full:
        fmap = raw.get("fields", {})
        mapped = [k for k in ("number", "unit") if fmap.get(k)]
        if mapped:
            raise ValueError(f"{path}: number_unit_from_full = true with a mapped "
                             f"[fields] {'/'.join(mapped)} - pick one")
        if not fmap.get("full") or not fmap.get("street"):
            raise ValueError(f"{path}: number_unit_from_full = true needs mapped "
                             "[fields] full and street")

    number_from_full = raw.get("number_from_full", False)
    unit_from_number = raw.get("unit_from_number", False)
    for name, val in (("number_from_full", number_from_full),
                      ("unit_from_number", unit_from_number)):
        if not isinstance(val, bool):
            raise ValueError(f"{path}: {name} must be true or false")
    fmap = raw.get("fields", {})
    if number_from_full:
        if fmap.get("number"):
            raise ValueError(f"{path}: number_from_full = true with a mapped "
                             "[fields] number - pick one")
        if not fmap.get("full"):
            raise ValueError(f"{path}: number_from_full = true needs a mapped [fields] full")
        if number_unit_from_full:
            raise ValueError(f"{path}: number_from_full and number_unit_from_full - pick one")
    if unit_from_number:
        if fmap.get("unit"):
            raise ValueError(f"{path}: unit_from_number = true with a mapped "
                             "[fields] unit - pick one")
        if not (fmap.get("number") or number_from_full):
            raise ValueError(f"{path}: unit_from_number = true needs a number")
        if number_unit_from_full:
            raise ValueError(f"{path}: unit_from_number and number_unit_from_full - pick one")

    unit_from_full = raw.get("unit_from_full", False)
    if not isinstance(unit_from_full, bool):
        raise ValueError(f"{path}: unit_from_full must be true or false")
    if unit_from_full:
        if fmap.get("unit"):
            raise ValueError(f"{path}: unit_from_full = true with a mapped "
                             "[fields] unit - pick one")
        missing = [k for k in ("number", "street", "full") if not fmap.get(k)]
        if missing:
            raise ValueError(f"{path}: unit_from_full = true needs mapped "
                             f"[fields] {'/'.join(missing)}")
        for other, on in (("number_unit_from_full", number_unit_from_full),
                          ("unit_from_number", unit_from_number)):
            if on:
                raise ValueError(f"{path}: unit_from_full and {other} - pick one")

    nar_units = raw.get("nar_units", True)
    if not isinstance(nar_units, bool):
        raise ValueError(f"{path}: nar_units must be true or false")

    identity = raw.get("identity", {})
    # Geometry is the default disambiguator for a synthesized key. Dropping it
    # without adding another one would collapse every same-address row onto one
    # key, so require a replacement.
    if identity.get("use_geometry", True) is False and not identity.get("synth_props"):
        raise ValueError(f"{path}: identity.use_geometry = false needs synth_props "
                         "to disambiguate")
    # Which of several rows sharing a key is stored (db._records): one whose `field`
    # holds `value` wins before the content order. brampton's ADDRESS_ID covers an
    # address's PRIMARY, SECONDARY and FRONTDOOR points.
    prefer = identity.get("prefer", {})
    if prefer != {}:
        if (not isinstance(prefer, dict) or set(prefer) != {"field", "value"}
                or not all(isinstance(v, str) and v.strip() for v in prefer.values())):
            raise ValueError(f'{path}: identity.prefer must be {{field = "PROP", '
                             'value = "VALUE"}, both non-empty strings')
        if prefer["field"].lower() in {k.lower() for k in raw.get("ignore_fields", [])}:
            raise ValueError(f"{path}: identity.prefer field {prefer['field']!r} is in "
                             "ignore_fields - it would pick the stored row while its "
                             "own changes go unseen")
    value_groups = _value_groups(path, raw.get("value_groups", {}))
    profiles = raw.get("profiles", {})
    bad = [k for k in profiles if k not in _VALID_PROFILES]
    if bad:
        raise ValueError(f"{path}: unknown profiles {bad}; valid: {_VALID_PROFILES}")
    background = profiles.get("background", [])
    if not isinstance(background, list) or not all(isinstance(v, str) and v for v in background):
        raise ValueError(f"{path}: profiles.background must be a list of source prop names")
    return Dataset(
        slug=raw["slug"],
        provider=raw["provider"],
        data_url=raw["data_url"],
        access=raw["access"],
        format=raw["format"],
        license_name=raw.get("license_name", ""),
        osm_compatible=raw.get("osm_compatible", ""),
        source_crs=raw.get("source_crs", ""),
        publish_reports=raw.get("publish_reports", True),
        enabled=raw.get("enabled", True),
        location_min_move_m=float(floor),
        street_from_full=street_from_full,
        number_unit_from_full=number_unit_from_full,
        number_from_full=number_from_full,
        unit_from_number=unit_from_number,
        unit_from_full=unit_from_full,
        key_field=identity.get("key_field", ""),
        synth_fields=identity.get("synth_fields", ["full"]),
        synth_props=identity.get("synth_props", []),
        use_geometry=identity.get("use_geometry", True),
        prefer=(prefer["field"], prefer["value"]) if prefer else (),
        fields=raw.get("fields", {}),
        ignore_fields=raw.get("ignore_fields", []),
        keep_fields=keep,
        classes=classes,
        retired_values=[str(v) for v in raw.get("retired_values", [])],
        value_groups=value_groups,
        background=background,
        tracked_since=_tracked_since(path, raw.get("tracked_since", {})),
        nar_units=nar_units,
    )


def load_all():
    """Return all datasets sorted by slug."""
    out = []
    for name in sorted(os.listdir(DATASETS_DIR)):
        if name.endswith(".toml"):
            out.append(_parse(os.path.join(DATASETS_DIR, name)))
    return out


def load(slug):
    """Load a single dataset by slug."""
    path = os.path.join(DATASETS_DIR, f"{slug}.toml")
    if not os.path.exists(path):
        raise ValueError(f"No dataset config for slug '{slug}' ({path})")
    return _parse(path)
