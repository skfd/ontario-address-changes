# §5 — vault TLS-certificate wait (closed 2026-12-02)

Fixed in address-vault fb60873 (`net.is_cert_failure`).

- [x] **address-vault: don't wait out an expired TLS certificate as a connection block
  (found 2026-12-02).** `arcgis.fetch`'s `_pause` catches `requests.ConnectionError`, and
  `SSLError` (CERTIFICATE_VERIFY_FAILED) is a subclass, so tecumseh's expired cert cost
  3 x 900 s inside one attempt on 2026-11-29 and 11-30 (51 min runs; 18 min is normal).
  Re-raise `SSLError` at once in `_pause`, and check static/slims do the same. A vault-repo
  change, so it was left for you rather than made unattended. The tracker-side quick
  probe (b797d2bf2) only covers sources already on a 3-day streak.
