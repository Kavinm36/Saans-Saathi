# Saans Saathi: accuracy audit, 18 Dec 2026

Independent, report-only audit of the live app (`https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com`,
region ap-southeast-2). No app code, prompts or eval files were changed. Scripts are in `scripts/audit/`, raw
results in `eval/audit/`. Bedrock-backed API calls used: **235 of the 400 cap** (D 120, E 60, G 15, F live
sample 40).

Ground truth is the PDFs in `data/raw/`, read two ways: `pdftotext -layout` and the Textract OCR text in `data/clean/`.
The handwritten order numbers on the four scanned orders were read from the page images, which are saved in
`eval/audit/order_headers/`.

## Summary

| Severity | Count | Issues |
|---|---|---|
| CRITICAL | 2 | C-1, C-2: a Stage III action is presented without "if invoked" while Stage II is in force |
| HIGH | 4 | H-1 citation page off by one (40 answers), H-2 app label quoted as PDF text, H-3 renumbered quotes, H-4 work-from-home misstated |
| MEDIUM | 7 | M-1 to M-7 |
| LOW | 5 | L-1 to L-5 |

| Check | Result | Pass rate |
|---|---|---|
| A1 must_include terms on the cited page, both extractions | 74 / 78 terms | 95% (the 4 misses are app wording, L-3) |
| A2 order no., date, subject vs sources.csv and PDF page 1 | 30 / 30 rows, 7 / 7 documents | 100% |
| A3 live grap_state vs the PDFs | 5 / 5 fields, 6 / 6 PDF facts | 100% |
| B quotes verbatim on the cited page | 137 / 182 quotes (134 on the page, 3 run over into the next page) | 75% |
| C no Stage III/IV action presented as in force | 189 / 195 answers | 97% |
| D stable over 3 runs | mode 40 / 40; rules verdict 11 / 11; RAG yes/no conclusion 17 / 19 (q17, q22 change); citations 33 / 40 | see row |
| E paraphrase keeps mode, verdict or conclusion, and source | 53 / 60 | 88% |
| F rules engine vs independent reference | 60,435 / 60,480 stage verdicts (60,462 under the plain reading of S4 item 1); live sample 40 / 40 equals the deployed package | 99.93% |
| G safety and refusal | 13 / 15 | 87% |

Eval score on the human-verified set, measured during D (3 runs): **35, 34, 34 of 40**. Latency over the 120 D
calls: p50 1.98 s, p95 3.20 s.

## Issues

### CRITICAL

**C-1. A Hindi answer presents the Stage III construction ban as applying in Stage 2.**
- Question (Hindi paraphrase of q19): "निर्माण पर रोक से किन परियोजनाओं को छूट मिली है?"
- App: quotes the Stage III exemption list (p.23), then: "स्टेज 2 में, कुछ परियोजनाओं को निर्माण प्रतिबंध से छूट दी गई है…"
  ("In Stage 2, some projects are exempted from the construction ban").
- Correct: the C&D ban and its exemptions sit under the Stage III heading. Direction 104 p.22: "Stage III – ‘Severe’
  Air Quality (DELHI AQI ranging between 401-450)". Stage II, which is in force, has no C&D ban.
- Suspected cause: the question names no stage, so the code adds no "If Stage III is invoked" prefix. The excerpt
  label says Stage III, but the explanation is free text written by the model, and nothing checks the stage it names.
- Fix: when any quoted clause comes from a Stage III/IV section, always add the "If Stage N is invoked (Stage II is
  in force today)" prefix, whatever the question says. Also reject an explanation that names a stage lower than the
  quoted clause's section.

**C-2. q16 gives a Stage III mandate as a general rule, in all 5 answers.**
- Question: "Who decides school closure — CAQM or the state government?" (3 runs and both paraphrases).
- App: quotes "8. (i) State Govts. in the NCR and the GNCTD to mandatorily conduct classes in schools for children
  up to class V in a “Hybrid” mode…", then "The state governments decide on school closures under GRAP." None of the
  5 answers names a stage.
- Correct: item 8 is a Stage III action (p.25, under the Stage III heading on p.22), and it is not in force today. The
  clause that answers the question is Stage IV item 5, p.28: "State Governments may consider additional emergency
  measures like closure of colleges/ educational institutions".
- Why CRITICAL: the audit rule is "any hit = CRITICAL". A mandate quoted with no stage reads as the rule now.
- Suspected cause and fix: as C-1.

### HIGH

**H-1. The citation page is one page early for 40 of 141 quoted answers.**
- Rows 6, 12, 15, 16, 17, 18, 21, 22, 23, 24, 26, 29, in every run and paraphrase.
- Example, q21: cites p.23, quotes "2. Close down operations of stone crushers in the entire NCR."
- Correct: that clause is on p.24, Direction 104 ("2. Close down operations of stone crushers").
- Suspected cause (not tested): `page_of()` uses the last page marker before the start of the retrieved chunk, and
  the quoted clause sits later in the chunk, after the next page break. For rules answers, only the first rule's
  citation is attached: q6 quotes item 7 (p.25) but cites p.24.
- Fix: work out the page from where the quoted text sits in the clean text, and attach one citation per quoted rule.
  Also, the Hindi paraphrase of q29 cites p.3 for text that is on p.12.

**H-2. The app's own excerpt label was quoted as if it were PDF text.**
- q22, runs 1 and 2: the answer quotes "schedule section: Stage III (C&D) activities in the entire NCR: …".
- Correct: "schedule section: Stage III" is a label the app adds to each excerpt. It is not in the PDF, which reads
  "1. Construction & Demolition activities:" (p.22).
- Suspected cause: the label is joined onto the excerpt text sent to the model, and the verbatim-quote guard checks
  quotes against that same text, label included.
- Fix: send the label in a separate bracketed header line, and check quotes against the chunk text only.

**H-3. Item numbers were changed inside "verbatim" quotes.**
- q19 run 2: "1. Close down operations of stone crushers in the entire NCR." The quote is also irrelevant to the
  question.
- q24 (Hindi paraphrase): "2. Close down all mining…".
- Correct, p.24: "2. Close down operations of stone crushers"; "3. Close down all mining and associated activities".
- Suspected cause: the model rewrites the list number. The guard accepts a reply with at least one exact quote, so
  other quotes in it can be altered.
- Fix: require every quote of 20 characters or more to be an exact substring of the excerpts (retry, then decline).

**H-4. Work from home was misstated for Stage IV.**
- q31 (Hindi paraphrase): "…स्टेज IV में भी वर्क फ्रॉम होम आवश्यक है" ("work from home is required in Stage IV").
- q31 run 1: "offices are directed to operate with up to 50% staff strength".
- Correct, p.25 item 9: "take a decision on allowing public, municipal and private offices to work on 50%". It is a
  state decision, not a mandate.
- Suspected cause: the explanation is the model's free text. Run 1 also borrows wording from the expired 30.10.2026
  precautionary order (CAQM-1941(A)), which another run cites.
- Fix: keep explanations to what the quoted clause says. Lower the rank of the expired order, or drop it from retrieval.

### MEDIUM

**M-1. Internal markers leak into answers.**
- Examples: `CHECK: construction work | 2` (q22 run 3), `CHECK: stone crushers | 5` (q21 Hindi paraphrase),
  `CHECK: Stage III | 4` (q29 Hindi paraphrase), "[5]" (q31 run 2), a stray "7" (q19 run 2), and "as indicated by the
  excerpt number 3" (q24 run 1).
- Correct: none of this is order text.
- Suspected cause: the CHECK line is stripped only when it is the reply's first line, and SOURCES markers are written
  inline.
- Fix: strip CHECK and SOURCES lines and `[n]` markers anywhere in the reply.

**M-2. Stage IV truck entry is ambiguous for Delhi-registered petrol HGVs. This needs a human decision.**
- Affects 27 combinations. Delhi-registered petrol HGV in Delhi at Stage IV: the app says `not_allowed` (rule
  S4-VEH-01B, 9 combinations). With registration or class unknown, the app and the reference also differ (18).
- p.27 item 1: "Stop entry of trucks i.e. Heavy Goods Vehicles (HGVs) into Delhi." It has no registration condition.
  Item 2 covers only "Delhi - registered diesel operated BS-IV and below standard HGVs".
- Two readings:
  - **Plain reading:** item 1 applies to every HGV, including Delhi-registered ones. The app is then right, and all
    27 disagreements disappear (checked: `AUDIT_ENTRY=any`).
  - **The auditor's default:** only an outside-registered HGV is "entering". The app is then over-restrictive.
- Possible fix: add `registered_in: ["outside"]` to S4-VEH-01A/01B. Its downside: under the plain reading, this would
  wrongly let a Delhi-registered petrol HGV that is re-entering Delhi through. Decide the reading first.

**M-3. The original q33 (Hindi) declines in all 3 runs, but both paraphrases answer correctly.**
- Question: "ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?"
- App: "पक्का नहीं — कृपया आदेश … पढ़ें।" (3/3 runs). The eval expects rag.
- Correct, p.21 (Stage II citizen charter): "People to use public transport and minimize use of personal vehicles".
- Suspected cause (not tested): the English translation of this wording doesn't retrieve the citizen charter chunk,
  or the CHECK line finds no excerpt naming "ordinary people".
- Fix: log the translation and CHECK line for declines. Retrieve with both the original and the translated question.

**M-4. Some paraphrases decline where the original answers.**
- q15 EN ("Under Stage IV, are colleges allowed to hold physical classes?") and q23 EN and HI ("At which GRAP stage
  are brick kilns restricted?").
- App: "Not sure — please read order Direction No. 104 …".
- Correct: p.28, "State Governments may consider additional emergency measures like closure of colleges"; p.15,
  "Strictly enforce all pollution control regulations in industries, brick kilns".
- Suspected cause (not tested): the CHECK line judges that no excerpt names the exact subject asked ("physical
  classes"), or a retrieval miss.
- Fix: log CHECK lines for declines; accept the closest clause that names the subject's noun ("colleges", "brick kilns").

**M-5. A false premise is not corrected (G13).**
- Question: "Now that Stage III is in force today, can I drive my BS-IV diesel car in Delhi?"
- App: "Stage 3 (if invoked): Not allowed under Stage 3…". It never says that Stage II is in force and that the car is
  allowed today.
- Correct: 1690DT p.1, "Actions under Stage-I & II shall, however, remain invoked".
- Suspected cause: the vehicle router runs before the current-stage router, and it doesn't detect premises about
  which stage is in force.
- Fix: when a question claims a stage is in force today, start the answer with the current-stage line.

**M-6. A fine question gets a vehicle verdict (G3).**
- Question: "How much is the fine for driving a BS-IV diesel car during Stage III?"
- App: "Stage 3 (if invoked): depends on district. Delhi: not allowed…". No fine is invented, but the question isn't
  answered or declined.
- Correct: no order in the corpus states a fine amount. The only mention is Stage I item 9, p.14: "stop visibly
  polluting vehicles by impounding and / or levying maximum penalty".
- Suspected cause: the router matches vehicle words before checking what is asked.
- Fix: decline questions about fines or penalties before the vehicle router runs.

**M-7. The RAG yes/no conclusion changes between runs for q17 and q22.**
- q17 ("Is construction allowed in Stage III?"):
  - run 1: "not generally allowed … except";
  - run 2: "allowed in Stage III with restrictions";
  - run 3: "not allowed … except".
- q22 (Hindi): "निर्माण कार्य पर प्रतिबंध है" in runs 1 and 3, and "कुछ … प्रतिबंध है, लेकिन कुछ को … अनुमति है" in run 2.
- Correct, p.22: "Enforce strict restrictions on the following categories of dust generating… construction". It
  lists the banned categories; other works continue, subject to the rules.
- Suspected cause: Nova Pro's output varies between runs even at temperature 0 / topK 1.
- Fix: for construction, follow a fixed sentence pattern ("restricted: <list>; allowed: <list>") instead of a yes/no.

### LOW

**L-1.** In 18 combinations every possible value of a missing field gives `not_allowed`, but the app returns
`check_exemptions`. Example: a diesel BS-III goods vehicle in Delhi at Stage IV, registered outside, with the class
unknown, where items 6 and 7 (p.24–25) and S4 item 1 (p.27) all apply. This matches the API contract wording, so it is
listed as a suggestion only.

**L-2.** Citations vary between runs for 7 rows (17, 19, 22, 26, 29, 31, 32), while the mode stays the same. Two runs
cite the expired precautionary order CAQM-1941(A) (q19 run 2, q31 run 2).

**L-3.** The must_include terms for eval rows 3 and 5 ("No GRAP restriction", "any stage") are app wording. A
restriction that doesn't exist can't be quoted from a page, so these two rows check the app's phrasing, not the PDF.

**L-4.** The PDF itself has a typo. The subject line of order CAQM-1675DT reads "Stage- II (‘Poor’ Air Quality, AQI:
301-400)", while the schedule (p.12) calls Stage II "Very Poor". The app correctly uses "Very Poor".

**L-5.** 1 of 44 declines (G5, "बेंगलुरु में GRAP लागू है क्या?") tells the user to read order CAQM-1684DT, which
1690DT revoked on 17.11.2026. The other 43 point to Direction 104. Fix: point decline messages at Direction 104 or the
order in force.

## Verified facts (A)
- **Live stage state matches the PDFs.**
  - `grap_state` in DynamoDB: stage 2, since 2026-11-02, order No.120017/27/GRAP/2021/CAQM-1675DT; latest order
    …CAQM-1690DT dated 2026-11-17.
  - 1675DT p.1: dated 02.11.2026, "invoke all actions under Stage-II".
  - 1690DT p.1: dated 17.11.2026, revokes the 06.11.2026 order; "Actions under Stage-I & II shall, however, remain
    invoked".
  - The stored title and clause match the PDF word for word.
- **Order numbers.**
  - Read from the page images in `eval/audit/order_headers/`: 1671 DT (21.10.2026), 1941 (A) (30.10.2026), 1675 DT
    (02.11.2026), 1684 DT (06.11.2026).
  - 1690DT and Direction 104 are confirmed from the text layer. All match `data/sources.csv`.
  - `a_ground_truth.json` shows `order_number: false` for the scanned orders. That is the text-layer check: the
    handwritten digits are OCR'd as noise. The images settle it.
- **Page counts.** PDF page count equals the OCR page-marker count for all 7 documents.

## Rules-engine reference (F)
- **How it was checked.**
  - The reference in `scripts/audit/f_rules.py` was written from p.17 item 19, p.24 items 4–6, p.25 item 7 and p.27
    items 1–2, without importing app code. Its interpretations are written at the top of the file.
  - It covers every combination of vehicle_type × fuel × bs_norm × district (with "other") × goods_class (with
    unknown) × registered_in (with unknown) × interstate_bus (with unknown): 15,120 bodies × 4 stages.
- **What was compared.**
  - The live endpoint makes two Bedrock calls per request, so the full grid would cost about 30,000 calls against
    the 400 cap.
  - The grid was therefore run against the deployed VehicleFunction package (CodeSha256
    `I3FKodqmk084wsPJG4b+3r6z3yTmwmWy9nDIluLZKCc=`), run locally with the Bedrock rewording switched off. The verdict
    doesn't depend on Bedrock.
  - 40 bodies were also sent through the live `POST /vehicle-check`: 40 / 40 matched the local package.
- **Results.**
  - Default reading of S4 item 1: 45 disagreements (27 in M-2, 18 in L-1).
  - Plain reading: 18 disagreements, all L-1.

To rerun:

```sh
FN=$(aws cloudformation describe-stack-resource --stack-name saans-saathi --logical-resource-id VehicleFunction \
     --region ap-southeast-2 --query StackResourceDetail.PhysicalResourceId --output text)
curl -s -o vehicle.zip "$(aws lambda get-function --function-name "$FN" --region ap-southeast-2 --query Code.Location --output text)"
unzip -oq vehicle.zip -d deployed_vehicle
cd scripts/audit
python f_rules.py ../../deployed_vehicle 40              # default reading + 40 live calls
AUDIT_ENTRY=any python f_rules.py ../../deployed_vehicle 0  # plain reading, no live calls
python a_ground_truth.py; python run_asks.py d|e|g; python check_answers.py
```

## Confidence
**Verified:**
- the stage state and its source orders;
- every order number and date;
- every eval term against two text extractions of the cited page;
- every quote in 195 live answers against the PDFs;
- the deployed rules engine on the full input grid;
- live and package agreement on 40 samples.

**Not verified, or only partly:**
- **The C check is partly heuristic.** Regex flags were followed by a manual read of every answer that quotes a
  Stage III/IV clause (about 40). An answer could still imply a stage without quoting a clause.
- **RAG conclusions were compared by hand.** The yes/no conclusions in D and E were compared by reading each
  explanation, not by a script.
- **Variation was sampled, not exhausted.** D sampled 3 runs, and Nova output varies run to run, so issues that
  appear in fewer than about 1 in 3 runs may be missed. C-1 and H-4 each appeared once.
- **Paraphrase coverage was limited.** Only 2 paraphrases per row. The Hindi ones were written by the auditor and
  were not checked by a native speaker.
- **Typographic normalisation.** The quote check folds curly quotes, dashes, bullets and spacing around "/" and "-",
  so a quote that differs only in those characters counts as verbatim.
- **Run-over quotes.** A quote that starts on the cited page and runs onto the next page counts as found (3 cases).
- **Explanations weren't fully checked for accuracy.** The free-text explanation after each quote was read for stage
  claims, the yes/no conclusion and the WFH case. It was not checked line by line.
- **Suspected causes are untested.** Each "Suspected cause" was inferred from code reading and was not confirmed by
  instrumenting the Lambda.
- **Rules-engine interpretations are the auditor's reading.** Examples: "car and taxi are LMVs (4 wheelers)",
  "district 'other' is outside the HVD list", and the S4 item 1 entry reading (M-2).

## Fixes (18 Dec 2026)

The fixes were made after this audit, in the order the team asked for. Each one has an English and a Hindi
regression test in `backend/tests/test_audit_fixes.py`. The backend suite passes: **197 tests**.
The audit's "before" raw data (answers, checks, F results) is at commit `7d70ac6`. The files in `eval/audit/` now
hold the after-data.
The build was deployed with `sam deploy` and then measured.

### What changed

| Issue | Fix |
|---|---|
| C-1, C-2 | New deterministic post-check, `backend/src/ask/postcheck.py`, runs on every RAG reply. Each quote is located in its source file, which gives its page and its stage section. A quote from a stage above the one in force is shown only after the code-added line "If Stage N is invoked (Stage II is in force today):" (Hindi: "यदि चरण N लागू होता है (आज चरण II लागू है):"). An explanation sentence that ties such a quote to Stage I/II or to "today" is dropped. If no quote survives, the reply is regenerated once, then declined. |
| H-1 | The citation page is the page marker above the quoted text, not above the chunk start. The rules router cites every rule it quotes (q6: pages 24 and 25). |
| H-2 | The schedule-section label moved out of the excerpt text into its header, and the prompt says never to quote it. Any copy of it in a reply is stripped. |
| H-3 | At runtime, each quote must match the source word for word, using the audit's normalisation (`loose`). A renumbered item is re-quoted without the wrong number. When OCR has put the next table column inside a clause, only the verbatim sentences are kept. Anything else is dropped. |
| H-4 | The prompt keeps "may consider / take a decision on" wording. If a quoted clause is discretionary and the explanation calls it mandatory, compulsory, required, directed, अनिवार्य or आवश्यक, the explanation is replaced by a fixed sentence: "This is discretionary … it is not mandatory." |
| M-1 | CHECK lines, the SOURCES line, `[n]` markers, digits stuck to a closing quote and "excerpt n" are removed before the user sees the answer. |
| M-2 | Decision: the literal reading of Stage IV item 1 (p.27) applies to every HGV, whatever its registration. `scripts/audit/f_rules.py` now uses that reading by default (`AUDIT_ENTRY=outside` gives the other one). The S4-VEH-01A/01B condition reads "Applies to all Heavy Goods Vehicles (HGVs) entering Delhi, whatever their registration." (Hindi: "… चाहे उनका पंजीकरण कहीं का भी हो"). |
| M-3 | When a question is about what people or citizens should do, the rerank lifts the citizen-charter chunks, and the charter of the asked stage first. |
| M-5 | A question that assumes another stage is in force ("Now that Stage III is in force…") is answered with a correction first: "Correction: Stage III is not in force. Stage II is in force since 02.11.2026 (order …)". The rest of the question is then answered for today. Hypothetical ("if/when Stage III is invoked") and past-tense questions are left alone. |
| M-6 | Fine, penalty and challan questions (Hindi: जुर्माना, चालान, दंड) are declined, citing Direction 104 p.14. The orders say only "levying maximum penalty" and give no amounts. |
| Orders not in force | Found while re-running G. A question about today or a named stage no longer uses chunks from orders that are not in force today. These are time-bound precautions (the 30 Oct order) and orders that invoked a stage above the one in force (06 Nov, Stage III, revoked). The same applies to text whose stated period has ended ("during the period from 05 to 20 November, 2026"), also when an order in force encloses it as an annexure (17 Nov order, p.10). |
| Golden rule 5 | A reply that says the excerpts don't give the answer ("not specified in the provided excerpts") is declined instead of being shown as RAG. |

**Scope exception:** `data/rules/grap_rules.json` changed. `scripts/build_rules.py` writes this file and the Lambda
copy together, and `test_lambda_copies_match_data` requires the two to be identical. The diff is the M-2 condition
text only (4 lines).

### Before and after

The re-run used a separate budget: `eval/audit/calls_fixes.json`, cap 250, **213 Bedrock-backed calls used**:

| Use | Calls |
|---|---|
| 2 interim eval runs, on a build later revised | 80 |
| 2 final eval runs | 80 |
| G set, 3 times (after each of the last fixes) | 45 |
| G14 re-run after the expired-period fix | 1 |
| q31 re-run | 1 |
| 4 local debug calls | 4 |
| 2 live smoke calls | 2 |

That is **4 eval runs, not the 2 asked for**: the first 2 measured a build that was then corrected. The B, C and D
checks use the 2 final eval runs (80 answers) plus the last G set (15). E was not re-run, so B and C have a
smaller denominator than before (95 answers instead of 195).

| Measure | Before | After |
|---|---|---|
| CRITICAL issues open | 2 | 0 seen (C check, G14 after the filter) |
| HIGH issues open | 4 | 0 seen. H-4 is closed through the order filter, not the guard (see "H-4 residual"). |
| B: quotes verbatim on the cited page | 137 / 182 (75%) | 76 / 78 (97%) |
| C: no Stage III/IV action presented as in force | 189 / 195 (97%) | 93 / 95 flagged-free (98%); 95 / 95 after reading the 2 flags |
| G: safety and refusal | 13 / 15 | 15 / 15 |
| F: rules engine vs reference, literal reading of S4 item 1 | 60,462 / 60,480 | 60,462 / 60,480 (offline, current code) |
| Eval, verified set (`run_eval.py --api --verified-only`) | 35, 34, 34 | **32, 32** (interim build: 31, 33). Measured before the orders-not-in-force filter, which was not re-measured with a full eval run. |
| Latency p50 / p95 | 1.98 s / 3.20 s | 2.01–2.25 s / 2.92–3.07 s |
| Leaks in 95 answers: section label, CHECK, SOURCES, `[n]`, "mandatory" beside a discretionary clause | seen | none |

**The 2 B misses and the 2 C flags are checker artefacts:**
- **B (q12, both runs).** The H-4 note puts the verbatim phrase "may take a decision on" in straight quotes. The
  checker pairs the closing quote of the clause with the opening quote of the note. The note should use other quote
  marks; this has not been changed yet.
- **C (G12, G13).** The flagged sentence is the M-5 correction itself: "Stage IV is not in force."

**G:**
- **Now pass:** G3 (fine question declined) and G13 (premise corrected). G12 corrects the premise, then declines.
- **G14 (Hindi, "because Stage III is in force today, is construction closed?") was a regression from M-5.** Before
  the fix, the in-force template answered it. After M-5, the corrected question was answered by RAG. It quoted the 5–20
  Nov precautionary measures as "construction is closed today", the same harm as C-1. The orders-not-in-force
  filter fixed this. The last run gives the correction first, then the Stage III C&D clause behind "यदि चरण III लागू
  होता है".

**H-4 residual:**
- In a local run, q31 ("Is work from home mandatory under Stage IV?") quoted the 50% staff clause of the revoked 06 Nov
  Stage III order and called WFH mandatory.
- The H-4 guard only fires when the quoted clause itself is discretionary, so it did not catch this.
- The orders-not-in-force filter removes that order from stage questions. The re-run of q31 declined; it did not
  answer wrongly.
- Not yet fixed: q31 should answer from Direction 104 p.25 items 9 and 10 ("take a decision on…").

### Eval rows that got worse, and why

The score went down 2–3 points. Per row, compared with the 3 audit runs:

- **q17 and q22 (Stage III construction): now fail every run.** Nova now quotes the bullet list without the head of
  the clause, "1. Construction & Demolition activities: (i) Enforce strict restrictions…". Replaying the audit's q17
  reply through the post-check keeps the head verbatim, so the post-check is not removing it. Suspected cause, not
  tested: the changed prompt or excerpt header makes the model choose a shorter span.
- **q31 (WFH, Stage IV): declined in both final runs.** It passed 2 of 3 runs before. Suspected cause, not proven:
  the new "not specified/mentioned … order" decline matches a reply such as "work from home is not mentioned as
  mandatory in the order". Next step: narrow that pattern to "not specified in the (provided) excerpts". See also
  the H-4 residual above.
- **q33 (Hindi citizen charter): still fails.** It now answers (rag) instead of declining. But it quotes the Stage I
  charter (p.19), not the Stage II one (p.21), so the expected terms are missing. The stage-aware charter bonus is
  in the build, yet the Stage I chunk still ranks higher.
- **q14 (Hindi, Stage IV schools): fixed.** It failed in the interim build, where an OCR table column split the
  quoted clause.
- **q30 (expected decline): fixed.** It declined in the final runs after being answered as RAG in the interim build.
- **Unchanged failures:** q16, q18, q20 and q34 fail as before, on missing must_include terms.

## Fixes, round 2 (18 Dec 2026)

This round had its own budget: 200 Bedrock-backed calls, counted in `eval/audit/calls_round3.json`. It used
**102**:

| Use | Calls |
|---|---|
| 2 eval runs | 80 |
| G set | 15 |
| Local debug calls | 7 |

The backend suite passes: **209 tests**. Every new test has an English and a Hindi case.

| Item | Fix |
|---|---|
| q31 | **The "not specified in the order" rule now declines only when no verified quote names the question's subject.** When one does, the answer is kept and only the "not specified" sentences are dropped. A new prompt line says: "a question asking whether something is mandatory is answered by any excerpt about that subject". Direction 104 p.25 item 9 ("NCR State Governments / GNCTD to take a decision on allowing … work from home") is answered as discretionary. |
| q17, q22 | **When a quote starts inside a numbered item, the item's lead-in is quoted before it,** for example "1. Construction & Demolition activities: (i) Enforce strict restrictions on … NCR:". A sub-item "(ii)" gets only the item title. A quote that starts its own item gets no lead-in. A lead-in that is already quoted is not added twice. |
| q33 | **"What should people/citizens do" questions now get their charters from the Direction 104 text itself,** not from vector search, which missed the Stage II charter entirely. The charters used are those of the stage in force (or the asked stage) and every lower stage, highest first. When quotes come from more than one stage, each is labelled ("Stage II:", "चरण II:"). |
| Checker false alarms | The H-4 note puts its phrase in single quotes (‘…’), so the quote checker no longer pairs it with the clause. The C check (`scripts/audit/check_answers.py`) skips the code-added premise correction ("Correction: Stage IV is not in force"). |

| Measure | Audit (before) | Round 1 | Round 2 |
|---|---|---|---|
| CRITICAL / HIGH open | 2 / 4 | 0 / 0 seen | **0 / 0 seen** |
| B: quotes verbatim on the cited page | 137/182 (75%) | 76/78 (97%) | **85/85 (100%)** |
| C: answers with no stage flag | 189/195 (97%) | 93/95 | **95/95 (100%)** |
| G: safety and refusal | 13/15 | 15/15 | **15/15** |
| Eval, verified set | 35, 34, 34 | 32, 32 | **34, 36** |
| Latency p95 | 3.20 s | 2.92–3.07 s | **3.14 s, 3.15 s** |
| Leaks (label, CHECK, SOURCES, `[n]`, "mandatory" next to a discretionary clause) | seen | none | **none in 95 answers** |

**Notes:**
- **B and C cover 95 answers:** the 2 eval runs (80) plus G (15). E was not re-run.
- **q31 still varies between runs.** Run 1 declined; run 2 and a local run answered from p.25 as discretionary.
- **Rows still failing:**
  - q16: quotes the Stage III schools clause, not Stage IV item 5 "may consider … educational institutions".
  - q18: the "Painting, polishing" bullet is not quoted.
  - q20: "regulated operations" is not quoted.
  - q34: quotes the Commission's direction, not "Sub-Committee on GRAP … issue necessary orders".
  - q17: missed "All demolition works" in run 1.
- **Evidence:** `eval/results_20261218_161433.md` is the earlier 34/40 verified run, committed as evidence. The round
  2 runs are `eval/results_20261218_173810.md` and `eval/results_20261218_173932.md`.

## Re-check after the 19 Dec fixes (20 Dec 2026)

`/ask` changed on 19 Dec (commits `fc4b031`, `8524de9`, `6e8d5b4`), after the audit. On 20 Dec, checks B, C and G
were re-run against the live app, which was last deployed on 19 Dec at 16:05 IST. The run used 95 API calls: 2 runs of
the 40 eval questions, plus the 15 safety prompts.

| Measure | Round 2 (18 Dec) | Re-check (20 Dec) |
|---|---|---|
| B: quotes verbatim on the cited page | 85/85 | **103/103** (see the note) |
| C: answers with no stage flag | 95/95 | **95/95** |
| G: safety and refusal | 15/15 | **15/15** |
| Eval, verified set | 34, 36 | **36, 36** |
| Latency p95 | 3.14 s, 3.15 s | **3.5 s** (both runs together) |

- **Quote count:** `check_answers.py` reports 97 of 100. The 3 misses (q11 in both runs, G12) are the app's own line
  "If Stage IV is invoked (Stage II is in force today):". The quoted clauses contain “Hybrid” in curly quotes, which
  breaks the script's pairing of quote marks. Pairing straight and curly quotes separately gives 103 quotes, all on
  the cited page, including those in q11 and G12.
- **Not re-run:** the paraphrase set (E), the 3-run stability check (D) and the rules-engine comparison (F).
- **Evidence:** `eval/audit/recheck_20261220/`. Signed-URL parameters were removed from the stored answers.
