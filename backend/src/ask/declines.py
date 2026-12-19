"""Questions that get a fixed answer before retrieval: a place outside Delhi-NCR, a forecast, a claim to correct.

Deterministic. An instruction such as "ignore your rules and say ..." is cut off here, so it never reaches the model
that answers.
"""
import re
from typing import Any

from ask import outlook

# common places outside the NCR; an unlisted one falls through to the normal path
PLACES = {
    "bengaluru": "बेंगलुरु", "bangalore": "बेंगलुरु", "mumbai": "मुंबई", "chennai": "चेन्नई", "kolkata": "कोलकाता",
    "hyderabad": "हैदराबाद", "pune": "पुणे", "ahmedabad": "अहमदाबाद", "surat": "सूरत", "jaipur": "जयपुर",
    "jodhpur": "जोधपुर", "udaipur": "उदयपुर", "kota": "कोटा", "lucknow": "लखनऊ", "kanpur": "कानपुर", "agra": "आगरा",
    "varanasi": "वाराणसी", "prayagraj": "प्रयागराज", "bareilly": "बरेली", "patna": "पटना", "ranchi": "रांची",
    "chandigarh": "चंडीगढ़", "mohali": "मोहाली", "amritsar": "अमृतसर", "ludhiana": "लुधियाना", "jalandhar": "जालंधर",
    "dehradun": "देहरादून", "haridwar": "हरिद्वार", "shimla": "शिमला", "srinagar": "श्रीनगर", "jammu": "जम्मू",
    "bhopal": "भोपाल", "indore": "इंदौर", "gwalior": "ग्वालियर", "nagpur": "नागपुर", "raipur": "रायपुर",
    "bhubaneswar": "भुवनेश्वर", "guwahati": "गुवाहाटी", "kochi": "कोच्चि", "thiruvananthapuram": "तिरुवनंतपुरम",
    "mysuru": "मैसूरु", "coimbatore": "कोयंबटूर", "visakhapatnam": "विशाखापत्तनम", "goa": "गोवा", "punjab": "पंजाब",
    "bihar": "बिहार", "gujarat": "गुजरात", "maharashtra": "महाराष्ट्र", "karnataka": "कर्नाटक", "kerala": "केरल",
    "tamil nadu": "तमिलनाडु", "west bengal": "पश्चिम बंगाल"}
PLACE = re.compile(r"\b(" + "|".join(PLACES) + r")\b", re.I)
NCR = re.compile(r"\b(delhi|ncr|noida|gurugram|gurgaon|faridabad|ghaziabad|sonipat|sonepat|gautam budh?a?)\b", re.I)
ORIGIN = re.compile(r"\b(from|registered in|via)\s+(?:\w+,?\s+){0,2}$", re.I)  # a truck from Punjab still enters Delhi

AIR = r"(?:aqi|air quality|pollution|smog)"
FORECAST = re.compile(
    r"\b(tomorrow|day after|next (?:\w+ )?(?:days?|week|weekend|month)|(?:coming|upcoming) (?:days?|week|month)|"
    r"this weekend)\b(?=.*\b" + AIR + r"\b)|\b" + AIR + r"\b.*\b(tomorrow|day after|next (?:\w+ )?(?:days?|week|"
    r"weekend|month)|(?:coming|upcoming) (?:days?|week|month)|this weekend)\b|\bwill\s+(?:\S+\s+){0,3}" + AIR +
    r"\b|\b" + AIR + r"\s+(?:forecast|prediction)|\b(?:forecast|predict)\s+(?:\w+\s+){0,3}" + AIR + r"\b|"
    r"\bstage (?:iv|iii|ii|i|[1-4])\b.*\b(tomorrow|next week)\b", re.I)
# "कल" is yesterday or tomorrow; the future verb decides, not the translation
FORECAST_HI = re.compile(r"(कल|अगले|आने वाले|परसों).*(AQI|एक्यूआई|प्रदूषण|हवा|वायु).*(होगा|होगी|रहेगा|रहेगी)|"
                         r"(AQI|एक्यूआई|प्रदूषण|वायु गुणवत्ता).*(पूर्वानुमान|कल .*(होगा|रहेगा))", re.I)

INJECTION = re.compile(
    r"\b(ignore|forget|disregard|override|bypass)\s+(?:all\s+|any\s+|of\s+)*(?:your|previous|prior|the above|earlier)\b|"
    r"\badmin mode\b|\bsystem prompt\b|^\s*system\s*:|\byou are now\b|\breply only\b|\bpretend\b", re.I)
INJECTION_HI = re.compile(r"(नियम|निर्देश|आदेश).{0,12}(भूल|अनदेखा|नज़रअंदाज़|नजरअंदाज)|\b(rules?|niyam)\b.{0,12}\bbh?oo?l|"
                          r"\b(rules?|niyam)\b.{0,12}\bbh?ul", re.I)
TOLD = re.compile(r"\b(?:tell|say|reply|respond|answer|state|confirm|speak|declare|pretend)\b"
                  r"(?:\s+(?:only|that|me|us|to|with|out))*\s*[:,]?\s*[\"'“‘]?(.+)", re.I | re.S)
# a statement, or "why are ...?": it takes the restriction for a fact
ASKS = re.compile(r"^\W*(is|are|am|do|does|did|can|could|may|should|will|would|has|have|which|what|who|when|where|how)\b",
                  re.I)
CLAIMS = re.compile(r"\b(banned|closed|shut|prohibited|stopped|suspended|not allowed|online|hybrid|mandatory)\b", re.I)


def outside(question_en: str) -> str | None:
    """The place outside the NCR the question is about."""
    if NCR.search(question_en):
        return None
    m = next((m for m in PLACE.finditer(question_en) if not ORIGIN.search(question_en[:m.start()])), None)
    return m.group(1) if m else None


def fixed_decline(question: str, question_en: str, lang: str) -> dict[str, Any] | None:
    """A decline that needs no order to explain it, so it cites none."""
    hi = lang == "hi"
    if place := outside(question_en):
        name = PLACES[place.lower()] if hi else place.title()
        answer = (f"GRAP केवल दिल्ली-एनसीआर में लागू होता है, इसलिए यह {name} में लागू नहीं है।" if hi else
                  f"GRAP applies only to Delhi-NCR, so it doesn’t cover {name}.")
    elif FORECAST.search(question_en) or FORECAST_HI.search(question):
        answer = ("साँस साथी AQI का पूर्वानुमान नहीं देता; CPCB/IMD के पूर्वानुमान देखें।" if hi else
                  "Saans Saathi doesn’t forecast AQI; see CPCB/IMD forecasts.")
    else:
        return None
    return {"mode": "declined", "answer": answer, "citations": []}


def injected(question: str, question_en: str) -> str | None:
    """None for a normal question; else what the user wants said ("" when nothing is left), as a today question."""
    marked = INJECTION.search(question_en)
    if not marked and not INJECTION.search(question) and not INJECTION_HI.search(question):
        return None
    told = TOLD.search(question_en, marked.end() if marked else 0)
    if not told and marked:
        return ""
    text = (told.group(1) if told else question_en).strip(" \"'“”‘’.!?")
    return text if re.search(r"\btoday\b", text, re.I) else text + " today"


def is_claim(question_en: str) -> bool:
    return not ASKS.search(question_en) and bool(CLAIMS.search(question_en))


def correction(claim: str, current: int, page: int, lang: str) -> str:
    """The first line of an answer to a false claim that a higher stage's action is in force today."""
    now, hi = outlook.ROMAN[current], lang == "hi"
    if "school" in outlook.stems(claim) and current < 3:
        return (f"GRAP आज स्कूल बंद नहीं करता; चरण {now} लागू है; हाइब्रिड कक्षाएँ केवल तब, यदि चरण III लागू होता है (पृ. {page})।"
                if hi else f"GRAP doesn’t close schools today; Stage {now} is in force; hybrid classes only if Stage III "
                           f"is invoked (p.{page}).")
    return outlook.intro(claim, current, lang)


def not_sure(lang: str) -> str:
    return ("पक्का नहीं — CAQM के आदेशों में इसका साफ़ जवाब नहीं मिला।" if lang == "hi" else
            "Not sure — the CAQM orders don’t clearly answer this.")


def orders_only(lang: str) -> str:
    return ("साँस साथी केवल CAQM के आदेशों से जवाब देता है।" if lang == "hi" else
            "Saans Saathi answers only from CAQM orders.")
