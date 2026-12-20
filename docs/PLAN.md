# Saans Saathi — team plan (from our planning chat)

## Event facts
- Winter Hacks (Bharat Builds Tour #3), online, 17 Dec 08:00 IST → 20 Dec 23:59 IST.
- Submit: public repo + short writeup + YouTube demo (<3 min, public/unlisted, viewable signed out, MUST show AWS in use).
- Judging: idea & impact · built on AWS · design & usability · execution · demo video. No live demo.
- Rules: AI tools allowed but LIST them in the writeup. No code from before the event. Repo history must match event dates.
- Fast-track interview: up to 10 students from top projects, 2027/2028 batch only, not guaranteed.

## The one insight that wins
The GRAP stage in force is set by CAQM orders, not by today's AQI number. Most pollution apps
get this wrong. Saans Saathi shows: "Stage in force (since date, order no.)" + "AQI trend".

## Winning features (priority order)
1. Vehicle check card → deterministic rules engine, verified clause, citation (never AI-decided)
2. Ask in Hindi/English → RAG over official orders, clickable citations, declines when unsure
3. Stage banner with order link + live AQI trend
4. Measured accuracy: "__/40 on our test set" in README + video
5. (Only if ahead) Polly reads answer aloud in Hindi

Out of scope: WhatsApp, logins, auto-scraping new orders (admin adds them — honest design), other states.

## Roles
| | Gururaghav | Kavin |
|---|---|---|
| Owns | Backend, AWS setup, RAG, rules engine, eval | Frontend, Amplify deploy, sources, README, video |
| AI tool | Claude Code (Claude Pro) | ChatGPT Plus (Codex/chat) |
| Folders | backend/, scripts/, data/, eval/ | frontend/, docs/, README.md |

## Timeline
### Day 1 — Thu 17 Dec (today)
- 12:30–13:30 Repo + AWS account access + budget alert (both)
- 13:30–17:00 G0 + G1 (Guru) · K0 + K1 on mock data (Kavin) · Kavin also: missing orders + sources.csv
- 17:00–20:00 KB created + ingestion · G2 · first `sam deploy`
- 20:00–23:00 Frontend talks to real /ask. **Goal: question in browser → cited answer.**
### Day 2 — Fri 18 Dec
- Morning: G3 rules engine (Guru) · K2 vehicle card (Kavin) · both hand-verify rules JSON vs PDF
- **12:00 FEATURE FREEZE**
- Afternoon: G4 status/AQI · G5 eval · K3 Amplify deploy
- Evening: first full eval run, record score
### Day 3 — Sat 19 Dec
- Morning: G6 fix loop · K5 polish
- Afternoon: record video (script in docs/VIDEO.md — we'll write it together) · architecture diagram
- Night: README (K4) with real score
### Day 4 — Sun 20 Dec
- Morning: final eval, final fixes, writeup
- Afternoon: final video edit → YouTube unlisted → test signed-out
- **Submit by 20:00 IST** (not midnight)

## AWS checklist
- One AWS account (Guru's). Create an IAM user for Kavin (console access). Do NOT join AWS Organizations (kills free credits).
- Budget alert $10 · region ap-southeast-2 · enable Bedrock models: Amazon Nova Lite, Nova Pro, Titan Text Embeddings V2
- Never create OpenSearch Serverless. Delete resources after judging.

## Risks → fixes
| Risk | Fix |
|---|---|
| Scanned orders → garbage text | Textract in preprocess_pdfs.py |
| Hindi retrieval weak | Translate query to English before retrieve |
| IAM AccessDenied | Let console create KB role; paste exact error into Claude |
| CORS | Configure on Day 1 |
| Model answers from memory | Strict prompt + DECLINE + Guardrails grounding |
| Claude limits hit | Switch that task to ChatGPT |
| Video rushed | Record Day 3, not Day 4 |

## Two-PC split (same Claude account on both → shared usage limits)
| | PC1 — Kavin | PC2 — Guru |
|---|---|---|
| Owns folders | frontend/, docs/ (sources), README.md, eval answers | backend/, scripts/, data/, eval/ code, docs/dev-notes/ENGINEERING_GUIDE.md |
| Main AI | Codex (ChatGPT Plus) — saves the shared Claude limit | Claude in VS Code (Claude Code) |
| Claude use | light: reviews, unslop polish (K5) | heavy: G0–G6 |
| planning-with-files | PLAN_ID=frontend | PLAN_ID=backend |
| AWS | IAM user kavin-dev, `aws login` | IAM user guru-admin, `aws login`, runs all `sam deploy` |
Git: everyone on main, `git pull --rebase` before every push, commit small, never edit the other person's folders.
Handoffs: Guru → Kavin: API URL after each deploy (put in frontend/.env.local, never commit). Kavin → Guru: new order PDFs in docs/ + sources.csv rows.
