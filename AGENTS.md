# Saans Saathi — project context for AI coding agents

Read this file fully before writing any code. It is the single source of truth.
(AGENTS.md is an identical copy for ChatGPT/Codex.)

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

## AWS stack (region: us-east-1 unless we confirm everything works in ap-south-1)
- Amplify Hosting: React (Vite) frontend, connected to the GitHub repo
- API Gateway (HTTP API) + AWS Lambda (Python 3.12), deployed with AWS SAM (backend/template.yaml)
- Amazon Bedrock: Knowledge Base with S3 Vectors as the vector store;
  embeddings = Titan Text Embeddings V2; answer model = Amazon Nova (Lite for speed, Pro if Hindi quality needs it)
- Bedrock Guardrails: contextual grounding check
- Amazon Textract: OCR for the scanned CAQM orders (their text layer is garbage)
- S3: original PDFs (source of truth, citation links) + cleaned corpus for the KB
- DynamoDB tables: grap_state, aqi_readings, feedback
- EventBridge Scheduler: hourly AQI ingest Lambda (data.gov.in CPCB real-time AQI API)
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
  src/aqi_ingest/app.py    # scheduled hourly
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
docs/                      # PLAN.md, SOURCES.md, PROMPTS.md, EVAL_QUESTIONS.md, VIDEO.md
```

## API contract (frontend and backend must both follow this exactly)
### GET /status
```json
{ "stage": 3, "stage_name": "Severe", "since": "2026-11-06", "order_no": "...",
  "order_url": "https://<bucket>/raw/<file>.pdf",
  "aqi": { "value": 412, "category": "Severe", "updated_at": "2026-12-17T10:00:00+05:30", "station_count": 38 },
  "trend": "rising" }
```
### POST /ask
Request: `{ "question": "क्या आज BS-IV डीज़ल कार चला सकते हैं?", "lang": "auto" }`
Response:
```json
{ "answer": "...", "lang": "hi", "mode": "rag",
  "citations": [ { "order_no": "...", "date": "2026-11-06", "title": "...", "page": 3, "url": "..." } ],
  "stage": { "stage": 3, "since": "2026-11-06" },
  "disclaimer": "Not legal advice. Official CAQM orders prevail." }
```
`mode` is one of `"rules" | "rag" | "declined"`.
### POST /vehicle-check
Request: `{ "vehicle_type": "car|two_wheeler|goods|bus|taxi", "fuel": "petrol|diesel|cng|electric",
 "bs_norm": "BS-III|BS-IV|BS-VI", "district": "Delhi|Gurugram|Faridabad|Ghaziabad|Gautam Budh Nagar|Sonipat|other",
 "essential_goods": false }`
Response: `{ "verdict": "allowed|not_allowed|check_exemptions", "stage": 3, "rule_id": "S3-..",
 "explanation": "...", "explanation_hi": "...", "citation": { ... } }`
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
