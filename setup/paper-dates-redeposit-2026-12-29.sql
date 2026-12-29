-- PARALLAX one-off (Dec 29, QA): re-date the papers whose Crossref publication fields were re-deposited 12+ months
-- after their DOI was registered, so they were dated as new. Found by checking all 29,653 crossref-published
-- papers (year >= 2025) against Crossref's "created" dates on Dec 29; 29,142 answered, 20 affected:
--   W3009940167  10.24875/aidsrev.m20000028  DOI created 2020-03-06, dated 2025-12-02
--   W3010080382  10.24875/aidsrev.m20000029  DOI created 2020-03-06, dated 2025-12-02
--   W3177114387  10.23866/brnrev:2020-0003  DOI created 2021-06-22, dated 2026-12-28
--   W4225978442  10.24875/cirue.m20000302  DOI created 2023-11-16, dated 2026-09-30
--   W4256490269  10.14203/widyariset.3.1.2017.81-94  DOI created 2017-08-22, dated 2026-08-19
--   W4353043863  10.24875/aidsrev.m23000061  DOI created 2023-03-22, dated 2025-12-02
--   W4386315171  10.31223/x5p66z  DOI created 2023-08-31, dated 2025-03-22
--   W4390814831  10.31224/3471  DOI created 2024-01-12, dated 2026-12-02
--   W4401401211  10.61577/jec.2024.100008  DOI created 2024-08-07, dated 2026-02-19
--   W4403371842  10.5187/jast.2024.e95  DOI created 2024-10-13, dated 2025-11-30
--   W4405311628  10.24875/kranion.m24000085  DOI created 2024-12-12, dated 2026-05-12
--   W4405675772  10.35208/ert.1531974  DOI created 2024-12-22, dated 2025-12-31
--   W4407251188  10.24875/kranion.m25000091  DOI created 2025-02-07, dated 2026-05-12
--   W4412806718  10.4269/ajtmh.25-0110  DOI created 2025-07-31, dated 2026-11-03
--   W4412806750  10.4269/ajtmh.24-0870  DOI created 2025-07-31, dated 2026-11-03
--   W4413289071  10.1214/25-ba1546  DOI created 2025-08-18, dated 2026-12-01
--   W4415478225  10.4269/ajtmh.25-0204  DOI created 2025-10-23, dated 2026-11-03
--   W4415968011  10.2308/jfar-2024-021  DOI created 2025-11-06, dated 2026-11-10
--   W4417345063  10.23866/brnrev:2025-m0141  DOI created 2025-12-15, dated 2026-12-28
--   W7115581862  10.23866/brnrev:2025-m0145  DOI created 2025-12-15, dated 2026-12-28
-- Run after deploying news with the re-deposit rule; the next dates run re-dates them as crossref-created.
-- Undo: none needed (the next run sets them again; to keep the old dates, don't run this).
update papers set published_on = null, date_source = null, date_precision = null
where date_source = 'crossref-published' and id in (
  'W3009940167',
  'W3010080382',
  'W3177114387',
  'W4225978442',
  'W4256490269',
  'W4353043863',
  'W4386315171',
  'W4390814831',
  'W4401401211',
  'W4403371842',
  'W4405311628',
  'W4405675772',
  'W4407251188',
  'W4412806718',
  'W4412806750',
  'W4413289071',
  'W4415478225',
  'W4415968011',
  'W4417345063',
  'W7115581862'
);
