# Saans Saathi · साँस साथी

Ask in Hindi or English what Delhi-NCR’s air pollution rules mean for your commute, your child’s school or your building site.

**Demo video** [DEMO_VIDEO_LINK] · **Live app** [LIVE_URL] · **Evaluation** [EVAL_SCORE]

## The problem

Ramesh drives a BS-IV diesel taxi in Noida. An air quality reading alone cannot tell him whether he can take a fare in Delhi. He needs the latest order, the vehicle clause and any exemptions.

The GRAP stage is set by CAQM orders, not by today's AQI. Saans Saathi shows both.

## What to try

The local demo uses **fictional Stage II data and a sample PDF**. The production design uses orders from the Commission for Air Quality Management (CAQM) under the Graded Response Action Plan (GRAP).

- **Check a vehicle.** Select fuel, emission norm, district and vehicle type. The rules engine determines the verdict. The language model never decides permission.
- **Ask a question.** Try “Are schools online?” or “क्या आज निर्माण कार्य की अनुमति है?” Open the cited page or give feedback. Weak evidence calls for a decline.
- **Read the banner.** Check the stage, effective date and order alongside the AQI trend. Higher stages retain earlier restrictions until orders change them.

## Screenshots

| Home | Ask | GRAP explained | Vehicle form |
|---|---|---|---|
| ![Stage and AQI](frontend/.screenshots/home.png) | ![Cited chat](frontend/.screenshots/ask.png) | ![First visit](frontend/.screenshots/explainer.png) | ![Vehicle details](frontend/.screenshots/form.png) |

| Allowed | Not allowed | Check exemptions | Hindi |
|---|---|---|---|
| ![Allowed](frontend/.screenshots/allowed.png) | ![Not allowed](frontend/.screenshots/not_allowed.png) | ![Check exemptions](frontend/.screenshots/check_exemptions.png) | ![Hindi verdict](frontend/.screenshots/vehicle.png) |

## AWS architecture

Target deployment for the live app. The mock runs entirely in the browser.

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

## Deploy

1. Follow the [Amplify guide](frontend/AMPLIFY.md) with app root `frontend` and `VITE_MOCK=true` for the demo.
2. For live integration, build and deploy [the SAM stack](backend/template.yaml) from `backend/` using `sam build` and `sam deploy --guided` in `ap-southeast-2`. Set `AmplifyDomain` to the exact hosting origin for CORS.
3. Before switching to live mode, verify the [source register](docs/SOURCES.md), seed the active order, configure ingestion and Bedrock, and verify the rules and citations. Set `VITE_API_URL` to the deployed API base URL and `VITE_MOCK=false`. Rebuild and test the browser against the API.

## Evaluation

**[EVAL_SCORE]** on [40 bilingual questions](docs/EVAL_QUESTIONS.md). The [JSONL draft](eval/questions.jsonl) awaits human review. Score the deployed API after verification, including correct declines. No measured result is available yet.

## Team and license

Gururaghav K K — backend and AI · Kavin — frontend, deployment and demo

AI tools used: ChatGPT Plus (Codex), Claude Pro (Claude Code)

MIT License · AWS × WeMakeDevs Winter Hacks 2026

Not legal advice. Official CAQM orders prevail.
