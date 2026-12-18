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
