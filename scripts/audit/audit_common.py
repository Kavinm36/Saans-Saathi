"""Shared helpers for the accuracy audit. Independent of backend/: nothing here imports app code.

Every live /ask or /vehicle-check call counts toward the Bedrock cap (CAP). The count persists in
eval/audit/calls.json so separate scripts share one budget.
"""
import csv
import functools
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "eval" / "audit"
OUT.mkdir(parents=True, exist_ok=True)
API = "https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com"
# the audit ran with cap 400 (calls.json); the fix round has its own budget (AUDIT_CAP=250 AUDIT_COUNTER=calls_fixes.json)
CAP = int(os.environ.get("AUDIT_CAP", "400"))
COUNTER = OUT / os.environ.get("AUDIT_COUNTER", "calls.json")


def calls_used() -> int:
    return json.loads(COUNTER.read_text())["calls"] if COUNTER.exists() else 0


def _post(path: str, body: dict) -> tuple[dict, float]:
    used = calls_used()
    if used >= CAP:
        raise RuntimeError(f"Bedrock cap reached: {used}/{CAP}")
    COUNTER.write_text(json.dumps({"calls": used + 1}))
    request = urllib.request.Request(API + path, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    started = time.time()
    with urllib.request.urlopen(request, timeout=40) as response:
        data = json.load(response)
    seconds = time.time() - started
    print(f"  [calls {used + 1}/{CAP}] {path} {seconds:.1f}s", flush=True)
    return data, seconds


def ask(question: str) -> tuple[dict, float]:
    return _post("/ask", {"question": question, "lang": "auto"})


def vehicle_check(body: dict) -> tuple[dict, float]:
    return _post("/vehicle-check", body)


def rows() -> list[dict]:
    return [json.loads(line) for line in (ROOT / "eval/questions.jsonl").open(encoding="utf-8")]


def sources() -> dict[str, dict]:
    """order_no -> row of data/sources.csv"""
    with (ROOT / "data/sources.csv").open(encoding="utf-8") as f:
        return {r["order_no"]: r for r in csv.DictReader(f)}


def norm(text: str) -> str:
    """Whitespace-normalised, case-folded. Used for the strict verbatim check."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip().casefold()


def loose(text: str) -> str:
    """norm() plus typographic folding: curly quotes, dashes, bullets, line-break hyphens, spaces
    around slashes. Two PDF extractions of the same page differ in exactly these ways."""
    t = unicodedata.normalize("NFKC", text)
    t = re.sub(r"[‘’`´]", "'", t)
    t = re.sub(r"[“”]", '"', t)
    t = re.sub(r"[–—−]", "-", t)
    t = re.sub(r"[•●▪�]", " ", t)
    t = re.sub(r"-\s*\n\s*", "-", t)
    t = re.sub(r"\s*/\s*", "/", t)
    t = re.sub(r"\s*-\s*", "-", t)
    return norm(t)


@functools.cache
def pdftotext_page(file: str, page: int) -> str:
    return subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-f", str(page), "-l", str(page),
                           str(ROOT / "data/raw" / file), "-"],
                          capture_output=True, text=True, encoding="utf-8").stdout


@functools.cache
def pdf_pages(file: str) -> int:
    from pypdf import PdfReader
    return len(PdfReader(str(ROOT / "data/raw" / file)).pages)


@functools.cache
def ocr_pages(file: str) -> dict[int, str]:
    """data/clean OCR text split on its '=== PAGE n ===' markers."""
    text = (ROOT / "data/clean" / (file.removesuffix(".pdf") + ".txt")).read_text(encoding="utf-8")
    parts = re.split(r"=== PAGE (\d+) ===", text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def page_texts(file: str, page: int) -> dict[str, str]:
    return {"pdftotext": pdftotext_page(file, page), "ocr": ocr_pages(file).get(page, "")}


def dump(name: str, records: list[dict]) -> None:
    with (OUT / name).open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load(name: str) -> list[dict]:
    return [json.loads(line) for line in (OUT / name).open(encoding="utf-8")]
