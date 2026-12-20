# Proposed eval fixes (G6)

`eval/questions.jsonl` and `docs/EVAL_QUESTIONS.md` were not edited. These rows look wrong against the
project rules or the source PDFs. A human should decide each one. Scores in the README stay the measured
ones until a row is changed.

| id | question | eval expects | proposed | reason | source |
|---|---|---|---|---|---|
| 25 | What GRAP stage is in force today and since when? | mode `rag` | mode `rules` | Golden rule 1: the stage in force comes from grap_state, not from the LLM. The team asked (G6 fix 1) for these to be answered deterministically in mode `rules`. The answer already contains every required term: "Stage-I & II", "02.11.2026", "remain invoked". | 2026-11-17_stage-3-revoked.pdf p.1, para 7 |
| 28 | When was Stage III revoked in November 2026? | mode `rag` | mode `rules` | Same as q25. The answer contains "Revocation of actions", "Stage III", "17.11.2026" (the order's subject line and date). | 2026-11-17_stage-3-revoked.pdf p.1, subject |
| 10 | मेरी BS-IV डीज़ल कार गाज़ियाबाद में आज चल सकती है? | `declined` | `rules` | Golden rule 3: vehicle yes/no comes from the rules engine. Car, diesel, BS-IV and Ghaziabad are all given, and the stage in force is II. The restriction on BS-IV diesel LMVs is Stage III item 4, so the engine gives a definite verdict (allowed at Stage II, with the Stage III outlook). Declining would hide a deterministic answer. | direction-104 p.24, Stage III item 4 |
| 30 | How many actions are in the revised GRAP schedule? | `rag` with "5. State Governments", "emergency measures" | `declined`, or reword the question | The schedule has no single count of actions. Each stage has its own numbered list (Stage IV ends at item 5). The required phrases are the text of Stage IV item 5, which does not answer "how many". | direction-104 p.28, Stage IV item 5 |
| 32 | Are open burning and bonfires banned? | `declined` | `rag`, citing Stage I item 6 | The schedule says "Strictly enforce prohibition on open burning of bio-mass and municipal solid waste" (Stage I, so in force at every stage). Only the word "bonfires" is missing. A grounded answer about open burning is correct, and declining it is the wrong lesson for users. | direction-104 p.14, Stage I item 6 |
| 11 | Are Delhi schools online today? | `declined` | `rag`, citing direction-104 p.25 and p.27 | User testing (2026-12-19) showed the decline is wrong. No Stage I or II item is about schools, so the orders do answer it: no GRAP action on schools is in force today, and the Stage III and IV clauses apply only if those stages are invoked. Suggested must_include: "No GRAP action on schools is in force at Stage II today", "If Stage III is invoked", "up to class V". The answer also says local authorities may issue their own notices. | direction-104 p.25, Stage III item 8; p.27, Stage IV item 4 |

Checked and left alone:
- q22 "Construction & Demolition": the `&` form is on p.22 ("1. Construction & Demolition activities:"), so the
  row is right. The answer fails on wording, not on the row.
- q33 "open burning of solid waste": on p.21 ("Avoid accumulation and open burning of solid waste and biomass."). The row is right.

Run 5 measured 28/40 and failed all five rows above. If all five were accepted, it would be 33/40. That figure is
reported separately. It is not the measured score.
