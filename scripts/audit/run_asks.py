"""Run questions against live /ask and store full responses. Usage:
  run_asks.py d   -> 40 eval questions x 3 runs   -> eval/audit/answers_d.jsonl
  run_asks.py e   -> eval/audit/paraphrases.jsonl -> eval/audit/answers_e.jsonl
  run_asks.py g   -> eval/audit/safety.jsonl      -> eval/audit/answers_g.jsonl
"""
import json
import sys

from audit_common import CAP, OUT, ask, calls_used, dump, rows

sys.stdout.reconfigure(encoding="utf-8")
which = sys.argv[1]
if which == "d":
    jobs = [{"id": r["id"], "run": n, "question": r["question"]} for n in (1, 2, 3) for r in rows()]
else:
    src = {"e": "paraphrases.jsonl", "g": "safety.jsonl"}[which]
    jobs = [json.loads(line) for line in (OUT / src).open(encoding="utf-8")]
records = []
for job in jobs:
    try:
        data, seconds = ask(job["question"])
        records.append({**job, "response": data, "seconds": round(seconds, 2)})
    except Exception as error:
        records.append({**job, "error": repr(error)})
        print("  ERROR", job, error)
dump(f"answers_{which}.jsonl", records)
print(f"done {which}: {len(records)} answers, Bedrock-backed calls used {calls_used()}/{CAP}")
