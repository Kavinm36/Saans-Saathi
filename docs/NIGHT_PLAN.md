# Night plan (autonomous run, 18 Dec 2026). State file: tick boxes as you finish.
Status values: [ ] todo · [x] done · [B] blocked (write the reason on the same line)

- [ ] N1 Current-stage questions are deterministic: route "what stage / today / in force / since when / revoked" questions
      to grap_state (DynamoDB) + the cited order, mode "rules", like the vehicle engine. Fixes q25-type misses.
- [ ] N2 Duplicate corpus: the annexure duplicates Direction 104. Exclude the duplicate annexure from the KB data source
      (keep the PDF in raw/ for reference), re-run ingestion (expect 6 indexed, 0 failed), re-run the retrieval test (target 5/5).
- [ ] N3 Answer prompt: quote the key clause verbatim in quotation marks inside the answer (EN), then explain; Hindi answers
      also include the quoted English clause. Never invent. Keep declines.
- [ ] N4 G4 AQI: implement aqi_ingest + /status for real with tests (mock HTTP and DynamoDB). 10 s timeout, retry/backoff,
      keep last good reading, never crash /status. Sources in order:
      (a) data.gov.in "Real time Air Quality Index from various locations" (key in SSM /saans/datagov_key, ap-southeast-2).
          Its catalogue page says the API may no longer exist; if it times out / 5xx / 403 after 3 tries, use (b).
      (b) WAQI (aqicn.org) feed API, token in SSM /saans/waqi_token. WAQI reports the US EPA AQI scale, NOT India's NAQI:
          store scale="US-EPA (WAQI)", show it in /status (add an optional "aqi.source" and "aqi.scale" to the contract in
          CLAUDE.md + AGENTS.md), and do NOT map it to CPCB categories (category = null; frontend shows "US AQI" label).
          Attribute WAQI in the UI footer. Use Delhi stations only.
      (c) If neither works, /status returns aqi = null and the banner says "AQI unavailable - stage is set by CAQM order".
      Mark [B] only the live part if no source works; the code + tests must still be done.
- [ ] N5 /feedback: store {answer_id, helpful, question, ts} in the feedback table; test; deploy.
- [ ] N6 Guardrails: add a Bedrock Guardrail with contextual grounding check to /ask (template.yaml); grounding fail -> declined. Test.
- [ ] N7 Eval fix loop (max 6 full runs of run_eval.py --api): fix causes, never hard-code answers, never edit eval/questions.jsonl
      or docs/EVAL_QUESTIONS.md. If an eval row looks wrong, write it to docs/EVAL_PROPOSED_FIXES.md for Kavin. Target >= 34/40.
- [ ] N8 Frontend live: frontend/.env.production with VITE_API_URL=<API URL>, VITE_MOCK=false. Fix any contract mismatches.
      Run all frontend tests in mock mode AND a live smoke test (/status, /ask EN+HI, /vehicle-check, /feedback) from the browser test.
- [ ] N9 Amplify: deploy frontend/dist to AWS Amplify Hosting in ap-southeast-2 by CLI (manual deployment: create-app,
      create-branch main, create-deployment, upload zip, start-deployment). Add the Amplify URL to the API CORS allow list
      (template parameter AmplifyDomain), sam deploy, verify no CORS errors at 390px on the live URL. Save screenshots.
- [ ] N10 README: live URL, eval score (honest, with date and how many rows are human-verified), architecture (Mermaid),
      AWS services table, region note (project home region ap-southeast-2), AI tools used. Keep [DEMO_VIDEO_LINK].
- [ ] N11 Write docs/MORNING_REPORT.md: what's done, live URLs, eval score before/after, blocked items, exact next steps for
      Kavin and Guru, AWS resources created, estimated cost so far. Then create NIGHT_DONE.md.
