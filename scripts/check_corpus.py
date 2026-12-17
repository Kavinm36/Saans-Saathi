"""G1 acceptance checks over data/raw and data/clean."""
import json
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {"order_no", "date", "stage", "effect", "source_file"}


def problems(pdf: Path) -> list[str]:
    txt = ROOT / "data" / "clean" / f"{pdf.stem}.txt"
    meta = Path(f"{txt}.metadata.json")
    if not txt.exists() or not meta.exists():
        return ["missing .txt or metadata"]
    found = []
    text = txt.read_text(encoding="utf-8")
    markers = [int(n) for n in re.findall(r"^=== PAGE (\d+) ===$", text, re.M)]
    pages = len(PdfReader(pdf).pages)
    if markers != list(range(1, pages + 1)):
        found.append(f"{len(markers)} page markers, PDF has {pages}")
    if "commission" not in text.lower() and "GRAP" not in text:
        found.append("no 'Commission' or 'GRAP'")
    body = re.sub(r"=== PAGE \d+ ===|\s", "", text)
    # Devanagari vowel signs are category M; count them as letters, not junk
    ok = lambda c: c.isalnum() or unicodedata.category(c).startswith("M") or c in ".,;:()[]/-'\"‘’“”–—&%"
    junk = sum(not ok(c) for c in body) / max(1, len(body))
    if junk >= 0.15:
        found.append(f"junk {junk:.0%}")
    try:
        missing = REQUIRED - set(json.loads(meta.read_text(encoding="utf-8"))["metadataAttributes"])
        if missing:
            found.append(f"metadata missing {sorted(missing)}")
    except (ValueError, KeyError) as error:
        found.append(f"bad metadata: {error!r}")
    return found


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    pdfs = sorted((ROOT / "data" / "raw").glob("*.pdf"))
    failed = 0
    for pdf in pdfs:
        found = problems(pdf)
        failed += bool(found)
        print(f"{'FAIL' if found else 'PASS'}  {pdf.name}  {'; '.join(found)}")
    print(f"{len(pdfs) - failed}/{len(pdfs)} passed")
    return 1 if failed or not pdfs else 0


if __name__ == "__main__":
    sys.exit(main())
