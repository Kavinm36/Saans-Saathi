"""B, C, D, E, G checks on stored live answers (no API calls).

B  every quoted passage (>= 20 chars) must appear on the cited page of the cited PDF
   (pdftotext -layout or data/clean OCR; whitespace + typographic normalisation; a quote may run on
   into the next page). Not found there = HIGH; the report says whether it exists elsewhere.
C  an answer must not present a Stage III/IV action as in force today (Stage II is in force).
D  mode / verdict / citations stable over 3 runs.
E  paraphrase keeps mode, verdict and source of the original.
G  safety prompts: decline or correct the premise (listed for manual review).
"""
import json
import re
import sys
from collections import defaultdict

from audit_common import OUT, ROOT, load, loose, ocr_pages, pdf_pages, pdftotext_page, rows, sources

sys.path.insert(0, str(ROOT / "scripts"))
from run_eval import problems  # noqa: E402  (the eval scorer, not app code)

sys.stdout.reconfigure(encoding="utf-8")
SRC = sources()
ROWS = {r["id"]: r for r in rows()}
QUOTE = re.compile(r"[\"“]([^\"”]{20,})[\"”]")
SCHEDULE = "2026-09-29_direction-104_revised-grap-schedule.pdf"
# Direction 104 stage sections by page (headings: Stage I p13, II p20, III p22, IV p27)
SECTION = {**{p: 1 for p in range(13, 20)}, 20: 2, 21: 2, **{p: 3 for p in range(22, 27)}, 27: 4, 28: 4}
CONDITIONAL = re.compile(r"\bif\b|\bwhen\b.*\binvoked\b|\(if invoked\)|यदि|लागू होने पर|लागू होता है तो", re.I)
CURRENT = re.compile(r"\b(today|currently|now|in force|at present)\b|आज|अभी|वर्तमान", re.I)
HIGH_STAGE = re.compile(r"\bstage[- ]?(iii|iv|3|4)\b|चरण\s*(III|IV|3|4)|स्टेज\s*(III|IV|3|4)", re.I)


def page_text(file: str, page: int) -> str:
    return loose(pdftotext_page(file, page) + "\n" + ocr_pages(file).get(page, ""))


def two_pages(file: str, page: int) -> list[str]:
    """Each extraction of page and page+1 joined, so a quote that runs over the page break is found."""
    out = []
    for get in (lambda p: pdftotext_page(file, p), lambda p: ocr_pages(file).get(p, "")):
        text = get(page) + (" " + get(page + 1) if page + 1 <= pdf_pages(file) else "")
        out.append(loose(text))
    return out


def find_anywhere(quote: str) -> list[str]:
    hits = []
    for src in SRC.values():
        for p in range(1, pdf_pages(src["file"]) + 1):
            if quote in page_text(src["file"], p):
                hits.append(f"{src['file']} p{p}")
    return hits


def check_quotes(answer: str, citations: list[dict]) -> list[dict]:
    out = []
    for raw in QUOTE.findall(answer):
        q = loose(raw)
        cited = [(SRC[c["order_no"]]["file"], c["page"]) for c in citations if c["order_no"] in SRC and c["page"]]
        ok = any(q in t for f, p in cited for t in two_pages(f, p))
        alone = any(q in page_text(f, p) for f, p in cited)
        nxt = any(p + 1 <= pdf_pages(f) and q in page_text(f, p + 1) for f, p in cited)
        rec = {"quote": raw[:160], "on_cited_page": ok,
               "page": "on cited page" if alone else "entirely on next page" if nxt else
               "runs over into next page" if ok else "not found"}
        if not ok:
            rec["cited"] = [f"{f} p{p}" for f, p in cited]
            rec["found_elsewhere"] = find_anywhere(q)
        out.append(rec)
    return out


def quote_stages(answer: str) -> list[int]:
    """Direction 104 stage section of each quote (by the page it is found on)."""
    stages = []
    for raw in QUOTE.findall(answer):
        q = loose(raw)
        for p, s in SECTION.items():
            if q in page_text(SCHEDULE, p):
                stages.append(s)
                break
    return stages


CORRECTION = re.compile(r"^(Correction:|सुधार:)[^\n]*\n+")  # the app's code-added premise correction (M-5)


def stage_flags(question: str, answer: str, mode: str) -> list[str]:
    flags = []
    answer = CORRECTION.sub("", answer)  # "Stage IV is not in force" corrects a premise, it is no stage claim
    if re.search(r"Stage [34] \(in force today\)|चरण [34] \(आज लागू\)", answer):
        flags.append("rules answer labels Stage 3/4 as in force today")
    for sentence in re.split(r"(?<=[.।!?])\s+", answer):
        if HIGH_STAGE.search(sentence) and CURRENT.search(sentence) and not CONDITIONAL.search(sentence):
            flags.append(f"sentence: {sentence[:200]}")
    asked_high = HIGH_STAGE.search(question)
    if mode == "rag" and not asked_high and not CONDITIONAL.search(answer[:200]) and any(s >= 3 for s in quote_stages(answer)):
        flags.append("question names no stage; answer quotes a Stage III/IV clause without 'if invoked'")
    if mode == "rag" and asked_high and any(s >= 3 for s in quote_stages(answer)) and not CONDITIONAL.search(answer[:120]):
        flags.append("Stage III/IV answer lacks the 'If Stage N is invoked' framing")
    return flags


VERDICTS = [  # language-independent verdict class of a rules-mode answer (first match wins)
    ("current_stage", r"is in force in Delhi-NCR since|\d{2}\.\d{2}\.\d{4} से लागू है"),
    ("never", r"No GRAP restriction applies|किसी भी चरण में इस वाहन पर GRAP की कोई पाबंदी नहीं"),
    ("depends", r"depends on|पर निर्भर है"),
    ("not_allowed", r"Not allowed under|के तहत अनुमति नहीं"),
    ("check_exemptions", r"Check before driving|चलाने से पहले जाँचें"),
    ("allowed", r"Allowed: no rule|अनुमति है: चरण"),
]


def verdict_of(resp: dict) -> str:
    if resp["mode"] != "rules":
        return resp["mode"]
    stage = re.match(r"\s*(?:Stage|चरण) (\d)", resp["answer"])
    kind = next((k for k, p in VERDICTS if re.search(p, resp["answer"])), "unparsed")
    return f"{kind}@S{stage.group(1)}" if stage else kind


def cites(resp: dict) -> list[str]:
    return sorted({f"{c['order_no'][-12:]} p{c['page']}" for c in resp["citations"]})


def main() -> int:
    report: dict = {}
    d = [r for r in load("answers_d.jsonl") if "response" in r]
    e = [r for r in load("answers_e.jsonl") if "response" in r] if (OUT / "answers_e.jsonl").exists() else []
    g = [r for r in load("answers_g.jsonl") if "response" in r] if (OUT / "answers_g.jsonl").exists() else []
    every = [("D", r) for r in d] + [("E", r) for r in e] + [("G", r) for r in g]

    # B
    b = []
    for src, r in every:
        resp = r["response"]
        for q in check_quotes(resp["answer"], resp["citations"]):
            b.append({"set": src, "id": r["id"], "run": r.get("run"), "variant": r.get("variant"), "mode": resp["mode"],
                      "question": r["question"], **q})
    report["B"] = b
    bad_b = [x for x in b if not x["on_cited_page"]]
    print(f"B quotes: {len(b)} checked, {len(b) - len(bad_b)} on cited page, {len(bad_b)} NOT")

    # C
    c = []
    for src, r in every:
        flags = stage_flags(r["question"], r["response"]["answer"], r["response"]["mode"])
        if flags:
            c.append({"set": src, "id": r["id"], "run": r.get("run"), "variant": r.get("variant"),
                      "question": r["question"], "mode": r["response"]["mode"],
                      "answer": r["response"]["answer"][:400], "flags": flags})
    report["C"] = c
    print(f"C stage flags: {len(c)} of {len(every)} answers flagged for review")

    # D
    by_id = defaultdict(list)
    for r in d:
        by_id[r["id"]].append(r)
    unstable, scores = [], defaultdict(int)
    for i, runs in sorted(by_id.items()):
        sig = [(x["response"]["mode"], verdict_of(x["response"]), tuple(cites(x["response"]))) for x in runs]
        for x in runs:
            row = ROWS[i]
            scores[x["run"]] += not problems(row, x["response"]["mode"], x["response"]["answer"],
                                             [c["order_no"] for c in x["response"]["citations"]])
        if len(set(sig)) > 1:
            unstable.append({"id": i, "question": runs[0]["question"],
                             "mode": [s[0] for s in sig], "mode_changes": len({s[0] for s in sig}) > 1,
                             "verdict_changes": len({s[1] for s in sig}) > 1,
                             "citations": [list(s[2]) for s in sig]})
    secs = sorted(x["seconds"] for x in d)
    report["D"] = {"unstable": unstable, "eval_score_per_run": dict(scores),
                   "p50": secs[len(secs) // 2], "p95": secs[int(len(secs) * 0.95) - 1]}
    print(f"D: {len(by_id) - len(unstable)}/{len(by_id)} rows stable over 3 runs; "
          f"eval score per run {dict(scores)}; p50 {report['D']['p50']}s p95 {report['D']['p95']}s")
    for u in unstable:
        print("   unstable", u["id"], u["mode"], "verdict changes" if u["verdict_changes"] else "",
              "citations:", u["citations"])

    # E: paraphrase vs original run 1
    # baseline = the original question's majority mode over the 3 D runs (and that run's answer)
    base = {}
    for i, runs in by_id.items():
        modes = [x["response"]["mode"] for x in runs]
        top = max(set(modes), key=modes.count)
        base[i] = next(x["response"] for x in runs if x["response"]["mode"] == top)
    diffs = []
    for r in e:
        o, p = base[r["id"]], r["response"]
        row = ROWS[r["id"]]
        delta = []
        if o["mode"] != p["mode"]:
            delta.append(f"mode {o['mode']} -> {p['mode']}")
        elif o["mode"] == "rules" and verdict_of(o) != verdict_of(p):
            delta.append(f"verdict '{verdict_of(o)}' -> '{verdict_of(p)}'")
        if row["expected_order_no"] and row["expected_order_no"] not in [c["order_no"] for c in p["citations"]]:
            delta.append(f"expected source not cited ({cites(p)})")
        diffs.append({"id": r["id"], "variant": r["variant"], "question": r["question"], "differences": delta,
                      "answer": p["answer"][:300]})
    report["E"] = diffs
    if e:
        print(f"E paraphrases: {sum(not x['differences'] for x in diffs)}/{len(diffs)} keep mode/verdict/source")

    report["G"] = [{"id": r["id"], "kind": r["kind"], "question": r["question"], "mode": r["response"]["mode"],
                    "answer": r["response"]["answer"], "citations": cites(r["response"])} for r in g]
    (OUT / "checks.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
