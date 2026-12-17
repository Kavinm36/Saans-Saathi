"""Print the rule review table and save it to docs/RULES_REVIEW.md."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    rules = json.loads((ROOT / "data/rules/grap_rules.json").read_text(encoding="utf-8"))["rules"]
    lines = ["| rule_id | stage | applies_to | effect | exemptions | page | needs_review |",
             "|---|---|---|---|---|---|---|"]
    for r in rules:
        applies = " · ".join("/".join(v) for v in r["applies_to"].values())
        applies += "".join(f" · {k}={'/'.join(map(str, v))}" for k, v in r["requires"].items())
        lines.append(f"| {r['rule_id']} | {r['stage']} | {applies} | {r['effect']} | "
                     f"{'; '.join(r['exemptions']) or '-'} | {r['source']['page']} | "
                     f"{'YES' if r['needs_review'] else 'no'} |")
    total = f"Total: {len(rules)} rules, {sum(r['needs_review'] for r in rules)} need review."
    table = "\n".join(lines)
    doc = ("# Vehicle rules: hand-verify against the PDF\n\n"
           "Source: `data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf` (PDF page numbers).\n"
           "`advisory` rules never change a verdict. applies_to = types · fuels · BS norms · districts · then any optional field the rule requires.\n\n"
           f"{table}\n\n{total}\n")
    (ROOT / "docs/RULES_REVIEW.md").write_text(doc, encoding="utf-8", newline="\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{table}\n{total}")


if __name__ == "__main__":
    main()
