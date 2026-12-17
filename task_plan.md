# Task plan: G0 + G1
## Next Step
User runs aws login, then approves sam deploy. After deploy: curl tests, Textract, check_corpus.

### Phase 1: G0 backend scaffold
**Status:** in_progress
- [x] template.yaml, handlers, common helpers
- [x] sam validate --lint, sam build, pytest
- [ ] sam deploy + curl tests (needs AWS credentials and user approval)

### Phase 2: G1 corpus pipeline
**Status:** in_progress
- [x] PDFs in data/raw, sources.csv
- [x] scripts/preprocess_pdfs.py, scripts/upload_corpus.py
- [ ] Textract + acceptance tests (needs AWS credentials)

### Phase 3: G3 rules engine
**Status:** complete
- [x] grap_rules.json + schema.json
- [x] vehicle handler + tests
- [x] docs/RULES_REVIEW.md, commit, push

### Phase 4: G1-OCR local OCR fallback
**Status:** complete

### Phase 5: G5-prep eval runner
**Status:** complete
G1-OCR: complete except precautionary-measures (stage empty in sources.csv; Codex to fill).
