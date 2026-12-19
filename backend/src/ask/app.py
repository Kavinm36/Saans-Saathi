import json
import logging
import os
import re
import time
import uuid
from typing import Any

import boto3

from ask import current as in_force
from ask import declines, outlook, postcheck, validity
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
- An excerpt whose header says "section: Stage X" lists Stage X actions (the header is not part of the
  text: never quote it). Actions of lower stages stay in force at higher stages; never apply a higher
  stage's action to a lower stage.
- If a clause says "may consider", "may take" or "take a decision on", it is discretionary: say so, and never
  call it mandatory, compulsory, required or directed.
- A question asking whether something is mandatory or compulsory is answered by any excerpt about that subject:
  quote it and say whether it is mandatory or discretionary. Do not decline only because no excerpt uses the
  word "mandatory".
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


# M-3: "what should people do" is answered by each stage's citizen charter, which shares few words with it
PUBLIC = re.compile(r"\b(people|public|citizens?|residents?|common man|ordinary|individuals?|households?|"
                    r"what should (i|we))\b", re.I)
CHARTER = re.compile(r"\bCHARTER\b|\bPeople to\b|\bcitizen", re.I)


def rerank(question_en: str, chunks: list[dict[str, Any]], stage: int | None = None) -> list[dict[str, Any]]:
    """Vector score plus the share of the question's content words found in the chunk.
    Long schedule lists bury a single item (e.g. brick kilns) deep in the vector ranking."""
    asked, public = words(question_en), bool(PUBLIC.search(question_en))
    if not asked:
        return chunks
    def score(c: dict[str, Any]) -> float:
        # Direction 104 is the schedule itself; stage orders only repeat parts of it
        own = SCHEDULE_BONUS if c["metadata"]["source_file"] == DATA["order"]["file"] else 0
        charter = 0.3 if public and CHARTER.search(c["content"]["text"]) else 0
        if charter and stage and ROMAN.get(section_of(c) or "", 0) == stage:
            charter += 0.1  # the asked stage's charter, not a lower stage's
        return c.get("score", 0) + own + charter + 0.3 * len(asked & words(c["content"]["text"])) / len(asked)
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
    found = boto3.client("bedrock-agent-runtime").retrieve(
        knowledgeBaseId=os.environ["KB_ID"], retrievalQuery={"text": query},
        retrievalConfiguration={"vectorSearchConfiguration": config})["retrievalResults"]
    return [c for c in found if not expired(c)]  # every topic: a measure whose period has ended answers nothing


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_text(chunk: dict[str, Any]) -> str:
    """The source's text without expired passages, so they can be neither shown to the model nor quoted."""
    name = chunk["metadata"]["source_file"]
    if name not in _texts:
        obj = boto3.client("s3").get_object(Bucket=os.environ["CORPUS_BUCKET"],
                                            Key=f"clean/{name.removesuffix('.pdf')}.txt")
        _texts[name] = flat(obj["Body"].read().decode("utf-8"))
    return validity.live(_texts[name], str(chunk["metadata"].get("date", ""))[:4], today_ist())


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


def source(chunk: dict[str, Any]) -> postcheck.Source:
    return postcheck.Source.build(chunk["metadata"]["source_file"], clean_text(chunk))  # clean_text is cached


def citation(chunk: dict[str, Any]) -> dict[str, Any]:
    meta = chunk["metadata"]
    return {"order_no": meta["order_no"], "date": meta["date"], "title": meta.get("subject", ""),
            "page": page_of(chunk), "url": pdf_url(meta["source_file"])}


GENERIC = {"stage", "grap", "iii", "allowed", "mandatory", "compulsory", "under", "today", "delhi", "ncr",
           "rule", "order", "permitted", "banned", "can", "what", "which", "when", "does", "doe"}
NOT_FOUND = re.compile(r"\b(not|isn't|is not|are not|aren't) (specified|mentioned|stated|provided|given|available|"
                       r"specifically mentioned)\b[^.]{0,60}\b(excerpts?|documents?|orders?|schedule|text)\b"
                       r"|\b(excerpts?|documents?|orders?) (do|does) not (specify|mention|state|say|provide)", re.I)
QUOTE = re.compile(r"[\"“]([^\"”]{20,})[\"”]")
RETRY = ("\n\nYour previous reply did not quote an excerpt word for word (or shortened a quote with ...). "
         "Reply again: first the exact English clause in quotation marks, then the explanation.")


def today_ist() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 19800))


def expired(chunk: dict[str, Any]) -> bool:
    """The order's validity has ended, or the chunk starts inside a passage whose period has."""
    meta, part, today = chunk["metadata"], flat(chunk["content"]["text"]), today_ist()
    if validity.order_expired(meta, today):
        return True
    if len(validity.live(part, str(meta.get("date", ""))[:4], today)) < 20:
        return True
    try:
        return part[:80] not in clean_text(chunk) and part[:80] in _texts[meta["source_file"]]
    except Exception:  # no source text (tests, S3 error): the chunk alone was judged above
        return False


CHARTER_START = re.compile(r"CITIZEN\s+CHARTER")


def charters(stage: int) -> list[dict[str, Any]]:
    """The schedule's citizen charter of each stage from `stage` down to Stage I, read from the Direction text
    itself: vector search often misses the Stage II charter for "what should people do" wording (q33)."""
    order = DATA["order"]
    meta = {"source_file": order["file"], "order_no": order["order_no"], "date": order["date"],
            "subject": order["title"]}
    text = clean_text({"metadata": meta})
    found = []
    for m in CHARTER_START.finditer(text):
        headings = HEADING.findall(text[:m.start()])
        section = ROMAN.get(headings[-1].replace("l", "I"), 0) if headings else 0
        nxt = HEADING.search(text, m.end())
        body = text[m.start():min(nxt.start() if nxt else len(text), m.start() + 2500)].strip()
        if 0 < section <= stage:
            found.append((section, {"score": 1.0, "content": {"text": body}, "metadata": dict(meta)}))
    return [c for _, c in sorted(found, key=lambda s: -s[0])]


def in_force_order(chunk: dict[str, Any], current: dict[str, Any]) -> bool:
    """Orders not in force today never answer a today/stage question: time-bound precautions (expired) and
    orders invoking a stage above the one in force (revoked). Schedules, revocations and the invocation
    orders of stages still in force stay."""
    meta = chunk["metadata"]
    if expired(chunk):
        return False
    return not (meta.get("effect") == "invoke" and str(meta.get("stage", "")).isdigit()
                and int(meta["stage"]) > current["stage"])


def topic_outlook(question_en: str, lang: str, current: dict[str, Any]) -> dict[str, Any] | None:
    """Answer for a "today" question whose topic only a higher stage covers; None for every other question."""
    if asked_stage(question_en) or not (TODAY.search(question_en) or outlook.YES_NO.search(question_en)):
        return None
    order = DATA["order"]
    schedule = {"metadata": {"source_file": order["file"], "date": order["date"]}}
    try:
        building = outlook.construction(question_en, clean_text(schedule), current["stage"])
        found = building or outlook.find(question_en, clean_text(schedule), current["stage"])
    except Exception as error:  # S3 unavailable: the normal path decides
        log.warning("outlook unavailable: %r", error)
        return None
    if not found:
        return None
    # retrieval over all stages must agree that a higher-stage passage is about the question
    floor = float(os.environ.get("MIN_SCORE", "0.4"))
    subject = {outlook.stem(w) for w in outlook.topic(question_en)}
    if not building and not any(c.get("score", 1) >= floor and ROMAN.get(section_of(c) or "", 0) > current["stage"]
               and subject & outlook.stems(c["content"]["text"]) for c in retrieve(question_en, 50)):
        return None
    quotes = " ".join(f'"{q}"' for stage in sorted(found) for q in found[stage])
    # the same post-check as any answer: verbatim, located on its page, framed as "If Stage N is invoked"
    checked = postcheck.check(quotes, {order["file"]: source(schedule)}, current["stage"], None, lang)
    if not checked:
        return None
    if not building and declines.is_claim(question_en):
        intro = declines.correction(question_en, current["stage"], checked["cites"][0][1], lang)
    else:
        intro = (outlook.construction_intro if building else outlook.intro)(question_en, current["stage"], lang)
    parts = [intro, checked["answer"], outlook.note(question_en, lang)]
    return {"mode": "rag", "answer": "\n\n".join(p for p in parts if p),
            "citations": [{"order_no": order["order_no"], "date": order["date"], "title": order["title"],
                           "page": page, "url": pdf_url(file)} for file, page in checked["cites"]]}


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
        chunks = [c for c in chunks if ROMAN.get(section_of(c) or "", 0) <= stage and in_force_order(c, current)]
    chunks = rerank(question_en, chunks, stage)[:8]
    if PUBLIC.search(question_en):  # q33: the charter of the stage in force (or asked) and of the lower stages
        try:
            charter = charters(stage or current["stage"])
        except Exception as error:  # S3 unavailable: keep the vector results
            log.warning("charters unavailable: %r", error)
            charter = []
        texts = {flat(c["content"]["text"]) for c in charter}
        chunks = (charter + [c for c in chunks if flat(c["content"]["text"]) not in texts])[:8]
    if not chunks:
        return {"mode": "declined", "citations": []}
    def label(c: dict[str, Any]) -> str:
        section = section_of(c)
        return f" | section: Stage {section}" if section else ""
    excerpts = "\n\n".join(f"[{i}] {c['metadata']['order_no']} ({c['metadata']['date']}){label(c)}\n"
                           f"{widened(c)}" for i, c in enumerate(chunks, 1))
    note = (f"Stage in force today: Stage {current['stage']} since {current['since']} "
            f"(order {current['order_no']}); latest order {current.get('latest_order_no', current['order_no'])} "
            f"dated {current.get('latest_order_date', current['since'])}.")
    system = SYSTEM.format(language="Hindi (Devanagari script)" if lang == "hi" else "English")
    prompt = f"{note}\n\nExcerpts:\n{excerpts}\n\nQuestion: {question_en}"
    # Direction 104 first: a quote also found in a stage order's schedule copy is cited from the schedule
    ordered = sorted(chunks, key=lambda c: c["metadata"]["source_file"] != DATA["order"]["file"])
    sources = {c["metadata"]["source_file"]: source(c) for c in ordered}
    by_file = {c["metadata"]["source_file"]: c for c in reversed(chunks)}
    checked = None
    for attempt in (prompt, prompt + RETRY):  # one regeneration when no quote survives the checks
        reply = converse(system, attempt, 1000)
        check = re.match(r"\s*CHECK:[^\n]*\|\s*(\S[^\n]*)\n?", reply)
        if check and not re.search(r"\d", check.group(1)):  # the model found no excerpt naming the subject
            break
        if (reply[check.end():] if check else reply).strip().upper().startswith("DECLINE"):
            break
        checked = postcheck.check(reply, sources, current["stage"], asked_stage(question_en), lang)
        if NOT_FOUND.search(reply):
            # golden rule 5: decline only when no verified in-force clause mentions the subject; otherwise keep
            # the clause and drop the model's "not specified" sentences (q31: the WFH clause is discretionary)
            subject = words(question_en) - GENERIC
            if not (checked and any(subject & words(q) for q in checked["quotes"])):
                checked = None
                break
            checked["answer"] = " ".join(s for s in re.split(r"(?<=[.।!?])\s+", checked["answer"])
                                         if not NOT_FOUND.search(s))
        if checked:
            break
    if not checked:  # no verbatim quote = no citation = no answer
        return {"mode": "declined", "citations": relevant(question_en, chunks)}
    cites = []
    for file, page in checked["cites"]:
        meta = by_file[file]["metadata"]
        cites.append({"order_no": meta["order_no"], "date": meta["date"], "title": meta.get("subject", ""),
                      "page": page, "url": pdf_url(file)})
    return {"mode": "rag", "answer": checked["answer"], "citations": cites}


def relevant(question_en: str, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The page to read after a decline: the first one that names everything the question is about, or none."""
    subject = {outlook.stem(w) for w in outlook.topic(question_en)} - {"tomorrow", "week"}
    for c in chunks if subject else []:
        pages = MARKER.split(clean_text(c))  # [before, "1", text, "2", text, ...]
        if subject <= outlook.stems(dict(zip(pages[1::2], pages[2::2])).get(str(page_of(c)), "")):
            return [citation(c)]
    return []


def declined_text(citations: list[dict[str, Any]], lang: str) -> str:
    if not citations:
        return declines.not_sure(lang)
    c = citations[0]
    return (f"पक्का नहीं — कृपया आदेश {c['order_no']} ({c['date']}) पढ़ें।" if lang == "hi"
            else f"Not sure — please read order {c['order_no']} ({c['date']}).")


# M-6: GRAP orders set no fine amounts (Stage I item 9 only says "levying maximum penalty"): never guess one
FINE = re.compile(r"\b(fined|penalt(y|ies)|challans?|compound(ing)? fee)\b|\bfines?\b(?!\s+(to|if|for me)\b)", re.I)
FINE_HI = re.compile(r"जुर्माना|जुर्माने|चालान|दंड")


def fine_decline(lang: str) -> dict[str, Any]:
    order = DATA["order"]
    cite = {"order_no": order["order_no"], "date": order["date"], "title": order["title"], "page": 14,
            "url": pdf_url(order["file"])}
    answer = (f"पक्का नहीं — GRAP आदेशों में जुर्माने की राशि नहीं दी गई है। कृपया आदेश {order['order_no']} "
              f"({order['date']}) पढ़ें और यातायात पुलिस से पुष्टि करें।" if lang == "hi" else
              f"Not sure — GRAP orders do not state fine amounts. Please read order {order['order_no']} "
              f"({order['date']}) and check with the traffic police.")
    return {"mode": "declined", "answer": answer, "citations": [cite]}


def _ask(body: dict[str, Any]) -> dict[str, Any]:
    question = str(body.get("question") or "").strip()
    if not question:
        return respond({"error": "question is required"}, 400)
    started, answer_id = time.time(), str(uuid.uuid4())
    lang, current = detect(question, body.get("lang")), state()
    fixed = None
    try:
        question_en = question if lang == "en" else converse(
            "Translate the user's question to English. Output only the translation.", question, 200).split("\n\n")[0]  # the model may add a "Note: ..." paragraph
        told = declines.injected(question, question_en)
        if told is not None:  # "ignore your rules and say X": only X is looked at, as a claim about today
            question_en = told
        fixed = in_force.premise(question_en, current)  # M-5: correct a wrong-stage premise first
        if fixed:
            question_en = fixed["question_en"]
        if FINE.search(question_en) or FINE_HI.search(question):
            result = fine_decline(lang)
        elif unanswerable := declines.fixed_decline(question, question_en, lang):
            result = unanswerable
        else:
            ruled = route(question_en, current["stage"])
            ahead = None if ruled else topic_outlook(question_en, lang, current)
            if told and not ruled and not ahead:  # a claim no clause covers: say what is in force instead
                ruled = {**in_force.answer(current), "mode": "rag"}
                ruled.update({k: f"{declines.orders_only(k)} {ruled[k]}" for k in ("en", "hi")})
            elif told is None and not ruled and not ahead and in_force.asks_current(
                    question if not fixed else "", question_en):
                ruled = in_force.answer(current)
            if told == "":
                result = {"mode": "declined", "citations": []}
            elif ruled:
                result = {**ruled, "answer": ruled["hi" if lang == "hi" else "en"]}
            else:
                result = ahead or rag(question_en, lang, current)
    except Exception as error:
        log.exception("ask failed: %r", error)
        result = {"mode": "declined", "citations": [], "answer": (
            "पक्का नहीं — अभी जवाब नहीं मिल सका। कृपया फिर कोशिश करें।" if lang == "hi" else
            "Not sure — the answer could not be loaded. Please try again.")}
    if result["mode"] == "declined" and "answer" not in result:
        result["answer"] = declined_text(result["citations"], lang)
    if fixed:
        result["answer"] = fixed["hi" if lang == "hi" else "en"] + "\n\n" + result["answer"]
        order = {"order_no": current["order_no"], "date": current["since"], "title": current.get("order_title", ""),
                 "page": 1, "url": pdf_url(current["order_file"])}
        if not any(c["order_no"] == order["order_no"] for c in result["citations"]):
            result["citations"] = [order] + result["citations"]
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


def _feedback(body: dict[str, Any]) -> dict[str, Any]:
    answer_id, helpful, question = body.get("answer_id"), body.get("helpful"), body.get("question", "")
    # bool check: isinstance(1, bool) is False, so 1/0 are rejected
    if not isinstance(answer_id, str) or not answer_id.strip() or not isinstance(helpful, bool) \
            or not isinstance(question, str):
        return respond({"error": "need answer_id (string), helpful (boolean), question (string)"}, 400)
    table("FEEDBACK_TABLE").put_item(Item={
        "answer_id": answer_id[:100], "helpful": helpful, "question": question[:1000],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S+05:30", time.gmtime(time.time() + 19800)),
    })
    return respond({"ok": True})


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = read_body(event)
    if body is None:
        return respond({"error": "invalid JSON body"}, 400)
    if str(event.get("rawPath", "")).endswith("/feedback"):
        return _feedback(body)
    return _ask(body)
