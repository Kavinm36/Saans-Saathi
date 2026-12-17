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
