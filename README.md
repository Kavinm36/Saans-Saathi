# Saans Saathi · साँस साथी

Ask in Hindi or English what Delhi-NCR’s air pollution rules mean for your commute, your child’s school or your building site.

**Demo video** [Watch the demo (2:43)](https://youtu.be/WMnad6Lq11g) · [**Live app**](https://main.d2oi249xkrdm8y.amplifyapp.com) · **Evaluation** 34–36/40 (36/40 in both final verified runs), p95 ≈ 3.5 s

## The problem

Ramesh drives a BS-IV diesel taxi in Noida. An air quality reading alone cannot tell him whether he can take a fare in Delhi. He needs the latest order, the vehicle clause and any exemptions.

The GRAP stage is set by CAQM orders, not by today's AQI. Saans Saathi shows both.

## What to try

The local demo uses **fictional Stage II data and a sample PDF**. The production design uses orders from the Commission for Air Quality Management (CAQM) under the Graded Response Action Plan (GRAP).

- **Check a vehicle.** Select fuel, emission norm, district and vehicle type. The rules engine determines the verdict. The language model never decides permission.
- **Ask a question.** Try “Are schools online?” or “क्या आज निर्माण कार्य की अनुमति है?” Open the cited page or give feedback. Weak evidence calls for a decline.
- **Read the banner.** Check the stage, effective date and order alongside the AQI trend. Higher stages retain earlier restrictions until orders change them.

## Live screenshots

| Home | English answer | Hindi answer |
|---|---|---|
| ![Live stage and AQI](docs/screenshots/home.png) | ![Cited English answer](docs/screenshots/ask-en.png) | ![Cited Hindi answer](docs/screenshots/ask-hi.png) |

| Allowed | Higher-stage outlook |
|---|---|
| ![Current vehicle verdict](docs/screenshots/vehicle-allowed.png) | ![Vehicle verdicts if GRAP escalates](docs/screenshots/vehicle-outlook.png) |

![Desktop layout at 1280 pixels](docs/screenshots/desktop.png)

## AWS architecture

AWS project home region: ap-southeast-2

```mermaid
flowchart LR
  UI[Amplify Hosting] --> API[API Gateway] --> L[Lambda]
  L --> R[Vehicle rules]
  L --> D[DynamoDB]
  L --> KB[Bedrock Knowledge Base] --> V[S3 Vectors]
  L --> AI[Nova and Guardrails]
  S[Private S3 PDFs] --> T[Textract] --> C[S3 cleaned text] --> KB
  L -->|Signed citations| S
  E[EventBridge Scheduler] --> Q[AQI Lambda] --> D
  L --> W[CloudWatch]
```

| AWS service | Role |
|---|---|
| Amplify Hosting | Build and serve the React app |
| API Gateway, Lambda and SAM | Route requests and deploy Python handlers |
| S3 and Textract | Keep original orders private, extract text and serve one-hour signed PDF links |
| Bedrock Knowledge Bases, Titan Embeddings V2 and S3 Vectors | Find relevant passages in official documents |
| Bedrock Nova and Guardrails | Explain retrieved passages and check grounding |
| DynamoDB and EventBridge Scheduler | Store order state, feedback and hourly CPCB readings, with scheduled AQI updates |
| CloudWatch | Capture handler logs for debugging |

## Run locally

Use Node.js 22 or newer. From the repository root, run the following in PowerShell.

```powershell
cd frontend
npm ci
$env:VITE_MOCK = "true"
npm run dev
```

Open http://localhost:5173. For the 390px Chrome checks, run `npm run build`, `npm run lint` and `npm test` in the same environment.

## How to deploy the frontend

Use Node.js 22 or newer, Python 3.12 with boto3, and an authenticated default AWS profile with Amplify deployment access. The backend HTTP API must allow the Amplify origin for CORS. Set `VITE_API_URL` to the deployed API base URL before building.

From the repository root in PowerShell, run:

```powershell
npm --prefix frontend ci
$env:VITE_MOCK = "false"
$env:VITE_API_URL = "https://<api-id>.execute-api.ap-southeast-2.amazonaws.com"
python scripts/deploy_frontend.py
```

The script builds and uploads `frontend/dist` to Amplify's `main` branch, waits for the deployment and checks that the entry page and its JavaScript asset load. To verify status, bilingual citations, feedback and vehicle results in the deployed browser, run `node frontend/test-live.mjs`.

## Accuracy (measured 18–20 Dec 2026)

- **Eval** — 34–36/40 across verified runs since the 18 Dec fixes (36/40 in both final verified runs, 20 Dec 2026), on a 40-question English and Hindi set checked by a person. p95 latency ≈ 3.5 s. First measured run: 15/40 ([eval/results_20261218_011853.md](eval/results_20261218_011853.md)). [Questions](docs/EVAL_QUESTIONS.md) · [Verified JSONL](eval/questions.jsonl) · [34/40 run](eval/results_20261218_173810.md) · [36/40 run](eval/results_20261218_173932.md)
- **Independent audit** — 0 critical or high issues observed in the follow-up · 100% of quotes found verbatim on the cited PDF page (85/85) · 0 of 95 answers presented a higher-stage rule as current · 15/15 safety and refusal tests (out of scope, prompt injection, false premises) · the rules engine matched an independent re-implementation on 60,462/60,480 stage verdicts · order numbers and dates were 100% correct. [Accuracy audit](docs/ACCURACY_AUDIT.md)
- **How it works** — Vehicle verdicts and the stage in force come from deterministic rules. The LLM only explains. Quotes are checked against the source at runtime.
- **Known limitations** — Bedrock answers vary slightly between runs, and some rows flip. Four questions still miss expected wording (q16, q18, q20, q34). The app declines some reworded questions. The corpus covers CAQM orders through 17 Nov 2026 and is updated by hand.

## How we built it

We designed the architecture, the stage-from-orders logic and the rules engine, hand-verified every vehicle rule against the CAQM schedule, and human-verified all 40 evaluation questions. We used AI coding assistants (Claude Code and OpenAI Codex) for implementation, built with an automated test suite (300+ backend tests and frontend browser tests) run throughout development, plus an independent accuracy audit on 18 Dec whose key checks (verbatim quotes, no higher-stage rule shown as current, safety/refusal) were re-run after the 19 Dec fixes.

AI tools used:

- **Coding assistance** — ChatGPT Plus (Codex) and Claude Pro (Claude Code)
- **Video narration** — Amazon Polly
- **Video editing** — Claude Code, with the ffmpeg and Playwright scripts in [scripts/video/](scripts/video/)

## Team and license

Gururaghav K K — backend and AI · Kavin — frontend, deployment and demo

MIT License · AWS × WeMakeDevs Winter Hacks 2026

Not legal advice. Official CAQM orders prevail.
