"""Score eval/questions.jsonl.

--local      rules-mode questions only, through the vehicle handler (no AWS)
--api <url>  every question, through the deployed POST /ask
Pass = right mode, every must_include term in the answer, expected order cited.
"""
import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

from validate_eval import load

ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = {"gurugram": "Gurugram", "faridabad": "Faridabad", "ghaziabad": "Ghaziabad",
             "noida": "Gautam Budh Nagar", "sonipat": "Sonipat", "delhi": "Delhi"}
TYPES = (("truck", "goods"), ("goods", "goods"), ("bus", "bus"), ("taxi", "taxi"), ("cab", "taxi"),
         ("two wheeler", "two_wheeler"), ("scooter", "two_wheeler"), ("bike", "two_wheeler"))
STAGES = {"iv": 4, "iii": 3, "ii": 2, "i": 1, "4": 4, "3": 3, "2": 2, "1": 1}


def vehicle_from(question: str) -> tuple[dict, int | None]:
    """(vehicle-check body, stage named in the question). Unsaid: car, diesel, BS-IV, Delhi."""
    q = question.lower()
    bs = re.search(r"bs[- ]?(vi|iv|iii)\b", q)
    stage = re.search(r"stage[- ]?(iv|iii|ii|i|[1-4])\b", q)
    body = {
        "vehicle_type": next((kind for word, kind in TYPES if re.search(rf"\b{word}\b", q)), "car"),
        "fuel": next((f for f in ("petrol", "cng", "electric") if f in q), "diesel"),
        "bs_norm": f"BS-{bs.group(1).upper()}" if bs else "BS-IV",
        # "entering Delhi from outside" also names Delhi; a specific district wins
        "district": next((name for word, name in DISTRICTS.items() if word in q), "Delhi"),
        "essential_goods": "essential goods" in q,
    }
    if body["vehicle_type"] == "goods" and "truck" in q:
        body["goods_class"] = "HGV"  # the schedule: "trucks i.e. Heavy Goods Vehicles (HGVs)"
    if "from outside" in q:
        body["registered_in"] = "outside"
    if re.search(r"inter-?(city|state)", q):
        body["interstate_bus"] = True
    return body, STAGES[stage.group(1)] if stage else None


def norm(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def problems(row: dict, mode: str, answer: str, orders: list[str]) -> list[str]:
    found = [] if mode == row["expected_mode"] else [f"mode {mode}, expected {row['expected_mode']}"]
    missing = [t for t in row["must_include"] if norm(t) not in norm(answer)]
    if missing:
        found.append(f"missing terms {missing}")
    if row["expected_order_no"] and row["expected_order_no"] not in orders:
        found.append(f"cited {orders or 'nothing'}")
    return found


def ask_local(row: dict) -> tuple[str, str, list[str]]:
    sys.path.insert(0, str(ROOT / "backend" / "src"))
    from vehicle import app

    body, stage = vehicle_from(row["question"])
    stage = stage or json.loads((ROOT / "data/grap_state.json").read_text(encoding="utf-8"))["stage"]
    # no AWS: stage from the question, no rewording, no presigned link
    app.current_stage, app.reword, app.pdf_url = (lambda: stage), (lambda *a: ""), (lambda f: f"raw/{f}")
    response = app.lambda_handler({"body": json.dumps(body)}, None)
    data = json.loads(response["body"])
    answer = f"{data['explanation']} {data['explanation_hi']}"
    return "rules", answer, [data["citation"]["order_no"]]


def ask_api(url: str, row: dict) -> tuple[str, str, list[str]]:
    request = urllib.request.Request(
        url.rstrip("/") + "/ask", headers={"Content-Type": "application/json"},
        data=json.dumps({"question": row["question"], "lang": "auto"}).encode())
    with urllib.request.urlopen(request, timeout=35) as response:
        data = json.load(response)
    LAST["response"] = data  # kept for --save
    return data["mode"], data["answer"], [c["order_no"] for c in data["citations"]]


LAST: dict = {}


def p(values: list[float], pct: int) -> float:
    """Nearest-rank percentile."""
    ranked = sorted(values)
    return ranked[max(0, -(-pct * len(ranked) // 100) - 1)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--local", action="store_true")
    target.add_argument("--api", metavar="URL")
    parser.add_argument("--verified-only", action="store_true", help="only rows with verified_by_human = yes")
    parser.add_argument("--save", metavar="JSONL", help="append full responses (the accuracy audit's d-set format)")
    args = parser.parse_args()

    rows = load()
    if args.verified_only:
        rows = [r for r in rows if r["verified_by_human"] == "yes"]
        if not rows:
            print("no rows have verified_by_human = yes")
            return 1
    if args.local:
        rows = [r for r in rows if r["expected_mode"] == "rules"]
    results, passed, seconds, saved = [], 0, [], []
    run = 1
    if args.save and Path(args.save).exists():
        run += max((json.loads(line)["run"] for line in Path(args.save).open(encoding="utf-8")), default=0)
    for row in rows:
        started = time.time()
        try:
            found = problems(row, *(ask_local(row) if args.local else ask_api(args.api, row)))
        except Exception as error:  # one bad call must not stop the run
            found = [f"{type(error).__name__}: {error}"]
        seconds.append(time.time() - started)
        if args.save and LAST:
            saved.append({"id": row["id"], "run": run, "question": row["question"],
                          "response": LAST.pop("response"), "seconds": round(seconds[-1], 2)})
        passed += not found
        results.append(f"| {row['id']} | {'FAIL' if found else 'PASS'} | {'; '.join(found) or '-'} |")

    unverified = sum(r["verified_by_human"] != "yes" for r in rows)
    mode = "local (rules questions only)" if args.local else "api"
    report = "\n".join([f"# Eval {time.strftime('%Y-%m-%d %H:%M')} — {mode}", "",
                        "| id | result | problems |", "|---|---|---|", *results, "",
                        f"Total: {passed}/{len(rows)}. Rows not yet human-verified: {unverified}.",
                        f"Latency: p50 {p(seconds, 50):.2f} s, p95 {p(seconds, 95):.2f} s, max {max(seconds):.2f} s.", ""])
    out = ROOT / "eval" / f"results_{time.strftime('%Y%m%d_%H%M%S')}.md"
    out.write_text(report, encoding="utf-8", newline="\n")
    if args.save:
        with Path(args.save).open("a", encoding="utf-8", newline="\n") as handle:
            handle.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in saved)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{report}\nsaved {out.relative_to(ROOT)}")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
