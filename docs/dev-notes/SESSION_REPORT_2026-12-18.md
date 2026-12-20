# Session report: 18 Dec 2026, ~02:30 IST

Start the next session by reading this file, ENGINEERING_GUIDE.md and task_plan.md.

## Where things stand

| Item | State | Evidence |
|---|---|---|
| Region | Done | Everything is in ap-southeast-2. The one `us-east-1` left (backend/src/vehicle/app.py:65) is a correct comment. |
| Services in ap-southeast-2 | All available | Nova Lite/Pro (on-demand + `apac.` profiles), Titan Embed V2, KB `NAFNBT7LRP` ACTIVE, S3 Vectors bucket, Scheduler ENABLED, Guardrails API works but none created |
| G0 scaffold | Deployed | `/status` 200, CORS preflight returns `access-control-allow-origin: http://localhost:5173` |
| grap_state | Seeded | 1 item in GrapStateTable |
| KB / corpus | Done | Data source `QCEWBVTLWV` AVAILABLE, 7 docs ingested |
| G2 /ask | Pass, live | `scripts/g2_accept.py`: 5/5, p95 2.46 s |
| G4 AQI | **Code done, NOT deployed** | Commit `81b9eb9` (pushed). 120 backend tests pass, `sam validate --lint` + `sam build` OK, frontend build/lint/test OK |
| Live eval | **17/40** (target 35) | `eval/results_20261218_020931.md` |
| /feedback | Stub | Returns `{"ok": true}`, stores nothing |
| Guardrails | Not built | — |

API: https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com
Stack: `saans-saathi`. Bucket: `saans-saathi-corpusbucket-c06frwemvrit`.

## What G4 changed (commit 81b9eb9)
- `aqi_ingest`: reads `/saans/datagov_key` from SSM and fetches Delhi records from data.gov.in. City AQI = the mean of
  station AQIs, where a station's AQI is the max of its sub-indices; a station needs 3 or more pollutants including
  PM2.5 or PM10. Category comes from the NAQI bands. Writes to `aqi_readings` with key `city` + `ts` (the feed's hour,
  IST). A failed fetch raises, so nothing is written and Lambda's async retries (2) apply.
- `/status`: the stage comes from grap_state (with the seed file as fallback), never from AQI. `order_url` is a
  presigned link. The trend compares the newest of the last 6 readings with the oldest; a change over 10 points is
  rising or falling.
- Contract change (CLAUDE.md + AGENTS.md): `aqi` is `null` until the first reading. The frontend banner shows
  "AQI unavailable — the stage is set by the CAQM order".
- template.yaml: Status gets state + AQI table read and S3 read. AqiIngest gets AQI table write and SSM read.

## Findings to remember
- **data.gov.in hangs on Python's default User-Agent** (every attempt timed out). With a custom UA it answered in
  2.5 s with 413 records from 59 stations. Run from this PC, the new code read AQI 308, Very Poor.
- **Not yet proven:** that the Lambda in Sydney can reach api.data.gov.in. The first live invoke tests this.
- **WAQI token is invalid:** `/saans/waqi_token` returns `{"status":"error","data":"Invalid key"}`. No fallback built.
- **Git Bash rewrites `/saans/...` paths** in AWS CLI calls (ParameterNotFound). Prefix with `MSYS_NO_PATHCONV=1`,
  or use boto3.
- `sam` is not on Git Bash's PATH: use `sam.cmd`. `samconfig.toml` has `confirm_changeset = true`, so pass
  `--no-confirm-changeset` or the command waits for input.
- **Check the stage date:** `data/grap_state.json` says Stage 2 since `2026-11-17` (the date Stage 3 was revoked),
  but Stage 2 was invoked on 02.11.2026 (eval q25 expects "02.11.2026"). The banner shows "in force since 17 Nov".
  The team needs to decide which date is correct.

## Next steps, in order
1. **Deploy G4** (needs Guru's OK):
   ```sh
   cd backend && sam.cmd build && sam.cmd deploy --no-confirm-changeset --no-fail-on-empty-changeset --region ap-southeast-2
   ```
2. **G4 acceptance, live:**
   ```sh
   aws lambda invoke --function-name <AqiIngestFunction physical name> --region ap-southeast-2 out.json && cat out.json
   curl https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com/status
   ```
   Pass: the item is written, and `aqi.updated_at` in `/status` is within 2 h. If the invoke times out, mark G4 egress
   BLOCKED with the log line as evidence.
3. **G6 eval fix loop** (17/40 → 35). Main failure causes in `eval/results_20261218_020931.md`:
   - the annexure (`GRAP Schedule (Revision 29.09.2026)`) duplicates Direction 104 and gets cited instead of it
     (q14, q16, q19). Fix: drop the annexure from the KB data source (docs/NIGHT_PLAN.md N2).
   - answers paraphrase instead of quoting the clause, so required phrases are missing (q17, q20, q22–q29, q33, q34).
     Fix: make the prompt quote the clause verbatim (N3).
   - "today / in force" questions should be answered from grap_state, deterministically (N1, q25, q28).
   - wrong-mode cases: q4 (CNG auto) and q32 (open burning) answer when they should decline; q10 should decline but
     goes to the rules engine; q15, q18, q30 and q31 decline when they should answer.
   - Never edit `eval/questions.jsonl`. Put suspect rows in docs/dev-notes/EVAL_PROPOSED_FIXES.md.
4. `/feedback` storage (N5), then Guardrails (N6), then frontend live + Amplify (N8, N9), then README (N10).

Feature freeze was 18 Dec, 12:00 IST. Submit by 20 Dec, 20:00 IST.
