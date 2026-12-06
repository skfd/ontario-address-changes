# Research notes — County of Lennox and Addington, 2026-11

Raw findings behind `articles/researched/lennox-addington-2026-11.md`. Notes, not prose.
Window: net 2026-10-29 → 2026-11-28; four snapshots inside the month (11-20, 11-26,
11-27, 11-28); 30 pull days (11-01 .. 11-30), 0 failed. No open flags for
lennox-addington; nothing HELD. Research done 2026-12-06.

Conventions: **FACT** = the linked page says it. **INFERENCE** = a reading, not the
source's. **EMPTY** = searched, nothing found.

Identity: `datasets/lennox-addington.toml` has `key_field = ""` and synthesizes the key
from the full address plus lon/lat. A point nudged even a metre gets a new key, so it
shows as one retirement plus one addition.

---

## 0. Store-side findings

Net: rows 26,249 → 26,252 (+3); added 11, removed 8. Gross = net (11 / 8). No
splits, renames, renumbers, status or boundary transitions; entities checklist empty.

### Seven "retire + add" pairs are the same address, moved (all Stone Mills)

Same ADDRESS, same ADD_LABEL, same BELL_MUNIC; only the coordinates differ.
Distances computed from the stored lon/lat:

| address | old span ends | new span starts | move |
|---|---|---|---|
| 280 Colebrook Road | 11-20 | 11-26 | 5.5 m |
| 376 Huffman Road | 11-20 | 11-26 | 5.0 m |
| 1033 Moscow Road | 11-20 | 11-26 | 65.7 m |
| 301 Colebrook Road | 11-26 | 11-27 | 1.9 m |
| 2858 County Road 6 | 11-26 | 11-27 | 0.8 m |
| 5136 German Road | 11-26 | 11-27 | 3.3 m |
| 53 Huffman Road | 11-26 | 11-27 | 6.4 m |

### Real changes (four new numbers, one retirement)

- **4766 County Road 4** (Stone Mills) — on file 2026-09-25 .. 2026-10-29, gone by the
  11-20 snapshot. It debuted in September (named in the Sept article). Lasted about
  eight weeks.
- **4888 County Road 4** (Stone Mills) — new 11-20, the same snapshot 4766 left. It
  sits 1,115 m from where 4766 was (44.42033, −76.91761 vs 44.41208, −76.90962), so
  not the same point renumbered. Nearest other street per `--near`: 112 Brown Road
  North, 323 m. INFERENCE only that the two are on the same snapshot; nothing links them.
- **536 German Road** (Stone Mills) — new 11-27. ADDRESS reads "536 German Road" but
  ADD_LABEL reads **5136**. Point is 24.9 m from 5136 German Road, which was itself
  re-issued (moved 3.3 m) on the same snapshot. The other German Road numbers on file
  run 4736–5172 (5124 and 5172 the neighbours of 5136); nothing else on the street is
  in the hundreds. The file contradicts itself; does not say which is right.
- **1154 Centreville Road** (Stone Mills) — new 11-28.
- **920 South Shore Road** (Loyalist) — new 11-28, at 44.16947, −76.63499 (Amherst
  Island). Not the same street as 1920 South Shore Road, which is in Greater Napanee
  (44.11883, −77.00735) and has been on file since June.

Municipalities: everything is Stone Mills except 920 South Shore Road (Loyalist).

---

## 1. Searches

- "4888 County Road 4" Stone Mills — **EMPTY** (listings for other County Road 4
  numbers only).
- "4766 County Road 4" Tamworth / Stone Mills — **EMPTY**.
- "1154 Centreville Road" Stone Mills — **EMPTY** (listings for 1273, 1804 etc.).
- "536 German Road" / "5136 German Road" Stone Mills — **EMPTY**.
- "920 South Shore Road" Amherst Island — **EMPTY** for the address. **FACT** context:
  Amherst Island is in Loyalist Township and reached by ferry —
  https://en.wikipedia.org/wiki/Amherst_Island . Confidence: high, background only.
- Stone Mills civic addressing — **FACT**: the township's civic-addressing page covers
  its civic number signs and fees (By-law 3381/17) —
  https://stonemills.com/living-here/roads/civic-addressing . Nothing dated 2026, no
  notice about point corrections. Confidence: medium (read via search summary).

Nothing public says why the seven Stone Mills points were nudged, why 4766 left, or
which of 536 / 5136 the German Road point should read.
