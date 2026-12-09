"""Gap municipalities (ours < 5% of NAR locations) joined to the sibling catalogue.

    python priorart/gaps.py priorart/cache/gaps.csv

Reads coverage.csv (run measure.py first) and ../ontario-osm-data-sources/catalogue.
The layer match is by name and is noisy; treat it as a lead list.
"""
import csv, glob, os, re, sys, collections

ROOT = os.path.dirname(os.path.abspath(__file__)) + "/"
SIB = os.path.join(ROOT, "..", "..", "ontario-osm-data-sources", "catalogue") + "/"

cov = list(csv.DictReader(open(ROOT + "coverage.csv", encoding="utf-8-sig")))
ours = collections.defaultdict(int)
nar_loc, nar_rows = {}, {}
nar_v = max(r["vintage"] for r in cov if r["comparator"] == "nar")
for r in cov:
    m = r["municipality"]
    if r["comparator"] == "ours":
        ours[m] = max(ours[m], int(r["rows"] or 0))
    elif r["comparator"] == "nar" and r["vintage"] == nar_v:
        nar_loc[m] = nar_loc.get(m, 0) + int(r["locations"] or 0)
        nar_rows[m] = nar_rows.get(m, 0) + int(r["rows"] or 0)

gap = sorted((m for m in nar_loc if m and not m.startswith("(") and ours[m] < 0.05 * nar_loc[m]),
             key=lambda m: -nar_rows[m])
tot = sum(nar_rows.values())
print(f"NAR {nar_v}: {len(nar_loc)} munis; covered (>=1 row) {sum(1 for m in nar_loc if ours[m])}; "
      f"gap {len(gap)} munis, {sum(nar_rows[m] for m in gap):,} of {tot:,} NAR rows")

def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())

portals = collections.defaultdict(list)
for r in csv.DictReader(open(SIB + "portals.csv", encoding="utf-8")):
    if r["jurisdiction"].startswith("ca/on/"):
        portals[norm(r["jurisdiction"].split("/")[2])].append(r["reach_label"])

layers = []
for p in glob.glob(SIB + "layers/*.csv"):
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r["id"].startswith("ca/on/") and r["theme"] == "addresses":
            layers.append(r)

out = []
for m in gap:
    key = norm(m.split("(")[0])
    hits = [l for l in layers if norm(l["id"].split("/")[2]) == key
            or re.search(r"\b" + re.escape(m.split("(")[0].strip().title()) + r"\b", l["notes"] + " " + l["dataset"])]
    hits = [l for l in hits if not re.search(r"not a layer|0 records|no geometry|Not usable", l["notes"] + l["status"])]
    reach = ",".join(sorted(set(portals.get(key, []))))
    out.append((m, nar_rows[m], ours[m], reach,
                " ; ".join(f"{l['id']} [{l['status']}] {l['notes'][:90]}" for l in hits[:3])))

w = csv.writer(open(sys.argv[1], "w", newline="\n", encoding="utf-8"))
w.writerow(["municipality", "nar_rows", "ours", "sibling_portal_reach", "sibling_address_layers"])
w.writerows(out)
c = collections.Counter("layer" if o[4] else (o[3] or "not-surveyed") for o in out)
print(c.most_common())
for o in out[:40]:
    print(f"{o[0][:28]:28} {o[1]:>7,} {o[2]:>5} {o[3][:22]:22} {o[4][:150]}")
