"""data/raw/*.pdf -> data/clean/<name>.txt + <name>.txt.metadata.json.

Schedules (effect=schedule in data/sources.csv) have a clean text layer: pypdf.
Everything else is a scan: --ocr textract (default; Amazon Textract via S3, needs env
CORPUS_BUCKET) or --ocr local (Tesseract eng+hin on this machine; env TESSERACT, TESSDATA_PREFIX).
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import boto3
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
TESSERACT = os.environ.get("TESSERACT", r"C:\Program Files\Tesseract-OCR\tesseract.exe")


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


def local_pages(pdf: Path) -> list[str]:
    import pypdfium2  # only needed for --ocr local

    pages = []
    with tempfile.TemporaryDirectory() as tmp:
        for n, page in enumerate(pypdfium2.PdfDocument(pdf), 1):
            image = Path(tmp) / f"{n}.png"
            page.render(scale=300 / 72).to_pil().save(image)
            result = subprocess.run([TESSERACT, str(image), "-", "-l", "eng+hin"],
                                    capture_output=True, check=True)
            pages.append(result.stdout.decode("utf-8").strip())
            print(f"  {pdf.name} page {n}", flush=True)
    return pages


def metadata(row: dict[str, str]) -> dict:
    """Attributes straight from sources.csv. Empty values are left out (Bedrock rejects them)."""
    names = {"file": "source_file"}
    return {"metadataAttributes": {names.get(k, k): v for k, v in row.items() if v}}


def process(row: dict[str, str], ocr: str) -> dict:
    pdf = RAW / row["file"]
    reader = PdfReader(pdf)
    if row["effect"] == "schedule":
        pages = [page.extract_text() or "" for page in reader.pages]
    elif ocr == "local":
        pages = local_pages(pdf)
    else:
        pages = textract_pages(pdf, len(reader.pages))
    text = "".join(f"=== PAGE {n} ===\n{page}\n" for n, page in enumerate(pages, 1))
    out = CLEAN / f"{pdf.stem}.txt"
    out.write_text(text, encoding="utf-8")
    meta = metadata(row)
    Path(f"{out}.metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta["metadataAttributes"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", choices=("textract", "local"), default="textract")
    parser.add_argument("files", nargs="*", help="only these files from sources.csv")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    CLEAN.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "sources.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if not args.files or r["file"] in args.files]
    failed = 0
    for row in rows:
        try:
            meta = process(row, args.ocr)
            empty = [k for k, v in row.items() if not v]
            flags = [k for k, v in row.items() if v == "UNREADABLE"]
            print(f"OK    {row['file']}  left out (empty in sources.csv): {empty or '-'}"
                  f"  placeholder UNREADABLE: {flags or '-'}")
        except Exception as error:  # report every file, then exit non-zero
            failed += 1
            print(f"FAIL  {row['file']}  {type(error).__name__}: {error}", flush=True)
    print(f"{len(rows) - failed}/{len(rows)} processed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
