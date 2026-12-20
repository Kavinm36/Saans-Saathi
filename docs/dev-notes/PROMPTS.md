# Copy-paste prompts

Note: CLAUDE.md is now [ENGINEERING_GUIDE.md](ENGINEERING_GUIDE.md). AGENTS.md was a copy of it for Codex. The prompts below are kept as used.

How to use:
- **Gururaghav → Claude Code** (Claude Desktop → "Code" tab, open folder `D:\Saans Saathi`). Backend + AI.
- **Kavin → ChatGPT (Codex or chat)**. Frontend + deploy + docs.
- Paste ONE prompt at a time. Wait until it works. Commit. Then the next.
- Every prompt starts with "Read CLAUDE.md" (Codex: "Read AGENTS.md") so the agent has full context.
- Claude Pro usage is shared between chat and Claude Code with a 5-hour window — don't waste it on research; use ChatGPT for that.

---------------------------------------------------------------------
## GURURAGHAV — Claude Code prompts (backend & AI)

### G0 — Scaffold backend (Day 1, now)
```
Read CLAUDE.md fully. Create the backend skeleton exactly as in "Repo layout":
backend/template.yaml (AWS SAM) with an HTTP API, four Python 3.12 Lambdas (ask, vehicle, status,
aqi_ingest), DynamoDB tables grap_state, aqi_readings, feedback (on-demand billing), an EventBridge
Scheduler rule running aqi_ingest hourly, CORS for http://localhost:5173 and an AmplifyDomain parameter,
30s timeout, 512MB. Add src/common with ddb and bedrock helpers. Each handler returns a hard-coded
response matching the API contract in CLAUDE.md so the frontend can start today.
Add backend/README.md with exact commands: sam build, sam deploy --guided (region ap-southeast-2),
how to get the API URL. Do not add anything not in CLAUDE.md. Show me the file tree when done.
```

### G1 — Corpus pipeline (Day 1)
```
Read CLAUDE.md. Write scripts/preprocess_pdfs.py:
- input: every PDF in docs/ (copy them into data/raw/ first)
- PDFs with a clean text layer (direction-104..., 01fcdebf...) → extract with pypdf per page
- scanned orders → Amazon Textract (start_document_text_detection via S3, poll, per-page text)
- output data/clean/<name>.txt with "=== PAGE n ===" markers, plus <name>.txt.metadata.json in the
  Bedrock Knowledge Base metadata format with attributes: order_no, date (YYYY-MM-DD), subject,
  stage, effect (invoke|revoke|schedule|precaution), source_file, official_url — read these from
  data/sources.csv.
Write scripts/upload_corpus.py to upload data/raw and data/clean to the S3 bucket from env
CORPUS_BUCKET and start a KB ingestion job (env KB_ID, DATA_SOURCE_ID).
Use env vars only, no hard-coded IDs. Print a summary table at the end.
```

### G2 — Knowledge Base + /ask (Day 1 evening)
(Before this: create the KB in the Bedrock console → data source = the S3 clean/ prefix →
vector store "Quick create" S3 Vectors → embeddings Titan Text Embeddings V2. Note KB_ID.)
```
Read CLAUDE.md. Implement src/ask/app.py for POST /ask:
1. detect language (hi/en; Devanagari or Hinglish → hi)
2. if hi, translate the question to English with Amazon Nova via the Bedrock Converse API (retrieval query only)
3. bedrock-agent-runtime retrieve() from KB_ID, top 6, with metadata
4. if no chunk above a score threshold (env MIN_SCORE, default 0.4) → mode "declined"
5. generate the answer with Nova (model id from env ANSWER_MODEL_ID) using a strict system prompt:
   answer ONLY from the provided chunks, say which stage applies, reply in the user's language,
   max 120 words, never guess; if chunks don't answer, reply exactly DECLINE
6. if the model says DECLINE → mode "declined" with a pointer to the most relevant order
7. build citations from chunk metadata + page markers, url = S3 URL of the raw PDF
8. include current stage from DynamoDB grap_state
Return the exact JSON contract from CLAUDE.md. Add unit tests with mocked boto3. Keep handler < 200 lines.
```

### G3 — Rules engine (Day 2 morning) — the differentiator
```
Read CLAUDE.md and docs/direction-104_revised_grap_schedule_sep_2026.pdf (use pdftotext).
Step 1: extract EVERY vehicle-related action from the revised schedule (all 4 stages) into
data/rules/grap_rules.json using the schema in CLAUDE.md. Copy clause text verbatim, record page and
clause number. Mark anything ambiguous with "needs_review": true. Do NOT invent rules.
Step 2: implement src/vehicle/app.py: load the rules, get current stage from grap_state, apply ALL
rules with stage <= current stage (stages are cumulative), match vehicle_type/fuel/bs_norm/district,
apply exemptions (essential_goods), return verdict + rule_id + clause + citation + a one-sentence
explanation in English and Hindi (Nova only rewrites the clause, it must not change the verdict).
Step 3: write tests: one test per rule plus 10 edge cases. Print a table of the rules so we can
hand-verify each against the PDF.
```

### G4 — Status + AQI ingest (Day 2)
```
Read CLAUDE.md. Implement src/aqi_ingest/app.py: call the data.gov.in "Real time Air Quality Index
from various locations" API (key from SSM parameter /saans/datagov_key), filter Delhi stations,
compute the city average of AQI where available plus station_count and timestamp, write to
aqi_readings. Compute trend (rising/falling/steady) from the last 6 readings.
Implement src/status/app.py returning the /status contract: stage from grap_state (seeded from
data/grap_state.json by a script scripts/seed_state.py), AQI + trend from aqi_readings.
Handle API failure gracefully (return last good reading with its timestamp).
```

### G5 — Grounding + eval (Day 2 afternoon)
```
Read CLAUDE.md. (1) Add a Bedrock Guardrail contextual grounding check to /ask (guardrail id/version
from env); if grounding fails → mode "declined". (2) Write scripts/run_eval.py: reads
eval/questions.jsonl (fields: id, lang, question, expected_mode, must_include[], expected_order_no),
calls the deployed /ask, scores: correct mode, all must_include terms present, cited order matches.
Print per-question PASS/FAIL and the total. Save results to eval/results_<timestamp>.md.
```

### G6 — Fix loop (Day 3)
```
Here is eval/results_<latest>.md. For each FAIL, find the cause (retrieval, prompt, metadata,
translation, threshold) and fix the smallest thing. Re-run. Do not overfit by hard-coding answers.
Report before/after score.
```

---------------------------------------------------------------------
## KAVIN — ChatGPT / Codex prompts (frontend, deploy, docs)

### K0 — Frontend scaffold (Day 1, now)
```
Read AGENTS.md fully. In frontend/, create a React + Vite + TypeScript + Tailwind app, mobile-first.
Name: "Saans Saathi" (साँस साथी). Layout top to bottom:
1. StageBanner — current GRAP stage (colour-coded: I yellow, II orange, III red, IV maroon),
   "in force since <date>, order <no>" with a link, AQI value + category + "updated X min ago" + trend arrow.
2. Two tabs: "Ask" (chat) and "Check my vehicle".
3. Footer disclaimer: "Not legal advice. Official CAQM orders prevail."
API base URL from VITE_API_URL. Use the exact API contract in AGENTS.md. Create src/api.ts with typed
functions and a MOCK mode (VITE_MOCK=true) returning realistic sample data so I can build the UI before
the backend is live. Language toggle EN / हिं stored in state.
```

### K1 — Chat screen
```
Read AGENTS.md. Build the Ask tab: chat bubbles, input with send button, 4 suggestion chips
(EN: "Can I drive my BS-IV diesel car today?", "Are schools online?", "Is construction allowed?";
HI: "क्या आज निर्माण कार्य की अनुमति है?"). Each answer shows: text, a mode badge
(Rules = green "Verified rule", RAG = blue "From official order", Declined = grey "Not sure — read the order"),
citation chips (order no + date + page) that open the PDF link in a new tab, thumbs up/down → POST /feedback.
Loading skeleton, error state with retry. Accessible (aria labels), large tap targets.
```

### K2 — Vehicle check card
```
Read AGENTS.md. Build the "Check my vehicle" tab: dropdowns for vehicle type, fuel, BS norm, district,
and an "carrying essential goods" toggle. Submit → POST /vehicle-check. Show a big result card:
green ✅ ALLOWED / red ⛔ NOT ALLOWED / amber ⚠️ CHECK EXEMPTIONS, the stage, the exact clause text,
the explanation in the selected language, and the citation link. Add a "Share" button that copies a
short text summary. Must look great in a 390px-wide phone screenshot.
```

### K3 — Deploy on Amplify
```
Give me step-by-step instructions (console clicks) to deploy frontend/ from the GitHub repo
Kavinm36/Saans-Saathi on AWS Amplify Hosting: monorepo app root = frontend, build settings
(amplify.yml), environment variable VITE_API_URL, and how to add the Amplify domain to the backend
CORS parameter. Also write frontend/amplify.yml.
```

### K4 — README + diagram (Day 3)
```
Read AGENTS.md. Write README.md: one-line pitch, demo video placeholder, the problem (with the
"stage comes from orders, not AQI" insight), features, architecture diagram as Mermaid, AWS services
table (service → what it does in Saans Saathi), how to run locally and deploy, evaluation score
section (placeholder), "AI tools used" (ChatGPT Plus, Claude Pro / Claude Code), team, MIT license,
disclaimer. Make it scannable for a judge in 60 seconds.
```

### K5 — Polish
```
Read AGENTS.md. Review the UI for: Hindi font rendering (use Noto Sans Devanagari), contrast (WCAG AA),
empty states, slow-network state, and a first-time "What is GRAP?" 3-line explainer. Keep the bundle small.
```
