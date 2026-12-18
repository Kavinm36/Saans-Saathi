"""Deterministic checks on a RAG reply, run after the model and before the user sees anything.

- Every quote must be found word for word in a source file the model was shown (H-3). The match uses
  the same normalisation as the accuracy audit (scripts/audit/audit_common.loose): whitespace, curly
  quotes, dashes, bullets and spacing around "/" and "-". Quotes that are not found are dropped.
- Each kept quote is located in its source: the page that holds it is the citation page (H-1), and the
  schedule stage heading above it is its stage section.
- Quotes from a stage above the one in force go inside the code-added framing "If Stage N is invoked
  (Stage M is in force today):" (C-1, C-2). Explanation sentences that apply them to the stage in force
  are dropped.
- An explanation that calls a discretionary clause ("may consider", "take a decision on") mandatory is
  replaced by a fixed sentence (H-4).
- Internal markers (CHECK:, SOURCES:, [n], excerpt numbers) never reach the user (M-1).
"""
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

ROMAN = ["", "I", "II", "III", "IV"]
PAGE_MARK = re.compile(r"=== PAGE (\d+) ===")
LOOSE_HEADING = re.compile(r"stage ([ivl]{1,3})-'")  # "Stage III – ‘Severe’" after loose()
STRAIGHT = re.compile(r'"([^"]{20,})"')
CURLY = re.compile(r"“([^”]{20,})”")
DISCRETIONARY = re.compile(r"may (also )?consider|take (a|appropriate) decision|may take", re.I)
MANDATORY_EN = re.compile(r"(?<!not )(?<!no )(?<!isn't )\b(mandatory|compulsory|obligatory|required|must|directed|"
                          r"has to|have to)\b", re.I)
MANDATORY_HI = re.compile(r"(आवश्यक|अनिवार्य|ज़रूरी|जरूरी)(?!\s*नहीं)")
STAGE_IN_TEXT = re.compile(r"\b(?:stage|grap)[- ]?(iv|iii|ii|i|[1-4])\b|(?:चरण|स्टेज|ग्रैप|ग्रेप)\s*(IV|III|II|I|[1-4])",
                           re.I)
TODAY_IN_TEXT = re.compile(r"\b(today|currently|now|at present)\b|आज|अभी|वर्तमान", re.I)
ITEM_START = re.compile(r"(?:^|\s)(\d{1,2}\.\s)")  # "1. " opening a numbered schedule item (loose text)
ITEM_NO = re.compile(r"^\(?(\d{1,2}|[ivx]{1,4}|[a-z])[.)]\s+", re.I)  # "1. ", "(iv) ", "a) "
NUMBER = {"i": 1, "ii": 2, "iii": 3, "iv": 4}


def loose(text: str) -> str:
    return loose_case(text).casefold()


def loose_case(text: str) -> str:
    """loose() without case folding: the same characters, so offsets match and quotes keep their case."""
    t = unicodedata.normalize("NFKC", text)
    t = re.sub(r"[‘’`´]", "'", t)
    t = re.sub(r"[“”]", '"', t)
    t = re.sub(r"[–—−]", "-", t)
    t = re.sub(r"[•●▪�]", " ", t)
    t = re.sub(r"\s*/\s*", "/", t)
    t = re.sub(r"\s*-\s*", "-", t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass
class Source:
    """One source file as loose text, with page and stage-section boundaries."""
    file: str
    text: str
    pages: list[tuple[int, int]]      # (start offset, page number), ascending
    headings: list[tuple[int, int]]   # (offset, stage number), ascending
    last: int = 0                     # offset of the last quote located
    display: str = ""                 # text before case folding (same offsets), for quoting a clause head

    @classmethod
    def build(cls, file: str, raw: str) -> "Source":
        parts = PAGE_MARK.split(raw)
        display, pages = "", []
        if parts[0].strip():
            pages.append((0, 1))
            display = loose_case(parts[0]) + " "
        for i in range(1, len(parts), 2):
            pages.append((len(display), int(parts[i])))
            display += loose_case(parts[i + 1]) + " "
        text = display.casefold()
        if len(text) != len(display):  # a character that folds to two: no clause heads for this file
            display = ""
        headings = [(m.start(), NUMBER[m.group(1).replace("l", "i")]) for m in LOOSE_HEADING.finditer(text)
                    if m.group(1).replace("l", "i") in NUMBER]
        return cls(file, text, pages, headings, display=display)

    def head(self, at: int) -> tuple[str, int] | None:
        """The lead-in of the numbered item a quote at `at` belongs to ("1. Construction & Demolition
        activities: (i) Enforce strict restrictions on ... NCR:"), with its offset, when the quote starts
        after it (bullets in between are left out: the lead-in and the quote are two quotations). A quote starting a sub-item "(ii)" gets only the item title up to its first colon."""
        if not self.display or re.match(r"\d{1,2}\.\s", self.text[at:at + 4]):  # the quote opens an item itself
            return None
        floor = max([0, at - 2500] + [off for off, _ in self.headings if off <= at])
        items = list(ITEM_START.finditer(self.text, floor, at))
        if not items:
            return None
        start = items[-1].start(1)
        first = self.text.find(":", start, at)
        if first < 0:
            return None
        sub_item = re.match(r"\s*\((ii|iii|iv|v|vi|b|c|d)\)", self.text[at:at + 8])
        end = first if sub_item else self.text.rfind(":", start, at)  # a bullet keeps the whole lead-in
        return self.display[start:end + 1].strip(), start

    def locate(self, quote: str, after: int = 0) -> tuple[int, int | None] | None:
        """(page, stage section) of the quote, or None when it is not in this file word for word.
        A quote found again after `after` (the previous part of the same quote) is located there."""
        at = self.text.find(loose(quote), after)
        if at < 0 and after:
            at = self.text.find(loose(quote))
        self.last = at
        if at < 0:
            return None
        page = max((p for start, p in self.pages if start <= at), default=1)
        section = max(((off, s) for off, s in self.headings if off <= at), default=(0, None))[1]
        return page, section


LABEL = re.compile(r"\[?\|?\s*(schedule )?section: Stage [IVl]{1,3}\]?\s*", re.I)  # app's excerpt label (H-2)


def strip_markers(text: str) -> str:
    text = LABEL.sub("", text)
    text = re.sub(r"(?im)^\s*CHECK:.*$", "", text)
    text = re.sub(r"(?i)CHECK:[^\n]*", "", text)
    text = re.sub(r"(?is)SOURCES:.*$", "", text)
    text = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", text)
    text = re.sub(r'(?<=[^\s"“])(["”])\d{1,2}\b(?![.)])', r"\1", text)    # "...clause"7 (a closing quote only)
    text = re.sub(r'(?m)^\s*\d{1,2}\s+(?=["“])', "", text)                # a stray "7 " before a quote
    text = re.sub(r",?\s*\(?as (indicated|shown|stated) (by|in) (the )?excerpts?( number)? \d+\)?", "", text,
                  flags=re.I)
    text = re.sub(r"\(?\b(excerpt|अंश)\s*\d+\)?", "", text, flags=re.I)
    return re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", text)).strip()


def split_quotes(reply: str) -> tuple[list[str], str]:
    """Quoted passages (>= 20 chars) and the explanation left when they are removed."""
    pattern = STRAIGHT if STRAIGHT.search(reply) else CURLY
    quotes = [q.strip() for q in pattern.findall(reply)]
    rest = pattern.sub(" ", reply)
    return quotes, re.sub(r"\s+", " ", rest).strip(" :;,-")


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.।!?])\s+", text) if s.strip()]


def stages_named(sentence: str) -> set[int]:
    out = set()
    for m in STAGE_IN_TEXT.finditer(sentence):
        token = (m.group(1) or m.group(2)).lower()
        out.add(NUMBER.get(token) or int(token))
    return out


def framing(stage: int, current: int, lang: str) -> str:
    return (f"यदि चरण {ROMAN[stage]} लागू होता है (आज चरण {ROMAN[current]} लागू है):" if lang == "hi"
            else f"If Stage {ROMAN[stage]} is invoked (Stage {ROMAN[current]} is in force today):")


def discretionary_note(phrase: str, lang: str) -> str:
    # single quotes: the phrase is part of the clause quoted above, not a second quotation
    return (f"यह विवेकाधीन है: आदेश के अनुसार सरकार इस पर निर्णय ले सकती है (‘{phrase}’); यह अनिवार्य नहीं है।"
            if lang == "hi"
            else f"This is discretionary: the order says the government ‘{phrase}’ it; it is not mandatory.")


def find(q: str, sources: dict[str, Source], after: dict[str, int] | None = None
         ) -> tuple[str, int, int | None] | None:
    return next(((name, *loc) for name, src in sources.items() if (loc := src.locate(q, (after or {}).get(name, 0)))),
                None)


def verbatim_parts(q: str, sources: dict[str, Source]) -> list[tuple[str, str, int, int | None]]:
    """The quote if it is verbatim; else its renumbered form without the number; else its runs of verbatim
    sentences (OCR of a table can put the next column's text inside a clause, which the model skips)."""
    if found := find(q, sources):
        return [(q, *found)]
    bare = ITEM_NO.sub("", q)
    if bare != q and len(bare) >= 20 and (found := find(bare, sources)):
        return [(bare, *found)]
    parts, run, at, seen = [], "", None, {}
    for piece in re.split(r"(?<=[A-Za-z)][.;])\s+(?=[A-Z(•])", q):
        longer = f"{run} {piece}".strip()
        if run and (loc := find(longer, sources, seen)):
            run, at = longer, loc
        elif (loc := find(piece, sources, seen)) and len(piece) >= 20:
            if run:
                parts.append((run, *at))
            run, at = piece, loc
            seen[loc[0]] = sources[loc[0]].last  # later parts are searched after this one
        else:
            if run:
                parts.append((run, *at))
            run, at = "", None
    if run:
        parts.append((run, *at))
    return parts


def check(reply: str, sources: dict[str, Source], current: int, asked: int | None, lang: str
          ) -> dict[str, Any] | None:
    """The answer to show and its (file, page) citations, or None if no quote survives."""
    quotes, explanation = split_quotes(strip_markers(reply))
    kept = []
    for q in quotes:
        if "..." in q or "…" in q:
            continue
        for part in verbatim_parts(q, sources):
            src = sources[part[1]]
            at = src.text.find(loose(part[0]))
            lead = src.head(at) if at >= 0 else None
            # q17/q22: a list item is quoted with the clause head it belongs to, unless that head is already quoted
            if lead and not any(loose(lead[0]) in loose(k[0]) or loose(k[0]) in loose(lead[0]) for k in kept):
                page = max((p for start, p in src.pages if start <= lead[1]), default=1)
                kept.append((lead[0], part[1], page, part[3]))
            kept.append(part)  # (quote, file, page, section)
    if not kept:
        return None
    frame_all = bool(asked and asked > current)
    high = [k for k in kept if frame_all or (k[3] or 0) > current]
    low = [k for k in kept if k not in high]
    labelled = len({k[3] for k in low}) > 1  # quotes from several stages: say which stage each is from
    name = "चरण" if lang == "hi" else "Stage"
    parts = [(f"{name} {ROMAN[k[3]]}: " if labelled and k[3] else "") + '"' + k[0] + '"' for k in low]
    if high:
        def stage_of(k):  # a lower-stage clause asked about at a higher stage is framed at the asked stage
            return max(k[3] or 0, asked or 0, current + 1)
        for stage in sorted({stage_of(k) for k in high}):
            parts.append(framing(stage, current, lang) + " " +
                         " ".join('"' + k[0] + '"' for k in high if stage_of(k) == stage))
        # a sentence that ties the conditional clause to today's stage contradicts the framing: drop it
        explanation = " ".join(s for s in sentences(explanation)
                               if not (stages_named(s) & set(range(1, current + 1)) or TODAY_IN_TEXT.search(s)))
    phrase = next((m.group(0) for k in kept if (m := DISCRETIONARY.search(k[0]))), None)
    pattern = MANDATORY_HI if lang == "hi" else MANDATORY_EN
    if phrase and pattern.search(explanation):
        explanation = discretionary_note(phrase, lang)
    answer = "\n\n".join(parts + ([explanation] if explanation else []))
    cites = list(dict.fromkeys((k[1], k[2]) for k in kept))
    return {"answer": answer, "cites": cites, "quotes": [k[0] for k in kept]}
