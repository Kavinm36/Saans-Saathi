"""Check eval/questions.jsonl: 40 rows, right fields, order numbers known to data/sources.csv."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "eval" / "questions.jsonl"
FIELDS = {"id": int, "lang": str, "question": str, "expected_mode": str, "must_include": list,
          "expected_order_no": str, "verified_by_human": str}


def errors_in(rows: list[dict], orders: set[str]) -> list[str]:
    errors = [] if len(rows) == 40 else [f"expected 40 rows, found {len(rows)}"]
    seen = set()
    for n, row in enumerate(rows, 1):
        bad = [f for f, kind in FIELDS.items() if not isinstance(row.get(f), kind)]
        if bad:
            errors.append(f"line {n}: missing or wrong type: {', '.join(bad)}")
            continue
        if row["id"] in seen:
            errors.append(f"line {n}: duplicate id {row['id']}")
        seen.add(row["id"])
        if row["lang"] not in ("en", "hi") or row["expected_mode"] not in ("rules", "rag", "declined"):
            errors.append(f"line {n}: bad lang or expected_mode")
        order = row["expected_order_no"]
        if order and order not in orders:
            errors.append(f"line {n}: order not in sources.csv: {order}")
        if row["expected_mode"] != "declined" and not order:
            errors.append(f"line {n}: answered question has no expected_order_no")
    return errors


def load() -> list[dict]:
    return [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    with open(ROOT / "data" / "sources.csv", encoding="utf-8", newline="") as f:
        orders = {row["order_no"] for row in csv.DictReader(f)}
    rows = load()
    errors = errors_in(rows, orders)
    for error in errors:
        print(f"ERROR {error}")
    unreadable = [r["id"] for r in rows if r.get("expected_order_no") == "UNREADABLE"]
    if unreadable:
        print(f"WARNING placeholder order number UNREADABLE in ids {unreadable}")
    verified = sum(r.get("verified_by_human") == "yes" for r in rows)
    print(f"{len(rows)} rows, {len(errors)} errors, {verified} verified_by_human=yes")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
