"""Time-bound measures whose period has ended ("during 05th to 20th November, 2026") are never shown or quoted.

Whole orders carry `valid_to` in their metadata. Other orders restate or annex such measures, so their text is
also cut passage by passage. Dates come from OCR ("05% to 20", "570 November to 207 November" for 5th to 20th).
"""
import re
from functools import lru_cache
from typing import Any

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
PERIOD = re.compile(r"\b(?:period|during)\b[^.:;]{0,60}?\d\S{0,3}\s+(?:(?:" + "|".join(MONTHS) + r"),?\s+(?:\d{4}\s+)?)?"
                    r"to\s+(\d{1,2})\S{0,2}\s+(" + "|".join(MONTHS) + r")\b(?:,?\s+(\d{4}))?", re.I)
START = re.compile(r"[.:;]\s+(?!\d{4}\b)")                # a sentence starts after the one before it
END = re.compile(r"[.;](?=\s|$)|:(?=\s|$)")
LIST_END = re.compile(r"Member Secretary|=== PAGE|(?<!\S)\d{1,2}\. [A-Z]")  # where a list of measures stops
MARKER = re.compile(r"=== PAGE \d+ ===")


def spans(text: str, year: str, today: str) -> list[tuple[int, int]]:
    """Passages about a period that ended before `today`. A period without a year gets the order's year."""
    out = []
    for m in PERIOD.finditer(text):
        day, month, given = int(m.group(1)), MONTHS[m.group(2).lower()], m.group(3) or year
        if not given or f"{given}-{month:02d}-{day:02d}" >= today:
            continue
        start = max((s.end() for s in START.finditer(text, max(0, m.start() - 600), m.start())), default=0)
        stop = END.search(text, m.end())
        end = stop.end() if stop else len(text)
        if stop and stop.group() == ":":  # "... the following measures: i. ... ii. ..." ends with its list
            last = LIST_END.search(text, end)
            end = last.start() if last else len(text)
        out.append((start, end))
    return out


@lru_cache(maxsize=32)
def live(text: str, year: str, today: str) -> str:
    """The text without its expired passages. Page markers stay, so page numbers stay right."""
    for start, end in reversed(spans(text, year, today)):
        text = text[:start] + " ".join(MARKER.findall(text[start:end])) + " " + text[end:]
    return re.sub(r"\s+", " ", text).strip()


def order_expired(meta: dict[str, Any], today: str) -> bool:
    if meta.get("valid_to"):
        return str(meta["valid_to"]) < today
    return meta.get("effect") == "precaution"  # time-bound by nature: without an end date, do not trust it
