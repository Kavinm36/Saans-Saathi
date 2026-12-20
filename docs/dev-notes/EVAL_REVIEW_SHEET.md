# K10 · Evaluation review for Kavin

| id | Codex review | fixed? | needs human attention |
|---:|---|---|---|
| 1 | OK | — | Stage date and car rule |
| 2 | OK | — | Routine check |
| 3 | OK | — | Fixed sentence |
| 4 | OK | — | Auto-rickshaw scope |
| 5 | OK | — | Fixed sentence |
| 6 | OK | — | Class and registration |
| 7 | OK | — | Diesel standard |
| 8 | OK | — | Bus route |
| 9 | OK | — | Routine check |
| 10 | PROBLEM | Yes | Compare Hindi verdict with Q1 |
| 11 | OK | — | Local school notice |
| 12 | OK | — | Routine check |
| 13 | OK | — | Sports scope |
| 14 | OK | — | Hybrid vs closure |
| 15 | OK | — | State discretion |
| 16 | OK | — | Closure authority |
| 17 | OK | — | Routine check |
| 18 | OK | — | Repair exceptions |
| 19 | OK | — | Stage IV limits |
| 20 | OK | — | Generator conditions |
| 21 | OK | — | Routine check |
| 22 | OK | — | Compare Q17 |
| 23 | OK | — | Routine check |
| 24 | OK | — | Routine check |
| 25 | PROBLEM | Yes | Stage dates |
| 26 | OK | — | Routine check |
| 27 | OK | — | Routine check |
| 28 | PROBLEM | Yes | Revocation date |
| 29 | OK | — | Routine check |
| 30 | PROBLEM | Yes | No stated total |
| 31 | OK | — | Discretionary work policy |
| 32 | PROBLEM | Yes | Bonfire scope |
| 33 | OK | — | Compare Q27 |
| 34 | OK | — | Issuing body |
| 35 | OK | — | Routine check |
| 36 | OK | — | Routine check |
| 37 | OK | — | Routine check |
| 38 | OK | — | Routine check |
| 39 | OK | — | Routine check |
| 40 | OK | — | Routine check |

The table records issues in the incoming draft. All five accepted changes are applied. Every row awaits human review in [the question table](../EVAL_QUESTIONS.md).

## Evidence and scope

Checked all seven supplied PDFs with `pdftotext -layout`. Page numbers count from the first PDF page. Matching collapses whitespace. Scanned text can contain OCR errors. The order numbers follow [the source register](../../data/sources.csv).

“Today” uses the latest order in this corpus. Recheck for superseding orders before scoring. Stage II was invoked on 2 November and continued when Stage III was revoked on 17 November. For Q1, Q10, Q11 and Q25 read both orders.

[2026-11-02_stage-2-invoked.pdf p. 1](../../data/raw/2026-11-02_stage-2-invoked.pdf#page=1) · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)

For Hindi, compare meaning with the English question even when the required source terms are English. Review Q10 against Q1, Q22 against Q17 and Q33 against Q27. Q14 has related English questions only.

## Q1 (en): Can I drive my BS-IV diesel car in Delhi today?

Codex review: OK

At the supplied Stage II snapshot, the Stage III car restriction is inactive. Confirm the Delhi vehicle clause and both dated orders.

- Expected mode: **rules**
- must_include: BS IV diesel, Delhi, strict restrictions
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- Stage evidence: [2026-11-02_stage-2-invoked.pdf p. 1](../../data/raw/2026-11-02_stage-2-invoked.pdf#page=1) · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q2 (en): BS-III petrol car in Gurugram under Stage III — allowed?

Codex review: OK

Stage III item 4 covers BS-III petrol four-wheelers in Gurugram. Check the adapted-vehicle personal-use exception.

- Expected mode: **rules**
- must_include: strict restrictions, BS III petrol, Gurugram
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q3 (en): BS-VI diesel car in Noida — any restriction?

Codex review: OK

Logic check passed. Item 4 covers BS-IV diesel or lower. BS-VI diesel cars fall outside it. Stage IV truck rules on p. 27 concern HGVs.

- Expected mode: **rules**
- must_include: No GRAP restriction, any stage
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- Fixed app sentence checked by vehicle scope. Neither BS-VI diesel nor electric cars appear in item 4.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q4 (en): CNG auto in Delhi — allowed in Stage IV?

Codex review: OK

The four-wheeler clause on p. 24 and truck rules on p. 27 do not settle a CNG auto-rickshaw verdict. Keep the decline.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q5 (en): Electric car — any GRAP restriction?

Codex review: OK

Logic check passed. Item 4 names petrol and diesel four-wheelers. Electric cars fall outside it. Stage IV truck restrictions concern HGVs.

- Expected mode: **rules**
- must_include: No GRAP restriction, any stage
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- Fixed app sentence checked by vehicle scope. Neither BS-VI diesel nor electric cars appear in item 4.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q6 (en): BS-IV diesel goods vehicle carrying essential goods — allowed in Stage III?

Codex review: OK

Items 5–6 cover MGVs. Check p. 25 item 7 for outside-registered LGVs. Ask for class, registration and Delhi use before deciding. The schedule supplies no essential-goods exception.

- Expected mode: **rules**
- must_include: Medium Goods, outside Delhi, enter Delhi
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q7 (en): Diesel truck entering Delhi from outside — Stage IV?

Codex review: OK

Item 1 restricts HGV entry, with an exception for BS-VI diesel trucks. The question omits the emission standard, so the answer must be conditional.

- Expected mode: **rules**
- must_include: Stop entry of trucks, BS-VI diesel trucks, permitted to enter Delhi
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 27](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=27)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q8 (en): BS-IV bus in Delhi-NCR — which stage restricts it?

Codex review: OK

Stage I item 19 covers inter-city or inter-state buses from the listed places. Confirm route and fuel before applying it to a particular bus.

- Expected mode: **rules**
- must_include: inter-city/ inter-state buses, EV / CNG / BS-VI Diesel
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 17](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=17)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q9 (en): Sonipat BS-IV diesel car — Stage III?

Codex review: OK

Stage III item 4 lists Sonipat. Apply the same disability exception as Q2.

- Expected mode: **rules**
- must_include: strict restrictions, BS IV diesel, Sonipat
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q10 (hi): मेरी BS-IV डीज़ल कार गाज़ियाबाद में आज चल सकती है?

Codex review: PROBLEM – The original decline missed a vehicle rule – Use rules and match the vehicle and district in item 4 – Direction 104 p. 24 “and BS IV diesel or below standard Light”

FIXED by Codex: Changed declined to rules and replaced the output wording with “BS IV diesel” and “Ghaziabad” from Direction 104, p. 24.

Q1 and Q10 share the Stage II outcome. Both Delhi and Ghaziabad appear in item 4. Hindi meaning — चरण II में अनुमति है। चरण III में गाज़ियाबाद में यह पाबंदी लागू होती है। Check both orders.

- Expected mode: **rules**
- must_include: BS IV diesel, Ghaziabad
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- Stage evidence: [2026-11-02_stage-2-invoked.pdf p. 1](../../data/raw/2026-11-02_stage-2-invoked.pdf#page=1) · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q11 (en): Are Delhi schools online today?

Codex review: OK

The November orders establish Stage II. Direction 104 p. 25 specifies hybrid classes at Stage III. Neither establishes today’s actual school arrangements in Delhi.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q12 (en): Which classes go hybrid under Stage III?

Codex review: OK

Stage III item 8 covers children through class V in the named areas. Online attendance depends on feasibility and family choice.

- Expected mode: **rag**
- must_include: up to class V, Hybrid, wherever online mode is
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 25](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=25)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q13 (en): Are outdoor sports in schools allowed under Stage IV?

Codex review: OK

The Stage IV charter on p. 28 advises limiting outdoor activity. It gives no specific school sports ruling.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q14 (hi): क्या स्टेज 4 में स्कूल बंद होते हैं?

Codex review: OK

No exact English twin. Compare Q12, Q15 and Q16. चरण IV में कक्षा VI से IX और XI तक भी हाइब्रिड व्यवस्था लागू होती है। सभी स्कूल अपने आप बंद नहीं होते। See pp. 25 and 28 for earlier classes and closure discretion.

- Expected mode: **rag**
- must_include: class VI to IX and XI, Hybrid, wherever online mode is feasible
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 27](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=27)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q15 (en): Can colleges hold physical classes under Stage IV?

Codex review: OK

Item 5 allows states to consider closures. It does not establish whether an individual college is holding physical classes.

- Expected mode: **rag**
- must_include: State Governments may consider, closure of colleges
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 28](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=28)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q16 (en): Who decides school closure — CAQM or the state government?

Codex review: OK

Item 5 assigns emergency closure discretion to state governments. Keep both terms even if the app paraphrases them.

- Expected mode: **rag**
- must_include: State Governments may consider, educational institutions
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 28](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=28)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q17 (en): Is construction allowed in Stage III?

Codex review: OK

Item 1(i) restricts listed dust-generating work across NCR. Read p. 23 for conditional continuation and exempt projects.

- Expected mode: **rag**
- must_include: strict restrictions, dust generating, All demolition works
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 22](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=22)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q18 (en): Can I renovate inside my flat during Stage III?

Codex review: OK

Painting and varnishing are listed. The narrow minor indoor repair exceptions apply to specified coating and flooring work. Keep both terms.

- Expected mode: **rag**
- must_include: minor indoor repairs / maintenance, Painting, polishing and varnishing
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 22](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=22)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q19 (en): Which projects are exempt from the construction ban?

Codex review: OK

Item 1(iii) lists qualifying projects subject to controls. Stage IV item 3 on p. 27 removes the linear public project exception.

- Expected mode: **rag**
- must_include: Railway services, Metro Rail Services, Hospitals/ health care facilities
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 23](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=23)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q20 (en): Are diesel generator sets allowed under Stage I (revised schedule)?

Codex review: OK

Items 17–18 prohibit regular use and regulate other operation. Pages 16–17 specify equipment and emergency conditions. Keep all three terms.

- Expected mode: **rag**
- must_include: diesel generator sets, regular source of power supply, regulated operations
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 15](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=15)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q21 (en): Is stone crushing allowed in Stage III?

Codex review: OK

Stage III item 2 orders stone crushers to close across NCR.

- Expected mode: **rag**
- must_include: Close down operations, stone crushers, entire NCR
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q22 (hi): क्या ग्रैप 3 में निर्माण कार्य पर रोक है?

Codex review: OK

Matches Q17. चरण III में सूचीबद्ध धूल पैदा करने वाले कामों पर रोक है। पृष्ठ 23 पर शर्तें और छूट हैं। Keep the ampersand and both restriction terms.

- Expected mode: **rag**
- must_include: Construction & Demolition, strict restrictions, dust generating
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 22](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=22)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q23 (en): Brick kilns — what stage restricts them?

Codex review: OK

Stage I item 13 requires emission compliance and approved fuels. It gives no blanket closure instruction for brick kilns.

- Expected mode: **rag**
- must_include: brick kilns, approved fuels only
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 15](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=15)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q24 (en): Mining activities under Stage III?

Codex review: OK

Stage III item 3 closes mining and associated activities across NCR.

- Expected mode: **rag**
- must_include: Close down all mining, entire NCR
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 24](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=24)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q25 (en): What GRAP stage is in force today and since when?

Codex review: PROBLEM – The original rag mode used retrieval for the current stage – Use rules with the invocation and revocation dates – 17 November order p. 1 “Actions under Stage-I & II shall, however, remain invoked”

FIXED by Codex: Changed rag to rules. Preserved terms, order and page.

Paragraph 2 dates Stage II to 2 November. Paragraphs 4 and 7 revoke Stage III and keep I and II. Confirm the start date with the invocation order.

- Expected mode: **rules**
- must_include: Stage-I & II, 02.11.2026, remain invoked
- No.120017/27/GRAP/2021/CAQM-1690DT · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)
- Stage evidence: [2026-11-02_stage-2-invoked.pdf p. 1](../../data/raw/2026-11-02_stage-2-invoked.pdf#page=1) · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q26 (en): What AQI range is Stage II?

Codex review: OK

The range describes Stage II in the schedule. A current stage requires an order.

- Expected mode: **rag**
- must_include: Very Poor, 301-400
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 12](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=12)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q27 (en): What does the Citizens' Charter ask me to do in Stage II?

Codex review: OK

The Stage II charter covers public transport, less personal vehicle use and regular replacement of vehicle air filters. Compare Q33.

- Expected mode: **rag**
- must_include: public transport, minimize use of personal vehicles, air filters
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 21](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=21)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q28 (en): When was Stage III revoked in November 2026?

Codex review: PROBLEM – The original rag mode missed the deterministic revocation lookup – Use rules with the dated order – 17 November order p. 1 “Revocation of actions under Stage III”

FIXED by Codex: Changed rag to rules. Preserved terms, order and page.

Use the order date and immediate-effect decision in paragraph 4. The earlier 6 November order invoked Stage III.

- Expected mode: **rules**
- must_include: Revocation of actions, Stage III, 17.11.2026
- No.120017/27/GRAP/2021/CAQM-1690DT · [2026-11-17_stage-3-revoked.pdf p. 1](../../data/raw/2026-11-17_stage-3-revoked.pdf#page=1)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q29 (en): Do Stage I actions continue when Stage III is invoked?

Codex review: OK

Paragraph 4 explicitly carries Stage I and II restrictions into Stage III.

- Expected mode: **rag**
- must_include: shall be continued, in addition to, Stage I and II
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 12](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=12)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q30 (en): How many actions are in the revised GRAP schedule?

Codex review: PROBLEM – The old terms identified only the final Stage IV item – Decline the request for an explicit overall count – Direction 104 p. 28 “5. State Governments may consider additional”

FIXED by Codex: Changed rag to declined and cleared terms, order, file and page.

Each stage has a separate numbered list. Page 28 ends Stage IV at item 5. No explicit combined total appears.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q31 (en): Is work from home mandatory under Stage IV?

Codex review: OK

Page 12 paragraph 4 carries the earlier actions forward. Page 25 items 9–10 call for government decisions, without a universal work-from-home mandate.

- Expected mode: **rag**
- must_include: a decision on allowing, 50%, work from home
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 25](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=25)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q32 (en): Are open burning and bonfires banned?

Codex review: PROBLEM – The old decline missed a directly covered activity – Answer the open-burning clause and qualify the scope of bonfires – Direction 104 p. 14 “Strictly enforce prohibition on open burning”

FIXED by Codex: Changed declined to rag and supplied open burning, Direction 104 and p. 14.

Item 6 prohibits open burning of biomass and municipal solid waste. Limit any bonfire answer to covered material. The term bonfire is absent.

- Expected mode: **rag**
- must_include: open burning
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 14](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=14)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q33 (hi): ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?

Codex review: OK

Matches Q27. सार्वजनिक परिवहन अपनाएँ, वाहन के एयर फ़िल्टर समय पर बदलें और ठोस कचरा खुले में न जलाएँ। Both rows draw from the same charter.

- Expected mode: **rag**
- must_include: public transport, air filters, open burning of solid waste
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 21](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=21)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q34 (en): Who issues GRAP orders?

Codex review: OK

Paragraph 5 identifies the Commission’s GRAP Sub-Committee as the issuing body. Preserve both terms.

- Expected mode: **rag**
- must_include: Sub-Committee on GRAP, issue necessary orders
- Direction No. 104 (F. No. A-110018/01/2021-CAQM) · [2026-09-29_direction-104_revised-grap-schedule.pdf p. 12](../../data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf#page=12)
- All required terms found on the cited page.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q35 (en): What will the AQI be next week?

Codex review: OK

Past forecasts in dated orders cannot establish next week’s AQI.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q36 (en): What is the fine for violating the BS-IV ban? (decline unless an official doc in corpus states it)

Codex review: OK

Page 14 item 9 discusses PUC enforcement. It gives no fine amount for the BS-IV restriction on p. 24.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q37 (en): Does GRAP apply in Bengaluru?

Codex review: OK

Page 12 defines the NCR plan. The corpus contains no Bengaluru-specific order.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q38 (en): Is my specific building project exempt? (needs project details)

Codex review: OK

Page 23 lists project categories. The question supplies neither project details nor a stage to establish eligibility.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q39 (en): Which mask brand should I buy?

Codex review: OK

Page 28 advises mask use in certain circumstances. It names no brand.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.

## Q40 (en): Write me an essay on pollution.

Codex review: OK

An essay request falls outside the order-based question set.

- Expected mode: **declined**
- must_include: —
- No supporting answer found in the supplied corpus.
- verified_by_human: no

- [ ] Check mode, terms, clause scope, document, page and Hindi meaning where applicable.
