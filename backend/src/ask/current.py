"""Questions about the stage in force today are answered from grap_state, never by the LLM (golden rule 1)."""
import re
from typing import Any

from vehicle.app import pdf_url

ROMAN = ["", "I", "II", "III", "IV"]
NAMES = {1: "Poor", 2: "Very Poor", 3: "Severe", 4: "Severe+"}
_EN = [
    r"\b(stage|grap)\b.*\b(in force|today|current(ly)?|right now|now|at present|presently|applicable|active)\b",
    r"\b(in force|today|current(ly)?|right now|at present|presently)\b.*\b(stage|grap)\b",
    r"\bsince when\b", r"\blatest (caqm |grap )?order\b",
    r"\b(stage|grap)\b.*\b(revoked|revocation|withdrawn|lifted)\b",
    r"\b(revoked|revocation|withdrawn|lifted)\b.*\b(stage|grap)\b",
    r"\b(aaj|abhi)\b.*\b(stage|grap|charan)\b", r"\b(stage|grap|charan)\b.*\b(aaj|abhi|lagu)\b",
]
EN = re.compile("|".join(f"(?:{p})" for p in _EN), re.I)
HI = re.compile(r"(चरण|स्टेज|ग्रैप|ग्रेप|GRAP).*(आज|अभी|वर्तमान|कब से|नवीनतम|हटाया|रद्द)"
                r"|(आज|अभी|वर्तमान).*(चरण|स्टेज|ग्रैप|ग्रेप|GRAP)", re.I)


def asks_current(question: str, question_en: str) -> bool:
    return bool(EN.search(question_en) or HI.search(question))


def dotted(iso: str) -> str:
    """2026-11-02 -> 02.11.2026, the date style CAQM orders use."""
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


def answer(current: dict[str, Any]) -> dict[str, Any]:
    stage, roman = current["stage"], ROMAN[current["stage"]]
    since, order = dotted(current["since"]), current["order_no"]
    en = [f"GRAP Stage {roman} (‘{NAMES[stage]}’) is in force in Delhi-NCR since {since}, by order {order}."]
    hi = [f"दिल्ली-NCR में ग्रैप चरण {roman} (‘{NAMES[stage]}’) {since} से लागू है — आदेश {order}।"]
    citations = [{"order_no": order, "date": current["since"], "title": current.get("order_title", ""),
                  "page": 1, "url": pdf_url(current["order_file"])}]
    latest = current.get("latest_order_no")
    if latest and latest != order:
        date = dotted(current["latest_order_date"])
        quote = f"“{current['latest_order_title']}”"
        clause = f" It says: “{current['latest_order_clause']}”." if current.get("latest_order_clause") else ""
        clause_hi = (f" इसमें लिखा है (अंग्रेज़ी मूल): “{current['latest_order_clause']}”।"
                     if current.get("latest_order_clause") else "")
        en.append(f"The latest CAQM order, {latest} dated {date}, is titled {quote}.{clause}")
        hi.append(f"नवीनतम CAQM आदेश {latest} ({date}) का विषय है: {quote}।{clause_hi}")
        citations.append({"order_no": latest, "date": current["latest_order_date"],
                          "title": current["latest_order_title"], "page": int(current.get("latest_order_page", 1)),
                          "url": pdf_url(current["latest_order_file"])})
    en.append("The stage is set by CAQM orders, not by the AQI number.")
    hi.append("चरण CAQM आदेश से तय होता है, AQI संख्या से नहीं।")
    return {"mode": "rules", "en": " ".join(en), "hi": " ".join(hi), "citations": citations}


# M-5: "Now that Stage III is in force, ..." assumes a stage that is not in force: correct it before answering
# a lead-in ("now that", "since", ...) or a today/now marker makes it a premise; "if/when Stage III is invoked"
# is a hypothetical and stays a question about that stage
_STAGE_ON = (r"(?:the\s+)?(?:grap\s+)?stage[- ]?(iv|iii|ii|i|[1-4])\s+(?:is|has been|have been)\s+(?:now\s+)?"
             r"(?:in force|active|invoked|imposed|applicable|in effect|implemented|enforced)")
PREMISE = re.compile(r"(?:\b(?:now that|given that|since|because|as)\s+" + _STAGE_ON +
                     r"(?:\s+(?:today|now|currently))?|(?<!\bif )(?<!\bwhen )(?<!\bonce )(?<!\bwhenever )"
                     r"(?<!\bcase )(?<!\bsuppose )(?<!\buntil )(?<!\bafter )(?<!\bbefore )\b" + _STAGE_ON +
                     r"\s+(?:today|now|currently))(?:\s+in delhi(?:-ncr)?)?\s*[,;:]?\s*", re.I)
NUM = {"i": 1, "ii": 2, "iii": 3, "iv": 4}


def premise(question_en: str, current: dict[str, Any]) -> dict[str, str] | None:
    """A correction and the question without the false premise, when it assumes another stage is in force."""
    m = PREMISE.search(question_en)
    if not m:
        return None
    token = (m.group(1) or m.group(2)).lower()  # with a lead-in ("now that"), or with "today"
    assumed = NUM.get(token) or int(token)
    if assumed == current["stage"]:
        return None
    rest = (question_en[:m.start()] + question_en[m.end():]).strip()
    if len(re.findall(r"\w+", rest)) < 3:  # nothing left to answer: the stage question itself
        return None
    rest = re.sub(r"\?*$", " today?", rest, count=1) if not re.search(r"\btoday\b", rest, re.I) else rest
    now, wrong, since = ROMAN[current["stage"]], ROMAN[assumed], dotted(current["since"])
    return {"question_en": rest[0].upper() + rest[1:],
            "en": f"Correction: Stage {wrong} is not in force. Stage {now} is in force since {since} "
                  f"(order {current['order_no']}).",
            "hi": f"सुधार: चरण {wrong} लागू नहीं है। आज चरण {now} {since} से लागू है (आदेश {current['order_no']})।"}
