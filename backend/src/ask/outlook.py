"""Topic outlook: "are schools online today?" when no stage in force has a clause on the topic but a higher stage does.

Deterministic. The topic is what is left of the question without its status words; it is matched against the
numbered items of Direction 104. The LLM never decides that something is not in force.
"""
import re

HEADING = re.compile(r"Stage ([IVl]{1,3}) [–-] ‘")  # OCR sometimes reads I as l
STAGES = {"I": 1, "II": 2, "III": 3, "IV": 4}
ROMAN = ["", "I", "II", "III", "IV"]
ITEM = re.compile(r"(?<!\S)(\d{1,2})\.\s")
PAGE = re.compile(r"=== PAGE \d+ ===")
CHARTER = re.compile(r"CITIZEN\s+CHARTER")
# an entry of the table's second column ("- NCR State Governments."), which the PDF text mixes into the clause
AGENCY = re.compile(r"(?<!\S)- (?=[A-Z])(?!NCR\b(?! State))[^.]*(?:\.(?=\s[a-z])[^.]*)*\.(?=\s|$)")
# vehicles belong to the rules engine (golden rule 3); construction has dust rules in force from Stage I
NOT_HERE = re.compile(r"\bplying of\b|Goods\s+Vehicles|C&D|construction", re.I)
# "Are schools online?" asks about now; "... under GRAP?" asks about the rules in general
YES_NO = re.compile(r"^\W*(is|are|am|do|does|can|may|should|has|have)\b(?!.*\bgrap\b)", re.I)

# what a status question says about its topic, plus places the schedule covers: none of it names the topic
STATUS = set("""a an and any are am as at because since so why right be been being by can could do does doing for from going has have how i if in
into is it its me my now of off on or our should still than that the their them there these they this to under until us
was we were what when where whether which who will with would you your
today currently current presently right moment force effect effective active applicable imposed
allow allowed allowing permitted permission permit banned ban prohibited restricted restriction restrictions
mandatory compulsory required necessary work works open opened closed close closure closing shut shutdown holiday suspended stopped stop
online offline hybrid mode physical physically remote virtual running run operate operating operational function functioning
working carry carried out done start started resume resumed conduct conducted conducting held happening take taking place continue
rule rules order orders action actions measure measures stage stages grap caqm
primary private government govt all people
delhi ncr gurugram gurgaon faridabad ghaziabad noida greater sonipat gautam budh buddha nagar area areas city region""".split())
HINDI = {"school": "स्कूलों", "college": "कॉलेजों", "stone crush": "स्टोन क्रशरों", "mining": "खनन", "class": "कक्षाओं"}
SCHOOL_EN = "Local authorities (e.g. Delhi Directorate of Education) may issue their own notices."
SCHOOL_HI = "स्थानीय प्राधिकरण (जैसे दिल्ली शिक्षा निदेशालय) अपनी अलग सूचना जारी कर सकते हैं।"


def stem(word: str) -> str:
    word = word.lower()
    if word.endswith("sses"):
        word = word[:-2]
    elif word.endswith("ies"):
        word = word[:-3] + "y"
    elif word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return re.sub(r"(?<=\w{4})(ing|er)$", "", word)  # crushers, crushing


def stems(text: str) -> set[str]:
    return {stem(w) for w in re.findall(r"[A-Za-z]+", text)}


def topic(question_en: str) -> list[str]:
    """The question's words that name its subject, in order: "Are stone crushers allowed today?" -> stone, crushers."""
    return [w for w in re.findall(r"[A-Za-z]+", question_en.lower()) if w not in STATUS]


def sections(text: str) -> dict[int, str]:
    """Stage -> its section of the schedule (text with whitespace already flattened)."""
    marks = [(m.start(), STAGES[m.group(1).replace("l", "I")]) for m in HEADING.finditer(text)
             if m.group(1).replace("l", "I") in STAGES]
    out: dict[int, str] = {}
    for (start, stage), (end, _) in zip(marks, marks[1:] + [(len(text), 0)]):
        out[stage] = out.get(stage, "") + " " + text[start:end]
    return out


def items(section: str) -> list[str]:
    """The section's numbered items; a number that does not go up is text, not a new item."""
    charter = CHARTER.search(section)
    body = section[:charter.start()] if charter else section
    starts, last = [], 0
    for m in ITEM.finditer(body):
        if int(m.group(1)) > last:
            starts.append(m.start())
            last = int(m.group(1))
    return [body[a:b].strip() for a, b in zip(starts, starts[1:] + [len(body)])]


def clause(item: str) -> list[str]:
    """The item word for word, without the agency column: one passage per uninterrupted stretch of text."""
    # agencies go first: a page break ends an entry ("... Governments. === PAGE 28 === above in a ...")
    parts = [re.sub(r"\s+", " ", PAGE.sub(" ", part)).strip() for part in AGENCY.split(item)]
    return [part for part in parts if len(part) >= 20]


def find(question_en: str, text: str, current: int) -> dict[int, list[str]]:
    """Higher stage -> the passages on the question's topic. Empty when a stage in force covers the topic."""
    wanted = {stem(w) for w in topic(question_en)}
    if not wanted:
        return {}
    by_stage = sections(text)
    for stage in range(1, current + 1):
        section = by_stage.get(stage, "")
        charter = CHARTER.search(section)
        if any(wanted <= stems(part) for part in items(section) + ([section[charter.start():]] if charter else [])):
            return {}
    found: dict[int, list[str]] = {}
    for stage in range(current + 1, 5):
        for item in items(by_stage.get(stage, "")):
            passages = clause(item)
            if not wanted <= stems(" ".join(passages)):
                continue
            if NOT_HERE.search(item):
                return {}
            found.setdefault(stage, []).extend(passages)
    return found


# "Is construction allowed?": dust rules are in force from Stage I, the ban list comes with Stage III
BUILD = re.compile(r"\b(construction|demolition|construct|demolish|build|c&d)\b", re.I)
BUILD_WORDS = {stem(w) for w in """construction demolition construct demolish build building c d activity site project
house home outdoor civil dust""".split()}


def construction(question_en: str, text: str, current: int) -> dict[int, list[str]]:
    """Stage I items 1-2 (in force) and Stage III item 1 with its exempted projects, word for word."""
    if current >= 3 or not BUILD.search(question_en) or not {stem(w) for w in topic(question_en)} <= BUILD_WORDS:
        return {}
    by_stage = sections(text)
    now, later = items(by_stage.get(1, ""))[:2], items(by_stage.get(3, ""))[:1]
    if len(now) < 2 or not later or not all(re.search("C&D", item) for item in now + later):
        return {}
    return {1: [p for item in now for p in clause(item)], 3: clause(later[0])}


def construction_intro(_question: str, current: int, lang: str) -> str:
    if lang == "hi":
        return (f"आज (चरण {ROMAN[current]}) निर्माण कार्य की अनुमति है, पर धूल रोकने के नियम मानने होंगे और 500 वर्ग मीटर या बड़े "
                "प्लॉट का वेब पोर्टल पर पंजीकरण ज़रूरी है। यदि चरण III लागू होता है, तो यह बदल जाएगा।")
    return (f"Construction is allowed today (Stage {ROMAN[current]}), subject to dust control rules; plots of 500 sqm or "
            "more must be registered on the web portal. This changes if Stage III is invoked.")


def intro(question_en: str, current: int, lang: str) -> str:
    words = topic(question_en)
    name = " ".join(dict.fromkeys(words))
    if lang != "hi":
        return f"No GRAP action on {name} is in force at Stage {ROMAN[current]} today."
    name = HINDI.get(" ".join(dict.fromkeys(stem(w) for w in words)), f"‘{name}’")
    return f"आज चरण {ROMAN[current]} में {name} पर GRAP की कोई कार्रवाई लागू नहीं है।"


def note(question_en: str, lang: str) -> str:
    if "school" not in stems(question_en):
        return ""
    return SCHOOL_HI if lang == "hi" else SCHOOL_EN
