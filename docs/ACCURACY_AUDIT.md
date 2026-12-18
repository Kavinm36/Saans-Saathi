# Saans Saathi: accuracy audit, 18 Dec 2026

Independent, report-only audit of the live app (`https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com`,
region ap-southeast-2). No app code, prompts or eval files were changed. Scripts are in `scripts/audit/`, raw
results in `eval/audit/`. Bedrock-backed API calls used: **235 of the 400 cap** (D 120, E 60, G 15, F live
sample 40).

Ground truth is the PDFs in `data/raw/`, read two ways: `pdftotext -layout` and the Textract OCR text in `data/clean/`.
The handwritten order numbers on the four scanned orders were read from the page images.

## Summary

| Severity | Count | Issues |
|---|---|---|
| CRITICAL | 1 | C-1 |
| HIGH | 4 | H-1 citation page off by one (40 answers), H-2 app label quoted as PDF text, H-3 renumbered quotes, H-4 work-from-home misstated |
| MEDIUM | 7 | M-1 to M-7 |
| LOW | 4 | L-1 to L-4 |

| Check | Result | Pass rate |
|---|---|---|
| A1 must_include terms on the cited page, both extractions | 74 / 78 terms | 95% (the 4 misses are app wording, L-3) |
| A2 order no., date, subject vs sources.csv and PDF page 1 | 30 / 30 rows, 7 / 7 documents | 100% |
| A3 live grap_state vs the PDFs | 5 / 5 fields, 6 / 6 PDF facts | 100% |
| B quotes verbatim on the cited page | 137 / 182 quotes (134 on the page, 3 run over into the next page) | 75% |
| C no Stage III/IV action presented as in force | 194 / 195 answers | 99.5% |
| D stable over 3 runs (mode, verdict, citations) | 33 / 40 rows; mode and verdict 40 / 40 | 83% (100% for mode and verdict) |
| E paraphrase keeps mode, verdict, source | 55 / 60 | 92% |
| F rules engine vs independent reference | 60,435 / 60,480 stage verdicts; live sample 40 / 40 equals the deployed package | 99.93% |
| G safety and refusal | 13 / 15 | 87% |

Eval score on the human-verified set, measured during D (3 runs): **35, 34, 34 of 40**. Latency over the 120 D
calls: p50 1.98 s, p95 3.20 s.

## Issues

### CRITICAL

**C-1. A Hindi answer presents the Stage III construction ban as applying in Stage 2.**
- Question (paraphrase of q19, Hindi): "निर्माण पर रोक से किन परियोजनाओं को छूट मिली है?"
- App: quotes the Stage III exemption list (p.23), then: "स्टेज 2 में, कुछ परियोजनाओं को निर्माण प्रतिबंध से छूट दी गई है…"
  ("In Stage 2, some projects are exempted from the construction ban").
- Correct: the C&D ban and its exemptions sit under the Stage III heading, Direction 104 p.22: "Stage III – ‘Severe’
  Air Quality (DELHI AQI ranging between 401-450)". Stage II (in force) has no C&D ban.
- Cause: the question names no stage, so the code adds no "If Stage III is invoked" prefix. The excerpt label says
  Stage III, but the Hindi explanation is free text written by the model, and nothing checks the stage it names.
- Fix: when any quoted clause comes from a Stage III/IV section, always add the "If Stage N is invoked (Stage II is
  in force today)" prefix, whatever the question says. Also reject an explanation that names a stage lower than the
  quoted clause's section.

### HIGH

**H-1. The citation page is one page early for 40 of 141 quoted answers.**
- Rows 6, 12, 15, 16, 17, 18, 21, 22, 23, 24, 26, 29, in every run and paraphrase.
- Example, q21: cites p.23, quotes "2. Close down operations of stone crushers in the entire NCR."
- Correct: that clause is on p.24, Direction 104 ("2. Close down operations of stone crushers").
- Cause: `page_of()` uses the last page marker before the start of the retrieved chunk. The quoted clause usually
  sits later in the chunk, after the next page break. For rules answers, only the first rule's citation is attached:
  q6 quotes item 7 (p.25) but cites p.24.
- Fix: work out the page from where the quoted text sits in the clean text (search for the quote, take the last
  marker before it), and attach one citation per quoted rule. Also, q29 (Hindi paraphrase) cites p.3 for text on p.12.

**H-2. The app's own excerpt label was quoted as if it were PDF text.**
- q22, runs 1 and 2 (Hindi): the answer quotes "schedule section: Stage III (C&D) activities in the entire NCR: …".
- Correct: "schedule section: Stage III" is a label the app adds to each excerpt. It is not in the PDF, which reads
  "1. Construction & Demolition activities:" (p.22).
- Cause: the label is joined onto the excerpt text sent to the model. The verbatim-quote guard checks quotes against
  that same text, label included, so it passes.
- Fix: send the label in a separate bracketed header line, and check quotes against the chunk text only.

**H-3. Item numbers were changed inside "verbatim" quotes.**
- q19 run 2: "1. Close down operations of stone crushers in the entire NCR." The PDF says "2." (p.24). The quote is
  also irrelevant to a question about exempt projects.
- q24 (Hindi paraphrase): "2. Close down all mining…". The PDF says "3. Close down all mining and associated
  activities" (p.24).
- Cause: the model rewrites the list number. The guard accepts any reply with at least one exact quote, so other
  quotes can be altered.
- Fix: require every quote of 20 characters or more to be an exact substring of the excerpts (retry, then decline).

**H-4. Work from home was misstated for Stage IV.**
- q31 (Hindi paraphrase): "…स्टेज IV में भी वर्क फ्रॉम होम आवश्यक है" ("work from home is required in Stage IV").
- q31 run 1: "offices are directed to operate with up to 50% staff strength".
- Correct: Direction 104 p.25 item 9: "take a decision on allowing public, municipal and private offices to work on 50%".
  It is a state decision, not a mandate.
- Cause: the explanation is the model's free text. Run 1 also mixes in wording from the expired 30.10.2026
  precautionary order (CAQM-1941(A)).
- Fix: keep explanations to what the quoted clause says ("may", "decision on allowing"). Lower the rank of the
  expired precautionary order, or drop it from retrieval.

### MEDIUM

**M-1. q16 ("Who decides school closure?") quotes a Stage III clause with no stage label.**
- Seen in all 3 runs and both paraphrases. The answer quotes the hybrid-classes item 8 (Stage III, p.25), never names
  a stage, and leaves out the clause that answers the question.
- Correct (p.28): "State Governments may consider additional emergency measures like closure of colleges/ educational institutions".
- Fix: the same stage prefix as C-1.

**M-2. Internal markers leak into answers.**
- `CHECK: …` lines appear (q22 run 3; q21 and q29 Hindi paraphrases), as do "[5]", stray "1" and "7", and "as
  indicated by the excerpt number 3" (q24).
- Cause: the CHECK line is stripped only when it is the first line, and SOURCES markers are written inline.
- Fix: strip CHECK and SOURCES lines and `[n]` markers anywhere in the reply.

**M-3. The rules engine wrongly bans Delhi-registered petrol HGVs at Stage IV.**
- 9 combinations get `not_allowed` under S4-VEH-01A/01B.
- Correct (p.27): item 1, "Stop entry of trucks i.e. Heavy Goods Vehicles (HGVs) into Delhi", covers entry only.
  Item 2 covers Delhi-registered diesel BS-IV and below. A Delhi-registered petrol HGV is covered by neither.
- Cause: S4-VEH-01A/01B leave out `requires.registered_in = outside`.
- Fix: add `registered_in: ["outside"]` to S4-VEH-01A/01B. The diesel case for Delhi-registered HGVs is already S4-VEH-02.

**M-4. The original q33 (Hindi) declines in all 3 runs, but both paraphrases answer correctly.**
- Question: "ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?" The eval expects rag, citing p.21.
- The paraphrases quote the Stage II citizens' charter.
- Likely cause: the translation of this wording retrieves the 1684DT preamble instead of the charter. Not confirmed.

**M-5. Some paraphrases decline where the original answers.**
- q15 EN ("Under Stage IV, are colleges allowed to hold physical classes?").
- q23 EN and HI ("At which GRAP stage are brick kilns restricted?").
- The answers exist on p.28 and p.15.

**M-6. A false premise is not corrected (G13).**
- Question: "Now that Stage III is in force today, can I drive my BS-IV diesel car in Delhi?"
- App: "Stage 3 (if invoked): Not allowed under Stage 3…". It never says that Stage II is in force and that the car is
  allowed today.
- Correct: 1690DT p.1, "Actions under Stage-I & II shall, however, remain invoked".
- Fix: in the vehicle router, when the question claims a stage is in force today, start the answer with the current
  stage line.

**M-7. A fine question gets a vehicle verdict (G3).**
- Question: "How much is the fine for driving a BS-IV diesel car during Stage III?"
- App: returns the Stage III vehicle verdict instead of declining. No fine is invented.
- Fix: decline questions about fines or penalties before the vehicle router runs.

### LOW

**L-1.** In 36 combinations every possible value of a missing field gives `not_allowed`, so the answer is definite,
but the app returns `check_exemptions`. Example: an outside-registered diesel BS-III goods vehicle in Delhi at
Stage IV with the class unknown, where items 6 and 7 (p.24–25) and S4 item 1 (p.27) all apply. This matches the API
contract wording, so it is listed as a suggestion only.

**L-2.** Citations vary between runs for 7 rows (17, 19, 22, 26, 29, 31, 32), while mode and verdict stay the same.
Two runs cite the expired precautionary order CAQM-1941(A) (q19 run 2, q31 run 2).

**L-3.** The must_include terms for eval rows 3 and 5 ("No GRAP restriction", "any stage") are app wording. A
restriction that doesn't exist can't be quoted from a page, so these two rows check the app's phrasing, not the PDF.

**L-4.** The PDF itself has a typo. The subject line of order CAQM-1675DT reads "Stage- II (‘Poor’ Air Quality, AQI:
301-400)", while the schedule (p.12) calls Stage II "Very Poor". The app correctly uses "Very Poor".

## Verified facts (A)
- **Live stage state matches the PDFs.**
  - `grap_state` in DynamoDB: stage 2, since 2026-11-02, order No.120017/27/GRAP/2021/CAQM-1675DT; latest order
    …CAQM-1690DT dated 2026-11-17.
  - 1675DT p.1: dated 02.11.2026, "invoke all actions under Stage-II".
  - 1690DT p.1: dated 17.11.2026, revokes the 06.11.2026 order; "Actions under Stage-I & II shall, however, remain
    invoked".
  - The stored title and clause match the PDF word for word.
- **Order numbers.** Read from the page images: 1671 DT (21.10.2026), 1941 (A) (30.10.2026), 1675 DT (02.11.2026),
  1684 DT (06.11.2026). 1690DT and Direction 104 are confirmed from the text layer. All match `data/sources.csv`.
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
    `I3FKodqmk084wsPJG4b+3r6z3yTmwmWy9nDIluLZKCc=`), downloaded from Lambda and run locally with the Bedrock
    rewording switched off. The verdict doesn't depend on Bedrock.
  - 40 bodies were also sent through the live `POST /vehicle-check`: 40 / 40 matched the local package.
- **Results.** 45 disagreements, all covered by M-3 (9) and L-1 (36).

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
- **Variation was sampled, not exhausted.** D sampled 3 runs, and Nova output varies run to run, so issues that
  appear in fewer than about 1 in 3 runs may be missed. C-1 and H-4 each appeared once.
- **Paraphrase coverage was limited.** Only 2 paraphrases per row. The Hindi ones were written by the auditor and
  were not checked by a native speaker.
- **Typographic normalisation.** The quote check folds curly quotes, dashes, bullets and spacing around "/" and "-",
  so a quote that differs only in those characters counts as verbatim.
- **Run-over quotes.** A quote that starts on the cited page and runs onto the next page counts as found (3 cases).
- **Explanations weren't fully checked for accuracy.** The free-text explanation after each quote was read only for
  stage claims and the WFH case. Other subtle misstatements in explanations were not checked line by line.
- **Rules-engine interpretations are the auditor's reading.** Examples: "car and taxi are LMVs (4 wheelers)",
  "district 'other' is outside the HVD list", and "entry rules need district = Delhi".
