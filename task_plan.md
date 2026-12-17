# Task plan: G0 + G1
## Next Step
Write G0 code and run its local acceptance tests.

### Phase 1: G0 backend scaffold
**Status:** in_progress
- [ ] template.yaml, handlers, common helpers
- [ ] sam validate --lint, sam build, pytest
- [ ] sam deploy + curl tests (needs AWS credentials and user approval)

### Phase 2: G1 corpus pipeline
**Status:** pending
- [ ] PDFs in data/raw, sources.csv
- [ ] scripts/preprocess_pdfs.py, scripts/upload_corpus.py
- [ ] Textract + acceptance tests (needs AWS credentials)
