"""G2 retrieval test: 5 known eval questions must return the expected source_file in the top 3 chunks.

Env: KB_ID (required), AWS_REGION (default ap-southeast-2).
"""
import json
import os
import sys
from pathlib import Path

import boto3

REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
IDS = (12, 17, 21, 25, 28)  # eval/questions.jsonl ids, mixed topics and source orders


def main() -> int:
    rows = [json.loads(line) for line in
            (Path(__file__).resolve().parents[1] / "eval" / "questions.jsonl").open(encoding="utf-8")]
    agent = boto3.client("bedrock-agent-runtime", region_name=REGION)
    passed = 0
    for q in (r for r in rows if r["id"] in IDS):
        hits = agent.retrieve(
            knowledgeBaseId=os.environ["KB_ID"], retrievalQuery={"text": q["question"]},
            retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 3}},
        )["retrievalResults"]
        got = [(h["metadata"].get("source_file"), round(h.get("score", 0), 3)) for h in hits]
        ok = q["source_file"] in [g[0] for g in got]
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  q{q['id']}  expected={q['source_file']}  top3={got}")
    print(f"{passed}/{len(IDS)} passed")
    return 0 if passed == len(IDS) else 1


if __name__ == "__main__":
    sys.exit(main())
