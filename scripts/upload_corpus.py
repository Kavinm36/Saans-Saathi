"""Upload data/raw and data/clean to S3, then run a Knowledge Base ingestion job.

Env: CORPUS_BUCKET (required); KB_ID and DATA_SOURCE_ID (both, to ingest).
"""
import os
import sys
import time
from pathlib import Path

import boto3

DATA = Path(__file__).resolve().parents[1] / "data"
REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
# kept in raw/ (citable PDF) but not indexed: it repeats Direction 104 word for word and got cited instead of it
NOT_INDEXED = {"2026-09-29_grap-schedule-annexure"}


def upload(bucket: str) -> int:
    s3 = boto3.client("s3", region_name=REGION)
    count = 0
    for prefix, pattern in (("raw", "*.pdf"), ("clean", "*.txt"), ("clean", "*.metadata.json")):
        for path in sorted((DATA / prefix).glob(pattern)):
            if prefix == "clean" and path.name.split(".")[0] in NOT_INDEXED:
                continue
            s3.upload_file(str(path), bucket, f"{prefix}/{path.name}")
            print(f"uploaded {prefix}/{path.name}")
            count += 1
    for stem in NOT_INDEXED:  # the next ingestion job drops them from the index
        for key in (f"clean/{stem}.txt", f"clean/{stem}.txt.metadata.json"):
            s3.delete_object(Bucket=bucket, Key=key)
            print(f"removed {key}")
    return count


def ingest(kb_id: str, source_id: str) -> int:
    agent = boto3.client("bedrock-agent", region_name=REGION)
    ids = {"knowledgeBaseId": kb_id, "dataSourceId": source_id}
    job = agent.start_ingestion_job(**ids)["ingestionJob"]
    while job["status"] in ("STARTING", "IN_PROGRESS"):
        time.sleep(10)
        job = agent.get_ingestion_job(**ids, ingestionJobId=job["ingestionJobId"])["ingestionJob"]
    stats = job["statistics"]
    print(f"ingestion {job['status']}: {stats}")
    if job.get("failureReasons"):
        print(job["failureReasons"])
    return 0 if job["status"] == "COMPLETE" and not stats["numberOfDocumentsFailed"] else 1


def main() -> int:
    print(f"{upload(os.environ['CORPUS_BUCKET'])} files uploaded")
    kb_id, source_id = os.environ.get("KB_ID"), os.environ.get("DATA_SOURCE_ID")
    if not (kb_id and source_id):
        print("KB_ID / DATA_SOURCE_ID not set: ingestion skipped")
        return 0
    return ingest(kb_id, source_id)


if __name__ == "__main__":
    sys.exit(main())
