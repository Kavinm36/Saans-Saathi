"""data/raw/*.pdf -> data/clean/<name>.txt + <name>.txt.metadata.json.

Schedules (effect=schedule in data/sources.csv) have a clean text layer: pypdf.
Everything else is a scan: Amazon Textract via S3 (needs env CORPUS_BUCKET).
"""
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

import boto3
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
ORDER_NO = re.compile(r"No\.\s*(1\d[\w./\- ()]*?CAQM[\w./\- ()]*?)(?=\s*Date|\s*$)", re.M)


def textract_pages(pdf: Path, page_count: int) -> list[str]:
    bucket = os.environ["CORPUS_BUCKET"]
    key = f"raw/{pdf.name}"
    boto3.client("s3").upload_file(str(pdf), bucket, key)
    textract = boto3.client("textract")
    job = textract.start_document_text_detection(
        DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}})["JobId"]
    while (result := textract.get_document_text_detection(JobId=job))["JobStatus"] == "IN_PROGRESS":
        time.sleep(5)
    if result["JobStatus"] != "SUCCEEDED":
        raise RuntimeError(f"Textract {result['JobStatus']}: {result.get('StatusMessage', '')}")
    pages: list[list[str]] = [[] for _ in range(page_count)]
    while True:
        for block in result["Blocks"]:
            if block["BlockType"] == "LINE":
                pages[block["Page"] - 1].append(block["Text"])
        if not (token := result.get("NextToken")):
            return ["\n".join(lines) for lines in pages]
        result = textract.get_document_text_detection(JobId=job, NextToken=token)


def metadata(row: dict[str, str], text: str) -> dict:
    found = ORDER_NO.search(text)
    attributes = {
        "order_no": row["order_no"] or (found.group(1).strip() if found else ""),
        "date": row["date"],
        "subject": row["subject"],
        "stage": row["stage"] or "none",
        "effect": row["effect"],
        "source_file": row["file"],
        "official_url": row["official_url"],
    }
    # Bedrock rejects empty metadata values.
    return {"metadataAttributes": {k: v for k, v in attributes.items() if v}}


def process(row: dict[str, str]) -> dict:
    pdf = RAW / row["file"]
    reader = PdfReader(pdf)
    if row["effect"] == "schedule":
        pages = [page.extract_text() or "" for page in reader.pages]
    else:
        pages = textract_pages(pdf, len(reader.pages))
    text = "".join(f"=== PAGE {n} ===\n{page}\n" for n, page in enumerate(pages, 1))
    out = CLEAN / f"{pdf.stem}.txt"
    out.write_text(text, encoding="utf-8")
    meta = metadata(row, text)
    Path(f"{out}.metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta["metadataAttributes"]


def main() -> int:
    CLEAN.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "sources.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    failed = 0
    for row in rows:
        try:
            meta = process(row)
            print(f"OK    {row['file']}  order_no={meta.get('order_no', 'MISSING')}")
        except Exception as error:  # report every file, then exit non-zero
            failed += 1
            print(f"FAIL  {row['file']}  {type(error).__name__}: {error}")
    print(f"{len(rows) - failed}/{len(rows)} processed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
