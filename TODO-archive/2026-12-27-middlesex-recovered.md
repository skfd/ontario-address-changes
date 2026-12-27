# Middlesex outage (from TODO.md §4, closed 2026-12-27)

Back: #92 closed itself 2026-12-03, and the vault has pulled it since (34,339 rows, last change
2026-12-14). The item as it stood:

- [ ] **Middlesex: county notified 2026-12-03 (contact form, to A. Colesberry); revisit around 2026-12-10 (decided
  2026-12-03).** Down since 2026-11-23 (GitHub #92). Not the source: the utility.arcgis.com
  proxy behind `data_url` (AGOL item f4dd79bdd35a456c87c0c20668138c05) answers "Unable to
  generate token with the credentials provided with username: acolesberry" for
  gis.middlesex.ca, and all five municipal Address Points proxies (owner cstavina2) fail
  the same way. gis.middlesex.ca itself is token-only (499), so there is no public way
  around it; the 2023 hosted export is frozen. A credentials fix on their side. Contact: the
  form at https://www.middlesex.ca/departments/planning-development/contact-planning,
  recipient Alexandra Colesberry (GIS Specialist, owns the items). Costs the run ~35 s/day
  (quick probe); #92 closes by itself on the first good pull, which catches up everything
  changed meanwhile. If still down by mid-December: pause (`enabled = false`).
