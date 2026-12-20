# Task plan: backend deploy (ap-southeast-2)
## Next Step
Read docs/dev-notes/SESSION_REPORT_2026-12-18.md first. Deploy G4 (needs human OK), invoke AqiIngest once, check /status has aqi.updated_at within 2 h. Then G6 fix loop on
eval 17/40.

### Done (2026-12-18)
- [x] Region ap-southeast-2 (account SCP denies other regions)
- [x] G0 deployed, /status 200, CORS preflight OK
- [x] grap_state seeded (scripts/seed_state.py), corpus in S3
- [x] KB on S3 Vectors in template.yaml; ingestion 7/7/0; IDs in Lambda env + SSM /saans/kb_id, /saans/data_source_id
- [x] G2 /ask deployed, scripts/g2_accept.py 5/5, p95 2.8 s

### Open
- [ ] AQI stale since 2026-12-19 02:00 IST: upstream, not our ingest. data.gov.in answers 200 but has 0 Delhi rows
      (only Andhra Pradesh, about 60 rows). The 15-minute schedule recovers by itself when the rows return; the UI shows
      "Data from CPCB as of <time>". Check: invoke AqiIngest, then GET /status.
- [ ] Retrieval test 4/5 (q25 misses the revocation order in raw top 3; /ask adds an in-force-order search)
- [ ] G4 AQI: code + tests done, key valid (data.gov.in stalls urllib's default User-Agent). Not deployed yet.
      WAQI fallback not built: /saans/waqi_token is rejected as "Invalid key".
- [ ] G6: eval 17/40 (eval/results_20261218_020931.md). Main causes: annexure duplicates Direction 104
      and gets cited instead; answers paraphrase instead of quoting must_include phrases
- [ ] /feedback still a stub
