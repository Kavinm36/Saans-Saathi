# Kavin — things only a human can do

These are the steps an AI must not do for you. Do them in order.

## A. Verify the 40 test answers (now, about 75 min). MOST IMPORTANT
Why: the "x/40 correct" score in the README, video and resume is only honest if a person checked the answers.

How:
1. Open `docs/EVAL_QUESTIONS.md` in VS Code (Ctrl+Shift+V for preview).
2. Open the cited PDF from `data/raw/` in your browser and jump to the `page` in that row.
3. For EACH row, check these 5 things:
   - [ ] Is `expected_mode` right?
     - `rules` = any "is my vehicle allowed?" question, INCLUDING when the answer is "yes, no restriction".
     - `rag` = schools, construction, industry, stages, citizen charter, general GRAP questions.
     - `declined` = ONLY when no document answers it (future AQI, fines, Bengaluru, mask brands, essays).
   - [ ] Does the page really say this? Read the clause yourself.
   - [ ] Are the `must_include` words actually on that page (2–3 short key terms)?
   - [ ] Is `expected_order_no` the document that says it? (The schedule = Direction No. 104. "Today's stage" questions = the 17.11.2026 order No.120017/27/GRAP/2021/CAQM-1690 DT.)
   - [ ] For Hindi questions: is the expected answer the same as the English version?
4. If a row is right, change `verified_by_human` to `yes`. If it's wrong, fix it first, then set `yes`.

Rows I already know are WRONG (Codex marked them "declined", but the documents DO answer them):
| Q | Correct answer | Mode | Source |
|---|---|---|---|
| 1 | BS-IV diesel car in Delhi TODAY: **allowed**. Stage II is in force (17.11 order); the car ban starts at Stage III | rules | p24 item 4 + order 1690 DT |
| 3 | BS-VI diesel car in Noida: **no GRAP restriction** at any stage | rules | p24 item 4 (only BS-III petrol / BS-IV diesel are restricted) |
| 5 | Electric car: **no restriction** | rules | p24 item 4 |
| 6 | Essential goods, Stage III: **no essential-goods exemption** in the revised schedule; Delhi-registered BS-IV diesel MGVs restricted, outside-registered ones not allowed to enter Delhi | rules | p24 items 5–6 |
Also re-check every other "declined" row the same way. "No restriction" is still an answer.

Questions about "today" (1, 11, 25): the answer is Stage II as of 17.12.2026. Re-check on 20 Dec in case CAQM issues a new order.

5. When all 40 are done, tell Claude in VS Code:
   "Sync eval/questions.jsonl from docs/EVAL_QUESTIONS.md exactly (don't change any content), then run scripts/validate_eval.py and paste the output. Commit 'K7: human-verified eval set' and push."
   It should report 40/40 verified.

## B. data.gov.in API key (10 min)
1. Go to https://data.gov.in → Sign up or Login (Google login works).
2. Open My Account / Dashboard and copy your API key.
3. Keep it secret: don't paste it into any file, any AI chat or GitHub.
4. At 10 PM, send it to Guru by private WhatsApp DM. Guru stores it in AWS (SSM).

## C. At 10 PM: AWS login (after Guru creates your IAM user `kavin-dev`)
1. Open the sign-in link Guru sends → user `kavin-dev` → temporary password → set a new password.
2. In PowerShell: `aws login` → region `ap-southeast-2` → sign in as kavin-dev in the browser.
3. Check: `aws sts get-caller-identity` must end with `user/kavin-dev`.
4. Tell Codex: "AWS login is done. Do K3: deploy the frontend to Amplify in mock mode, test the live URL at 390px and share the link."

## D. After the backend is live: test the vehicle check yourself (15 min)
Use the real app (not mock). Today is Stage II.
| Vehicle | Expected today (Stage II) | Expected at Stage III/IV |
|---|---|---|
| Car · diesel · BS-IV · Delhi | ✅ Allowed | ⛔ Not allowed at Stage III (p24) |
| Car · petrol · BS-III · Gurugram | ✅ Allowed | ⛔ Not allowed at Stage III (p24) |
| Car · diesel · BS-VI · Noida | ✅ Allowed | ✅ Allowed |
| Car · electric · Delhi | ✅ Allowed | ✅ Allowed |
| Bus · inter-state · diesel · BS-IV | ⛔ Not allowed (Stage I item 19, p17) | ⛔ |
| Bus · inter-state · CNG | ✅ Allowed | ✅ |
| Truck HGV · diesel · BS-IV · outside-registered · Delhi | ✅ Allowed today | ⛔ Not allowed at Stage IV (p27) |
| Truck HGV · CNG · Delhi | ✅ | ✅ Allowed even at Stage IV (p27 exemption) |
If any result differs, screenshot it and send it to Guru. Don't "fix" it with AI yourself.

## E. Video prep (tonight, 10 min — we'll write the script together later)
- Test Windows screen recording: Snipping Tool → Record (or Win+Shift+R), or install OBS Studio.
- Test your mic in a quiet room.
- Set up a clean Chrome profile (no bookmarks or extensions showing), with the phone-size view (F12 → device toolbar → 390 × 844).

## Housekeeping
- Delete the folder `.tmp_review/` (images I used to read the scanned orders).
- Always run `git pull --rebase` before you start, and push when you finish.
- Never commit keys or passwords.
