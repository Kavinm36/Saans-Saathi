# Saans Saathi — project context for AI coding agents

Read this file fully before writing any code. It is the single source of truth.
(Formerly CLAUDE.md, with a copy for Codex in AGENTS.md.)

## What we are building
Saans Saathi is a bilingual (Hindi + English) assistant that tells people in Delhi-NCR
what is allowed and banned under GRAP (Graded Response Action Plan) today, and always
cites the official CAQM order it relied on.

Hackathon: AWS x WeMakeDevs Winter Hacks, Dec 17–20, 2026 (submission closes Dec 20, midnight IST).
Team: Gururaghav (backend + AI) and Kavin (frontend + deploy + video).
Judging: idea & impact, built on AWS, design & usability, execution, demo video (<3 min, must SHOW AWS).

Target user for the demo: "Ramesh", a Noida cab driver with a BS-IV diesel car, plus a parent
asking about school, plus a contractor asking about construction.

## Golden rules (never break these)
1. The GRAP stage in force comes from the latest CAQM ORDER, never from the AQI number.
   AQI is only a "trend / stage may change" signal. Store stage + order no + date + link.
2. Higher stages include all lower-stage actions. Revocation orders also matter.
3. Vehicle yes/no verdicts come from the deterministic RULES ENGINE (data/rules/grap_rules.json),
   never from the LLM. The LLM only explains.
4. Every answer cites: order number, date, page, link to the PDF in S3. No citation = no answer.
5. If retrieval/grounding is weak, decline: "Not sure — please read order X" (mode = "declined").
6. Languages: Hindi and English only. Answer in the language the user asked in.
7. Not legal advice — show a one-line disclaimer in the UI.
8. No secrets in the repo. Use env vars / SSM Parameter Store. `.env` is gitignored.
9. Keep it simple: one feature that works beats five that almost do. Feature freeze Dec 18, 12:00 IST.

## AWS stack (region: ap-southeast-2, the account home region; an SCP denies regional services in every other region)
- Amplify Hosting: React (Vite) frontend, connected to the GitHub repo
- API Gateway (HTTP API) + AWS Lambda (Python 3.12), deployed with AWS SAM (backend/template.yaml)
- Amazon Bedrock: Knowledge Base with S3 Vectors as the vector store;
  embeddings = Titan Text Embeddings V2; answer model = Amazon Nova (Lite for speed, Pro if Hindi quality needs it)
- Bedrock Guardrails: contextual grounding check
- Amazon Textract: OCR for the scanned CAQM orders (their text layer is garbage)
- S3: original PDFs (source of truth, citation links) + cleaned corpus for the KB
- DynamoDB tables: grap_state, aqi_readings, feedback
- EventBridge Scheduler: AQI ingest Lambda every 15 minutes (data.gov.in CPCB real-time AQI API)
- CloudWatch: logs (shown in the demo video)
- NEVER use OpenSearch Serverless (hourly cost). Set a $10 AWS budget alert.

## Repo layout
```
backend/
  template.yaml            # SAM: HTTP API, Lambdas, DynamoDB tables, Scheduler
  src/common/              # bedrock client, citations, language detect, ddb helpers
  src/ask/app.py           # POST /ask
  src/vehicle/app.py       # POST /vehicle-check  (rules engine)
  src/status/app.py        # GET  /status
  src/aqi_ingest/app.py    # scheduled every 15 minutes
  tests/
data/
  raw/                     # original PDFs (same as docs/sources pdfs)
  clean/                   # Textract output: <id>.txt + <id>.txt.metadata.json
  rules/grap_rules.json    # hand-verified structured GRAP actions
  grap_state.json          # seed for current stage
  sources.csv
scripts/
  preprocess_pdfs.py       # Textract -> clean text + KB metadata sidecars
  upload_corpus.py         # push raw + clean to S3, start KB ingestion job
  run_eval.py              # runs eval/questions.jsonl against /ask, prints score
eval/questions.jsonl
frontend/                  # React + Vite + Tailwind
docs/                      # PLAN.md, SOURCES.md, EVAL_QUESTIONS.md, VIDEO.md; working notes in dev-notes/
```

## API contract (frontend and backend must both follow this exactly)
### GET /status
```json
{ "stage": 3, "stage_name": "Severe", "since": "2026-11-06", "order_no": "...",
  "order_url": "https://<bucket>/raw/<file>.pdf",
  "latest_order_no": "...", "latest_order_date": "2026-11-17",
  "aqi": { "value": 412, "category": "Severe", "updated_at": "2026-12-17T10:00:00+05:30", "station_count": 38 },
  "trend": "rising" }
```
`since` + `order_no` + `order_url` = the order that invoked the stage in force; `latest_order_no` +
`latest_order_date` = the newest CAQM order (e.g. a revocation that keeps this stage). Banner:
"In force since 2 Nov 2026 · latest order 17 Nov 2026".
`aqi` is `null` until the first reading is stored. After that a failed fetch keeps the last good reading.
### POST /ask
Request: `{ "question": "क्या आज BS-IV डीज़ल कार चला सकते हैं?", "lang": "auto" }`
Response:
```json
{ "answer_id": "<uuid>", "answer": "...", "lang": "hi", "mode": "rag",
  "citations": [ { "order_no": "...", "date": "2026-11-06", "title": "...", "page": 3, "url": "..." } ],
  "stage": { "stage": 3, "since": "2026-11-06" },
  "disclaimer": "Not legal advice. Official CAQM orders prevail." }
```
`mode` is one of `"rules" | "rag" | "declined"`.
### POST /vehicle-check
Request: `{ "vehicle_type": "car|two_wheeler|goods|bus|taxi", "fuel": "petrol|diesel|cng|electric",
 "bs_norm": "BS-III|BS-IV|BS-VI", "district": "Delhi|Gurugram|Faridabad|Ghaziabad|Gautam Budh Nagar|Sonipat|other",
 "essential_goods": false,
 "goods_class": "LGV|MGV|HGV", "registered_in": "delhi|outside", "interstate_bus": false }`
`goods_class`, `registered_in` and `interstate_bus` are optional (omit or null = unknown). They make the
truck and bus rules definite; when one is needed but missing, the verdict is `check_exemptions` and
`missing_fields` lists it. `explanation` holds the verdict sentence, the quoted clause (plus its exemption and
conditions); general advisory notes are only in `advisories`. `essential_goods` never changes the verdict (the revised schedule has no such
exemption); when true, the explanation adds that note.
Response: `{ "verdict": "allowed|not_allowed|check_exemptions", "stage": 3, "rule_id": "S3-..",
 "explanation": "...", "explanation_hi": "...", "citation": { ... },
 "advisories": [ { "text_en": "...", "text_hi": "...", "rule_id": "S1-..", "page": 14 } ],
 "missing_fields": [ "goods_class" | "registered_in" | "interstate_bus" ],
 "outlook": [ { "stage": 4, "verdict": "allowed|not_allowed|check_exemptions", "rule_id": "S4-..", "citation": { ... } } ] }`
`outlook` = what the same rules engine says at every stage above the current one (empty at Stage IV).
### POST /feedback
`{ "question": "...", "answer_id": "...", "helpful": true }`

## Rules JSON shape (values MUST be copied from Direction No. 104 / revised schedule, then hand-checked)
```json
{ "schedule": "GRAP revised 29.09.2026 (Direction No. 104)",
  "rules": [ { "rule_id": "S3-VEH-01", "stage": 3, "category": "vehicles",
      "applies_to": { "vehicle_type": ["car"], "fuel": ["diesel"], "bs_norm": ["BS-IV","BS-III"],
                      "districts": ["Delhi","Gurugram","Faridabad","Ghaziabad","Gautam Budh Nagar","Sonipat"] },
      "effect": "not_allowed", "exemptions": ["..."],
      "text_en": "<exact clause>", "source": { "file": "direction-104_...pdf", "page": 0, "clause": "" } } ] }
```
(The example above shows the SHAPE only. Do not trust its values — fill from the PDF.)

## Coding conventions
- Python 3.12, boto3, no heavy frameworks in Lambda. Type hints. Small functions.
- Lambda timeout 30 s, memory 512 MB. Log JSON to CloudWatch.
- CORS on the HTTP API for the Amplify domain + localhost:5173.
- Frontend: React + Vite + TypeScript + Tailwind, mobile-first, API base URL from `VITE_API_URL`.
- Commit small and often with clear messages (judges check that repo history matches event dates).

## Definition of done
- Deployed URL works on a phone; Hindi and English questions answered with clickable citations.
- Vehicle check gives a correct verdict for every row in the rules JSON.
- eval/run_eval.py score recorded in README (target >= 35/40, with honest declines counted).
- README: problem, demo video, architecture diagram, AWS services, setup, eval score,
  AI tools used (ChatGPT Plus, Claude Pro / Claude Code), team, license.

## Workflow & testing gates (MANDATORY for every agent session)
1. Before coding, write a todo list for the task. Work one item at a time.
2. A task is DONE only when every acceptance test below for that task has been RUN and PASSED,
   and you paste the real command output (not a summary) into your final message.
3. If a test cannot run (missing AWS credentials, no Docker, missing key), do NOT mark done.
   Mark it BLOCKED, say exactly what the human must do, and continue with everything else you can test.
4. Never fake a pass: no hard-coded answers to make tests green, no skipping, no mocking the thing under test.
5. After a task passes: `git add -A && git commit -m "<task id>: <what>"` (small commits; do not push unless asked).
6. Raw PDFs stay private in S3. Citation links are presigned GET URLs (1 hour) generated by the Lambda.

### Prerequisites check (run first in every session)
`python --version` (3.12), `aws --version`, `aws sts get-caller-identity`, `sam --version`,
`node --version` (frontend), `docker --version` (optional, for sam local). Report what is missing.

### Acceptance tests per task
**G0 backend scaffold**
- `sam validate --lint` passes; `sam build` succeeds
- `pytest backend/tests -q` passes (handlers called directly with sample API Gateway events)
- every handler response matches the API contract keys exactly (test asserts the keys)
- after `sam deploy`: `curl <API>/status` → HTTP 200 + contract JSON; `curl -X OPTIONS` with
  `Origin: http://localhost:5173` returns `access-control-allow-origin`
**G1 corpus pipeline**
- every PDF in data/raw has data/clean/<name>.txt AND <name>.txt.metadata.json
- each .txt has "=== PAGE n ===" markers, page count equals the PDF page count
- OCR sanity: each .txt contains "Commission" or "GRAP"; ratio of non-alphanumeric junk < 15%
- each metadata file is valid JSON of the form {"metadataAttributes": {...}} with order_no, date, stage, effect, source_file
- after upload: KB ingestion job status COMPLETE, failed document count 0 (print the job stats)
**G2 /ask**
- retrieval test: 5 known questions each return the expected source_file in the top 3 chunks
- English question → mode "rag", ≥1 citation, presigned URL returns HTTP 200 on GET
- Hindi question → answer in Devanagari, ≥1 citation
- out-of-scope question ("Does GRAP apply in Bengaluru?") → mode "declined"
- p95 latency of 5 calls < 10 s (print timings)
**G3 rules engine**
- grap_rules.json validates against the schema; print the table of all rules + count of needs_review
- one pytest per rule + 10 edge cases, all pass; verdict never comes from the LLM (test with Bedrock mocked to return the opposite verdict — verdict must not change)
**G4 status + AQI**
- invoking aqi_ingest writes an item to aqi_readings (print it); /status returns aqi.updated_at within 2 h
- with the data.gov.in call forced to fail, /status still returns the last good reading
**G5 grounding + eval**
- run_eval.py runs against the deployed API, writes eval/results_<ts>.md, prints total score
**Frontend tasks (K0–K5)**
- `npm run build` passes with zero TypeScript errors; `npm run lint` clean
- mock mode renders all three states (rules / rag / declined) and the vehicle card's three verdicts
- with VITE_API_URL set: real /status and /ask calls succeed in the browser (no CORS errors in console)

## Project skills (third-party tooling in .claude/skills and .agents/skills, local only, not in the repo)
- planning-with-files: use for multi-step tasks (G1–G6, K0–K5). Keep its docs/dev-notes/task_plan.md / progress.md
  in sync with docs/PLAN.md; docs/PLAN.md stays the team-level source of truth.
- unslop: use for frontend polish (K5) — keep the stage colours and the vehicle verdict card as the "one bright element".
- prompt-master: only when we ask for a prompt for another AI tool (e.g. video voiceover, image for the hero).
- ponytail: use on any coding task. Smallest change that fully solves it.
  Sub-commands: `/ponytail review` (a change), `audit` (whole repo), `debt` (list `shortcut:` comments),
  `task-to-pr`, `help`, `gain`.
