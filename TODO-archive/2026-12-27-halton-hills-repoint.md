# halton-hills: one-shot export (from TODO.md §2, closed 2026-12-27)

Re-pointed to `eP/MapServer/0` with a fresh baseline on the owner's go (issue #83).
The item as it stood:

  - [ ] **halton-hills: one-shot export** (all 21,900 rows created 2025-10-17). The town's
    `https://map.haltonhills.ca/awse/rest/services/eP/MapServer/0` has 21,902 and ~20
    differences, but no date fields to prove it is live itself. Re-probe its count and max
    OBJECTID (888,739 on 10-23) around **2026-11-06**; if it moved, re-point (street becomes
    `STR_FULL`, no unit column - parse from `ADDR_FULL`, `unit_from_full` precedent;
    GlobalID shared with the current layer, a key candidate). Ask gis@haltonhills.ca to
    refresh the (od) item meanwhile.
    **Re-probed 2026-10-30 (a week early): neither layer moved.** Candidate still 21,902 /
    max OBJECTID 888,739; AGOL item still 21,900, its editingInfo stamp 2025-11-28 (an
    overwrite, before tracking began). Draft map if it ever moves: number=STR_NUM,
    street=STR_FULL, unit parsed from ADDR_FULL, full=ADDR_FULL, classes status=ADDR_STAT /
    boundary=ADDR_COMM, ignore Latitude/Longitude. Next look: **2026-12-01** with cobourg.
