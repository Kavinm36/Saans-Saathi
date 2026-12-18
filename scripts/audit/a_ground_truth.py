"""A. Ground truth: page terms (two extractions), order metadata, live stage state. No Bedrock calls."""
import json
import re
import sys

import boto3

from audit_common import ROOT, loose, norm, ocr_pages, page_texts, pdf_pages, pdftotext_page, rows, sources

sys.stdout.reconfigure(encoding="utf-8")
SRC = sources()
by_file = {r["file"]: r for r in SRC.values()}
out: dict = {"A1": [], "A2": [], "A3": {}}

# A1: every must_include term on the cited page, in pdftotext -layout AND in the OCR text
for row in rows():
    if not row["source_file"]:
        continue
    texts = page_texts(row["source_file"], row["page"])
    for term in row["must_include"]:
        res = {"id": row["id"], "page": row["page"], "term": term}
        for name, text in texts.items():
            res[name] = "strict" if norm(term) in norm(text) else "loose" if loose(term) in loose(text) else "MISSING"
        out["A1"].append(res)

# A2: expected_order_no/date vs sources.csv vs the PDF's first page; page count vs OCR markers
for row in rows():
    if not row["expected_order_no"]:
        continue
    src = SRC.get(row["expected_order_no"])
    issue = []
    if not src:
        issue.append("order_no not in sources.csv")
    elif src["file"] != row["source_file"]:
        issue.append(f"source_file {row['source_file']} != sources.csv {src['file']}")
    if row["page"] and row["page"] > pdf_pages(row["source_file"]):
        issue.append(f"page {row['page']} > PDF pages {pdf_pages(row['source_file'])}")
    out["A2"].append({"id": row["id"], "order_no": row["expected_order_no"], "issues": issue})

docs = []
for file, src in by_file.items():
    first = pdftotext_page(file, 1) + "\n" + ocr_pages(file).get(1, "")
    y, m, d = src["date"].split("-")
    number = re.search(r"CAQM-(\d+)", src["order_no"])
    found = {
        "date": f"{d}.{m}.{y}" in first or f"{d}/{m}/{y}" in first or f"{int(d)}" in first and y in first,
        "order_number": bool(number and number.group(1) in first.replace(" ", ""))
                        if number else ("104" in first),
        "pages_pdf": pdf_pages(file), "pages_ocr": len(ocr_pages(file)),
    }
    subj = re.search(r"Sub(?:ject)?\s*[.:]\s*(.{0,160})", re.sub(r"\s+", " ", first))
    found["subject_on_pdf"] = subj.group(1).strip() if subj else ""
    docs.append({"file": file, "order_no": src["order_no"], "date": src["date"],
                 "subject_csv": src["subject"], **found})
out["A2_docs"] = docs

# A3: live grap_state vs the PDFs
ddb = boto3.client("dynamodb", region_name="ap-southeast-2")
table = boto3.client("cloudformation", region_name="ap-southeast-2").describe_stack_resource(
    StackName="saans-saathi", LogicalResourceId="GrapStateTable")["StackResourceDetail"]["PhysicalResourceId"]
item = ddb.get_item(TableName=table, Key={"id": {"S": "current"}}, ConsistentRead=True)["Item"]
state = {k: next(iter(v.values())) for k, v in item.items()}
expected = {"stage": "2", "since": "2026-11-02", "order_no": "No.120017/27/GRAP/2021/CAQM-1675DT",
            "latest_order_no": "No.120017/27/GRAP/2021/CAQM-1690DT", "latest_order_date": "2026-11-17"}
inv = loose(pdftotext_page("2026-11-02_stage-2-invoked.pdf", 1) + ocr_pages("2026-11-02_stage-2-invoked.pdf")[1])
rev = loose(pdftotext_page("2026-11-17_stage-3-revoked.pdf", 1) + ocr_pages("2026-11-17_stage-3-revoked.pdf")[1])
out["A3"] = {
    "dynamodb": state,
    "field_checks": {k: state.get(k) == v for k, v in expected.items()},
    "pdf_1675_dated_02.11.2026": "02.11.2026" in inv,
    "pdf_1675_invokes_stage_ii": loose("invoke all actions under Stage-II") in inv,
    "pdf_1690_dated_17.11.2026": "17.11.2026" in rev,
    "pdf_1690_revokes_06.11.2026_order": loose("decides to revoke its order dated 06.11.2026") in rev,
    "pdf_1690_stage_i_ii_remain": loose("Stage-I & II shall, however, remain invoked") in rev,
    "pdf_1690_title": loose("Revocation of actions under Stage III") in rev,
    "seed_title_clause_verbatim": {
        k: loose(state[k]) in rev for k in ("latest_order_title", "latest_order_clause") if k in state},
}

(ROOT / "eval/audit/a_ground_truth.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
bad = [r for r in out["A1"] if "MISSING" in (r["pdftotext"], r["ocr"])]
print(f"A1 terms: {len(out['A1'])} checked, {len(bad)} missing in at least one extraction")
for r in bad:
    print("  ", r)
print(f"A2 rows: {sum(not r['issues'] for r in out['A2'])}/{len(out['A2'])} clean")
for r in out["A2"]:
    if r["issues"]:
        print("  ", r)
for d in docs:
    print("  doc", d["file"], {k: d[k] for k in ("date", "order_number", "pages_pdf", "pages_ocr")},
          "| subject:", d["subject_on_pdf"][:90])
print("A3", json.dumps({k: v for k, v in out["A3"].items() if k != "dynamodb"}, indent=1))
