"""Expired measures (the 30.10.2026 order, 5-20 Nov 2026) answer nothing; construction today comes from Stage I."""
import io
import json
import re
import sys
from pathlib import Path

import pytest

from ask import app, outlook, validity
from test_ask import ask, fake  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
CLEAN = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "data/clean").glob("*.txt")}
FLAT = {name: re.sub(r"\s+", " ", text) for name, text in CLEAN.items()}
META = {name: json.loads((ROOT / f"data/clean/{name}.metadata.json").read_text(encoding="utf-8"))["metadataAttributes"]
        for name in CLEAN}
SCHEDULE, PRECAUTION, REVOKED = ("2026-09-29_direction-104_revised-grap-schedule.txt",
                                 "2026-10-30_precautionary-measures.txt", "2026-11-17_stage-3-revoked.txt")
BAN = "Restrict dust generating demolition and outdoor construction"
EXPIRED = re.compile(r"1941|30\.10\.2026|50% of the staff strength|" + BAN, re.I)


def piece(name: str, start: str, size: int = 1200) -> dict:
    """A retrieved chunk of the real corpus, with its real metadata."""
    at = FLAT[name].index(start)
    return {"score": 0.8, "content": {"text": FLAT[name][at:at + size]}, "metadata": dict(META[name])}


@pytest.fixture
def corpus(fake):  # noqa: F811
    fake.get_object.side_effect = lambda **k: {"Body": io.BytesIO(CLEAN[k["Key"].removeprefix("clean/")].encode())}
    fake.retrieve.return_value = {"retrievalResults": [
        piece(PRECAUTION, "i. Restrict dust"), piece(PRECAUTION, "6. Therefore, the Commission"),
        piece(REVOKED, "a The Commission order dated 30.10.2026"), piece(REVOKED, "4. The Sub-Committee, accordingly"),
        piece(REVOKED, "i. Restrict dust"), piece(SCHEDULE, "1. Construction & Demolition activities")]}
    return fake


def says(*texts: str):
    return [{"output": {"message": {"content": [{"text": t}]}}} for t in texts]


CASES = [("Is construction allowed?", None), ("Is construction allowed today?", None),
         ("क्या आज निर्माण कार्य की अनुमति है?", "Is construction work allowed today?"),  # home-screen suggestion 04
         ("kya aaj construction allowed hai?", "Is construction allowed today?"),
         ("kya aaj nirman karya chal sakta hai", "Can construction work be carried out today?")]


@pytest.mark.parametrize("question, english", CASES, ids=[c[0] for c in CASES])
def test_construction_today(corpus, question, english):
    corpus.converse.side_effect = says(english) if english else AssertionError("the model has no part in this answer")
    data = ask(question)
    answer, hi = data["answer"], bool(english)
    assert data["mode"] == "rag" and data["lang"] == ("hi" if hi else "en")
    assert answer.startswith("आज (चरण II) निर्माण कार्य की अनुमति है" if hi
                             else "Construction is allowed today (Stage II), subject to")
    framing = "यदि चरण III लागू होता है (आज चरण II लागू है):" if hi else "If Stage III is invoked (Stage II is in force today):"
    today, later = answer.split(framing)
    assert '"1. Ensure proper implementation' in today and '"2. Ensure strict compliance' in today and "500 sqm" in today
    assert "Enforce strict restrictions" not in today  # Stage III never shown as current
    for text in ("Enforce strict restrictions on the following categories", "All demolition works", "Metro Rail Services",
                 "Hospitals/ health care facilities", "h) Ancillary activities"):
        assert text in later
    assert [c["page"] for c in data["citations"]] == [13, 22, 23]
    assert {c["date"] for c in data["citations"]} == {"2026-09-29"} and not EXPIRED.search(json.dumps(data))
    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    from check_answers import stage_flags
    assert stage_flags(question, answer, data["mode"]) == []


@pytest.mark.parametrize("question", ["Is my specific building project exempt?", "Is the building open today?",
                                      "Which projects are exempt from the construction ban?", "Is welding allowed today?",
                                      "Is construction allowed in Bengaluru today?", "Is construction allowed tomorrow?"])
def test_other_questions_get_no_construction_answer(question):
    assert outlook.construction(question, FLAT[SCHEDULE], 2) == {}


def test_construction_answer_stops_once_stage_iii_is_in_force():
    assert outlook.construction("Is construction allowed today?", FLAT[SCHEDULE], 3) == {}


# the filter sits in retrieval, so it holds for every topic and not only for stage or today questions
@pytest.mark.parametrize("question", ["Which projects are exempt from the construction ban?",
                                      "Must offices work at 50% strength?", "Who restricted outdoor construction?",
                                      "What applies during Stage II?"])
def test_expired_measures_never_reach_the_model_or_the_citations(corpus, question):
    corpus.converse.side_effect = lambda **_: says(f'"i. {BAN} activities in the entire NCR" It is banned.\nSOURCES: 1')[0]
    data = ask(question)
    sent = [c.kwargs["messages"][0]["content"][0]["text"] for c in corpus.converse.call_args_list]
    assert sent and not any(EXPIRED.search(s) for s in sent)
    assert data["mode"] == "declined" and not EXPIRED.search(json.dumps(data))


def test_retrieval_keeps_the_live_part_of_an_order(corpus):
    found = app.retrieve("anything", 50)
    assert [c["metadata"]["source_file"][:10] for c in found] == ["2026-11-17", "2026-09-29"]
    shown = app.widened(found[0])
    assert "decides to revoke its order" in shown and "shall, however, remain invoked" in shown
    assert not EXPIRED.search(shown)


def test_the_30_october_order_carries_its_end_date():
    assert META[PRECAUTION]["effect"] == "precaution" and META[PRECAUTION]["valid_to"] == "2026-11-20"
    assert not validity.order_expired(META[PRECAUTION], "2026-11-20")  # its last day
    assert validity.order_expired(META[PRECAUTION], "2026-11-21")
    assert not any(validity.order_expired(m, "2026-12-19") for n, m in META.items() if n != PRECAUTION)


def test_only_the_expired_passages_are_cut():
    cut = {name: validity.spans(text, name[:4], "2026-12-19") for name, text in FLAT.items()}
    assert {name for name, found in cut.items() if found} == {PRECAUTION, REVOKED}
    assert all(validity.spans(text, name[:4], "2026-11-20") == [] for name, text in FLAT.items())
    live = validity.live(FLAT[REVOKED], "2026", "2026-12-19")
    assert re.findall(r"=== PAGE \d+ ===", live) == re.findall(r"=== PAGE \d+ ===", FLAT[REVOKED])  # pages stay right


@pytest.mark.parametrize("text", [
    "Measures apply during 05th to 20th November, 2026.", "in force for the period 5th November to 20th November shall",
    "for the period 570 November to 207 November shall", "during the period from 05% to 20 November, 2026, for"])
def test_period_wordings(text):
    assert validity.spans(text, "2026", "2026-12-19") and not validity.spans(text, "2026", "2026-11-19")
