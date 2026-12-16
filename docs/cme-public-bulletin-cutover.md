# January 2027 public CME bulletin cutover

**Deployment gate:** do not change the current URLs or job schedule on the
strength of DataMine numbering alone. The CME public page still carried the
legacy links when checked Dec 16, 2026. Verify a real public PDF of each new
layout before switching that product.

- [CME public bulletin](https://www.cmegroup.com/market-data/daily-bulletin.html):
  the preliminary moves to about 7 a.m. CT (8 a.m. ET); final remains 10 a.m.
  CT (11 a.m. ET), next business day. Start the new preliminary attempt at
  **7:15 a.m. America/Chicago** with bounded retries if the expected bulletin is
  not there. The 15-minute buffer is not a guarantee.
- [CME year-end settlement notice](https://www.cmegroup.com/tools-information/holiday-calendar/files/2026/new-years-eve-holiday-settlement-times-2027.pdf):
  Dec 31 is a settlement date for these products; Jan 1 is not. Dec 31 is a
  useful Jan 4 publication candidate, not a prediction of the first layout.
  Do not synthesize a Jan 1 trade date.
- [DataMine notice](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/1996718099):
  describes potential report identity changes (Corn 56→04, WTI 63→07,
  metals 64→16) and field/page changes. These are not verified public URLs.
  The public page's old PG04 is a futures report, not a substitute for Corn
  options. Do not validate by number alone.

## Validation and activation, one product at a time

1. Record the currently deployed revision, actual scheduler configuration and
   zone, product scope, and rollback settings. Leave existing deliveries and
   any old-date backfills unchanged.
2. Read the verified public landing page and save dated source fixtures,
   with URL, retrieval time, vintage, internal trade date, section title and
   file hash. Keep one authenticated legacy fixture and one real candidate
   for each distinct new layout, outside version control as required.
3. Run the read-only gate below with the independently established expected
   settlement date, publication business date, and **public** section code.
   A blocked/unknown header is not permission to accept the filename date.
   No output apart from HEADER_VERIFIED permits subsequent parser validation.
   HEADER_VERIFIED itself is **not** parser acceptance or permission to send.
   If the public bundle changes the CME header structure, update the header
   reader against the actual fixture and retain mixed/invalid-date tests.

   ```sh
   python agent/cme_public_bulletin_preflight.py \
     --expected-trade-date 2026-12-31 --publication-date 2027-01-04 \
     --section "$VERIFIED_PUBLIC_SECTION" --pdf "$CAPTURED_PDF"
   ```

4. Use each deployment's existing parser and smoke-test runbook against the
   legacy and real new files in isolated, no-delivery mode. For consolidated
   Corn, confirm monthly corn calls/puts are not interleaved with other crops
   or weekly/CSO rows. For WTI, Gold, Silver and Copper, check only the intended
   product codes and monthly series. Reconcile representative strikes,
   expiries/underlyings, option settlements and open interest directly to the
   source. Check what the parser does if a last-trade-date field disappears;
   fail or use an independently verified exchange calendar rather than
   assuming equivalence. Confirm no analysis starts on stale dates or
   unrecognized content.
5. Only after each product passes, change its public URL, capture instructions
   and parser together, and schedule the overnight job at 7:15 a.m. Chicago on
   verified publication business days. Reuse the same target during retries;
   publication lag is awaiting data, not permission to report an older date.
   Keep a one-run/no-delivery dry check before enabling ordinary delivery.
   If a product cannot validate, leave the new path inactive and record the
   blocker, not a fallback to another product or an older settlement.

This change adds a staging gate; it does not edit a production cron, public
source URL, parser, or delivery setting.
