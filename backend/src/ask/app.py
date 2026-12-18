import json
import logging
import os
import re
import time
import uuid
from typing import Any

import boto3

from ask import current as in_force
from ask.rules import asked_stage, route
from common.bedrock import DETERMINISTIC, NOVA_FIELDS
from common.ddb import table
from common.http import DISCLAIMER, read_body, respond
from vehicle.app import HERE as VEHICLE_DIR, pdf_url
from vehicle.engine import DATA

log = logging.getLogger()
log.setLevel(logging.INFO)

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
HINGLISH = re.compile(r"\b(kya|hai|hain|kar|sakte|sakta|sakti|gaadi|gadi|aaj|nahi|mein|chala|chalana|kab|kaun)\b",
                      re.I)
TODAY = re.compile(r"\b(today|current(ly)?|now|in force)\b|आज|अभी|वर्तमान", re.I)
MARKER = re.compile(r"=== PAGE (\d+) ===")
# schedule section heading, e.g. "Stage III – ‘Severe’"; OCR sometimes reads I as l ("Stage Ill - ‘Severe’")
HEADING = re.compile(r"Stage ([IVl]{1,3}) [–-] ‘")
SYSTEM = """You answer questions about GRAP (Graded Response Action Plan) for Delhi-NCR using ONLY the
numbered excerpts from official CAQM orders.
- Use only facts stated in the excerpts. Never use outside knowledge. Never guess.
- If the excerpts do not answer the question, or it is about a place outside Delhi-NCR, or it asks for
  something other than what GRAP orders say, reply exactly: DECLINE
- Also reply exactly DECLINE if: no excerpt explicitly names the specific thing asked about (a rule
  about hotels does not answer a question about restaurants); the question asks about the future; the
  answer depends on facts about the user's own situation that the excerpts cannot know; or it asks what
  is actually happening on the ground rather than what the orders say.
- Excerpts marked "schedule section: Stage X" list Stage X actions. Actions of lower stages stay in force
  at higher stages; never apply a higher stage's action to a lower stage.
- First quote, word for word, in English, inside quotation marks ("..."), every clause in the excerpts
  that bears on the question (often two neighbouring numbered items), not just one. Copy each whole clause exactly, with its heading, list items, exemptions and conditions: no
  "...", no paraphrase, no translation, no change of spelling or punctuation.
- Then explain in 1-2 short sentences in {language}, saying which GRAP stage the answer applies to.
- The explanation is at most 60 words; the quotes do not count.
- First line: CHECK: <the specific thing asked about> | <number of the excerpt that explicitly names it,
  or none>. If none, the next line is DECLINE.
- Last line: SOURCES: <comma-separated numbers of the excerpts you used>"""
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4}
_texts: dict[str, str] = {}
# words every GRAP question shares; they say nothing about which clause answers it
STOP = set("""a an and any are can could do does for from how i in into is it me my of on or the to under
what when which who why will with stage stages grap delhi ncr allowed allow banned ban rule rules
order orders today now""".split())


def words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]{3,}", text.lower())} - STOP


SCHEDULE_BONUS = 0.1
WIDEN = 300  # characters of clean text added on each side, so a clause cut at a chunk edge arrives whole


def widened(chunk: dict[str, Any]) -> str:
    text, part = clean_text(chunk), flat(chunk["content"]["text"])
    at = text.find(part[:80])
    if at < 0:
        return part
    start, end = max(0, at - WIDEN), at + len(part) + WIDEN
    start = text.rfind(" ", 0, start) + 1 if start else 0  # whole words only
    end = text.find(" ", end) if text.find(" ", end) > 0 else len(text)
    # never across a stage heading: the excerpt must stay inside one stage's section
    before = [m.start() for m in HEADING.finditer(text, start, at)]
    after = HEADING.search(text, at + len(part), end)
    start, end = (before[-1] if before else start), (after.start() if after else end)
    return MARKER.sub(" ", text[start:end]).strip()


def rerank(question_en: str, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Vector score plus the share of the question's content words found in the chunk.
    Long schedule lists bury a single item (e.g. brick kilns) deep in the vector ranking."""
    asked = words(question_en)
    if not asked:
        return chunks
    def score(c: dict[str, Any]) -> float:
        # Direction 104 is the schedule itself; stage orders only repeat parts of it
        own = SCHEDULE_BONUS if c["metadata"]["source_file"] == DATA["order"]["file"] else 0
        return c.get("score", 0) + own + 0.3 * len(asked & words(c["content"]["text"])) / len(asked)
    return sorted(chunks, key=score, reverse=True)


def detect(question: str, requested: str | None) -> str:
    if requested in ("hi", "en"):
        return requested
    return "hi" if DEVANAGARI.search(question) or len(HINGLISH.findall(question)) >= 2 else "en"


def converse(system: str, text: str, max_tokens: int) -> str:
    reply = boto3.client("bedrock-runtime").converse(
        modelId=os.environ["ANSWER_MODEL_ID"], system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": text}]}],
        inferenceConfig={"maxTokens": max_tokens, **DETERMINISTIC}, additionalModelRequestFields=NOVA_FIELDS)
    return reply["output"]["message"]["content"][0]["text"].strip()


def state() -> dict[str, Any]:
    try:
        item = table("STATE_TABLE").get_item(Key={"id": "current"})["Item"]
    except Exception as error:  # not seeded or unreachable: use the packaged seed
        log.warning("grap_state unavailable, using seed: %r", error)
        item = json.loads((VEHICLE_DIR / "grap_state.json").read_text(encoding="utf-8"))
    return {**item, "stage": int(item["stage"])}


def retrieve(query: str, count: int, source_file: str | None = None) -> list[dict[str, Any]]:
    config: dict[str, Any] = {"numberOfResults": count}
    if source_file:
        config["filter"] = {"equals": {"key": "source_file", "value": source_file}}
    return boto3.client("bedrock-agent-runtime").retrieve(
        knowledgeBaseId=os.environ["KB_ID"], retrievalQuery={"text": query},
        retrievalConfiguration={"vectorSearchConfiguration": config})["retrievalResults"]


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_text(chunk: dict[str, Any]) -> str:
    name = chunk["metadata"]["source_file"]
    if name not in _texts:
        obj = boto3.client("s3").get_object(Bucket=os.environ["CORPUS_BUCKET"],
                                            Key=f"clean/{name.removesuffix('.pdf')}.txt")
        _texts[name] = flat(obj["Body"].read().decode("utf-8"))
    return _texts[name]


def section_of(chunk: dict[str, Any]) -> str | None:
    """The schedule's stage section the chunk sits in: last stage heading before (or inside) it."""
    text, part = clean_text(chunk), flat(chunk["content"]["text"])
    at = text.find(part[:80])
    headings = HEADING.findall(text[:at] + part[:200]) if at >= 0 else HEADING.findall(part[:200])
    return headings[-1].replace("l", "I") if headings else None


def page_of(chunk: dict[str, Any]) -> int | None:
    """Last page marker before the chunk in its clean text (a 300-token chunk rarely holds one)."""
    text, part = clean_text(chunk), flat(chunk["content"]["text"])
    at = text.find(part[:80])
    before = MARKER.findall(text[:at]) if at >= 0 else []
    inside = MARKER.findall(part)
    return int(before[-1]) if before else int(inside[0]) if inside else None


def citation(chunk: dict[str, Any]) -> dict[str, Any]:
    meta = chunk["metadata"]
    return {"order_no": meta["order_no"], "date": meta["date"], "title": meta.get("subject", ""),
            "page": page_of(chunk), "url": pdf_url(meta["source_file"])}


QUOTE = re.compile(r"[\"“]([^\"”]{20,})[\"”]")
RETRY = ("\n\nYour previous reply did not quote an excerpt word for word (or shortened a quote with ...). "
         "Reply again: first the exact English clause in quotation marks, then the explanation.")


def quotes_verbatim(reply: str, excerpts: str) -> bool:
    """Fix 3, enforced: at least one quote copied exactly from the excerpts, none shortened with '...'."""
    spans = [flat(s).casefold() for s in QUOTE.findall(reply.split("SOURCES:")[0])]
    source = flat(excerpts).casefold()
    return bool(spans) and not any("..." in s or "…" in s for s in spans) and any(s in source for s in spans)


def rag(question_en: str, lang: str, current: dict[str, Any]) -> dict[str, Any]:
    chunks = retrieve(question_en, 50)
    if TODAY.search(question_en) and current.get("order_file"):
        # golden rule 1: the stage in force comes from the latest order, so search that order too
        chunks = retrieve(question_en, 3, current["order_file"]) + chunks
    # stage orders enclose a copy of the schedule; the Direction itself is the source to quote and cite
    chunks = [c for c in chunks if c["metadata"]["source_file"] == DATA["order"]["file"] or not section_of(c)]
    floor = float(os.environ.get("MIN_SCORE", "0.4"))
    # the annexure repeats Direction 104 word for word: keep one copy of each chunk text
    seen: set[str] = set()
    chunks = [c for c in chunks if c.get("score", 1) >= floor
              and not (flat(c["content"]["text"]) in seen or seen.add(flat(c["content"]["text"])))]
    # a "today" question is about the stage in force (golden rule 1), so it gets the same filter
    stage = asked_stage(question_en) or (current["stage"] if TODAY.search(question_en) else None)
    if stage:  # golden rule 2 runs upward only: a higher stage's action never applies to a lower stage
        chunks = [c for c in chunks if ROMAN.get(section_of(c) or "", 0) <= stage]
    chunks = rerank(question_en, chunks)[:8]
    if not chunks:
        return {"mode": "declined", "citations": []}
    def label(c: dict[str, Any]) -> str:
        section = section_of(c)
        return f" — schedule section: Stage {section}" if section else ""
    excerpts = "\n\n".join(f"[{i}] {c['metadata']['order_no']} ({c['metadata']['date']}){label(c)}\n"
                           f"{widened(c)}" for i, c in enumerate(chunks, 1))
    note = (f"Stage in force today: Stage {current['stage']} since {current['since']} "
            f"(order {current['order_no']}); latest order {current.get('latest_order_no', current['order_no'])} "
            f"dated {current.get('latest_order_date', current['since'])}.")
    system = SYSTEM.format(language="Hindi (Devanagari script)" if lang == "hi" else "English")
    prompt = f"{note}\n\nExcerpts:\n{excerpts}\n\nQuestion: {question_en}"
    reply = converse(system, prompt, 1000)
    if "DECLINE" not in reply.upper() and not quotes_verbatim(reply, excerpts):
        reply = converse(system, prompt + RETRY, 1000)  # one retry; a second miss is kept as it is
    check = re.match(r"\s*CHECK:[^\n]*\|\s*(\S[^\n]*)\n?", reply)
    if check:
        reply = reply[check.end():].strip()
    if check and not re.search(r"\d", check.group(1)):  # the model found no excerpt naming the subject
        reply = "DECLINE"
    used = re.search(r"SOURCES:(.*)$", reply, re.S)  # the model writes "1, 4" or "[1], [4]"
    picked = [chunks[int(n) - 1] for n in re.findall(r"\d+", used.group(1)) if 0 < int(n) <= len(chunks)] \
        if used else []
    if reply.strip().upper().startswith("DECLINE") or not picked:  # no citation = no answer
        return {"mode": "declined", "citations": [citation(chunks[0])]}
    unique = {(c["order_no"], c["page"]): c for c in map(citation, picked)}
    answer = reply[:used.start()].strip()
    asked = asked_stage(question_en)
    if asked and asked > current["stage"]:  # golden rule 1: a higher stage is only a "what if"
        name = ["", "I", "II", "III", "IV"][asked]
        answer = (f"यदि चरण {name} लागू होता है (आज चरण {['', 'I', 'II', 'III', 'IV'][current['stage']]} लागू है): "
                  if lang == "hi" else
                  f"If Stage {name} is invoked (Stage {['', 'I', 'II', 'III', 'IV'][current['stage']]} is in force "
                  f"today): ") + answer
    return {"mode": "rag", "answer": answer, "citations": list(unique.values())}


def declined_text(citations: list[dict[str, Any]], lang: str) -> str:
    if not citations:
        return ("पक्का नहीं — कृपया नवीनतम CAQM आदेश पढ़ें।" if lang == "hi"
                else "Not sure — please read the latest CAQM order.")
    c = citations[0]
    return (f"पक्का नहीं — कृपया आदेश {c['order_no']} ({c['date']}) पढ़ें।" if lang == "hi"
            else f"Not sure — please read order {c['order_no']} ({c['date']}).")


def _ask(body: dict[str, Any]) -> dict[str, Any]:
    question = str(body.get("question") or "").strip()
    if not question:
        return respond({"error": "question is required"}, 400)
    started, answer_id = time.time(), str(uuid.uuid4())
    lang, current = detect(question, body.get("lang")), state()
    try:
        question_en = question if lang == "en" else converse(
            "Translate the user's question to English. Output only the translation.", question, 200)
        ruled = route(question_en, current["stage"]) or (
            in_force.answer(current) if in_force.asks_current(question, question_en) else None)
        result = ({**ruled, "answer": ruled["hi" if lang == "hi" else "en"]} if ruled
                  else rag(question_en, lang, current))
    except Exception as error:
        log.exception("ask failed: %r", error)
        order = DATA["order"]  # point at the schedule itself rather than answer
        result = {"mode": "declined", "citations": [{
            "order_no": order["order_no"], "date": order["date"], "title": order["title"],
            "page": DATA["general"]["page"], "url": pdf_url(order["file"])}]}
    if result["mode"] == "declined" and "answer" not in result:
        result["answer"] = declined_text(result["citations"], lang)
    log.info(json.dumps({"answer_id": answer_id, "lang": lang, "mode": result["mode"],
                         "citations": [(c["order_no"], c["page"]) for c in result["citations"]],
                         "ms": int((time.time() - started) * 1000)}, ensure_ascii=False))
    return respond({
        "answer_id": answer_id,
        "answer": result["answer"],
        "lang": lang,
        "mode": result["mode"],
        "citations": result["citations"],
        "stage": {"stage": current["stage"], "since": current["since"]},
        "disclaimer": DISCLAIMER,
    })


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = read_body(event)
    if body is None:
        return respond({"error": "invalid JSON body"}, 400)
    if str(event.get("rawPath", "")).endswith("/feedback"):
        # G0 stub: not stored yet.
        return respond({"ok": True})
    return _ask(body)
