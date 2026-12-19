"""Topic outlook on the real Direction 104 text: not in force today, then what a higher stage would bring."""
import io
import re
import sys
from pathlib import Path

import pytest

from ask import app, outlook
from test_ask import ask, chunk, fake  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
CLEAN = (ROOT / "data/clean/2026-09-29_direction-104_revised-grap-schedule.txt").read_text(encoding="utf-8")
FLAT = re.sub(r"\s+", " ", CLEAN)
SCHOOL_III = "8. (i) State Govts. in the NCR and the GNCTD to mandatorily conduct classes in schools for children up to"
SCHOOL_IV = "4. (i) State Govts. in the NCR and the GNCTD to mandatorily conduct classes in schools for children even"
COLLEGE = "5. State Governments may consider additional emergency measures like closure of colleges/"
CRUSHER = "2. Close down operations of stone crushers in the entire NCR."
EN = "If Stage {} is invoked (Stage II is in force today):"
HI = "यदि चरण {} लागू होता है (आज चरण II लागू है):"
SCHOOLS = ("Are schools online today?", {"III": SCHOOL_III, "IV": SCHOOL_IV}, [25, 27, 28])
COLLEGES = ("Are colleges closed today?", {"IV": COLLEGE}, [28])
CRUSHERS = ("Are stone crushers allowed today?", {"III": CRUSHER}, [24])
CASES = [  # question, topic in the answer's language, its translation's expected outlook
    ("Are schools online today?", "schools", SCHOOLS), ("Are schools online?", "schools", SCHOOLS),
    ("क्या आज स्कूल ऑनलाइन हैं?", "स्कूलों", SCHOOLS), ("kya aaj school online hai?", "स्कूलों", SCHOOLS),
    ("Are colleges closed today?", "colleges", COLLEGES),
    ("क्या आज कॉलेज बंद हैं?", "कॉलेजों", COLLEGES), ("kya aaj college band hai?", "कॉलेजों", COLLEGES),
    ("Are stone crushers allowed today?", "stone crushers", CRUSHERS),
    ("क्या आज स्टोन क्रशर चल सकते हैं?", "स्टोन क्रशरों", CRUSHERS),
    ("kya aaj stone crusher chala sakte hai?", "स्टोन क्रशरों", CRUSHERS),
]


@pytest.fixture
def real(fake):  # noqa: F811
    """The real schedule text behind S3; retrieval returns its Stage III/IV chunks."""
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(CLEAN.encode())}
    found = []
    for start in (SCHOOL_III, SCHOOL_IV, COLLEGE, CRUSHER):
        at = FLAT.index(start)
        found.append(chunk(FLAT[at:at + 400]))
    fake.retrieve.return_value = {"retrievalResults": found}
    return fake


@pytest.mark.parametrize("question, name, expected", CASES, ids=[c[0] for c in CASES])
def test_topic_outlook(real, question, name, expected):
    english, clauses, pages = expected
    translated = app.detect(question, "auto") == "hi"
    real.converse.side_effect = [{"output": {"message": {"content": [{"text": english}]}}}] if translated else (
        AssertionError("the model has no part in an outlook"))
    data = ask(question)
    answer = data["answer"]
    assert data["mode"] == "rag" and data["lang"] == ("hi" if translated else "en")
    assert answer.startswith(f"आज चरण II में {name} पर GRAP की कोई कार्रवाई लागू नहीं है।\n\n" if translated else
                             f"No GRAP action on {name} is in force at Stage II today.\n\n")
    framing = HI if translated else EN
    for stage, clause in clauses.items():
        assert f'{framing.format(stage)} "{clause}' in answer
    assert answer.count("लागू होता है (" if translated else "is invoked (") == len(clauses)
    assert [c["page"] for c in data["citations"]] == pages
    note = outlook.SCHOOL_HI if translated else outlook.SCHOOL_EN
    assert answer.endswith(note) == (expected is SCHOOLS)
    for quote in re.findall(r'"([^"]{20,})"', answer):  # no agency column, nothing cut
        assert "State Governments of NCR & GNCTD" not in quote and not re.search(r"Chairpersons|=== PAGE", quote)


def test_audit_check_c_finds_no_higher_stage_shown_as_current(real):
    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    from check_answers import stage_flags
    for question, _, (english, _, _) in CASES:
        real.converse.side_effect = [{"output": {"message": {"content": [{"text": english}]}}}]
        data = ask(question)
        assert stage_flags(question, data["answer"], data["mode"]) == []


@pytest.mark.parametrize("question", [
    "Is construction allowed today?",        # dust rules are in force from Stage I
    "Is welding allowed today?",             # part of the construction item
    "Are offices closed today?",             # Stage II item 7 staggers office timings
    "Is open burning allowed today?",        # Stage I
    "Are BS-IV LMVs allowed today?",         # vehicles belong to the rules engine
    "Are schools in Bengaluru closed today?", "Are gyms open today?", "What will the AQI be next week?",
    "Is my specific building project exempt?", "Are schools online tomorrow?"])
def test_no_outlook(question):
    assert outlook.find(question, FLAT, 2) == {}


def test_no_outlook_once_the_stage_is_in_force():
    assert set(outlook.find("Are schools online today?", FLAT, 2)) == {3, 4}
    assert outlook.find("Are schools online today?", FLAT, 3) == {}


@pytest.mark.parametrize("question", ["Are schools online in Stage III?", "Are schools hybrid under GRAP?",
                                      "Who decides school closure — CAQM or the state government?"])
def test_stage_and_general_questions_keep_the_normal_path(real, question):
    assert app.topic_outlook(question, "en", app.state()) is None


def test_retrieval_must_support_the_outlook(real):
    real.retrieve.return_value = {"retrievalResults": [chunk("noise", 0.1)]}
    assert app.topic_outlook("Are schools online today?", "en", app.state()) is None


def test_a_note_after_the_translation_is_ignored(real):
    """Seen live: the translator explained itself, and its words hid the topic."""
    english = "Can stone crushers operate today?\n\nNote: The question seems to be about environmental regulations."
    real.converse.side_effect = [{"output": {"message": {"content": [{"text": english}]}}}]
    data = ask("क्या आज स्टोन क्रशर चल सकते हैं?")
    assert data["mode"] == "rag" and data["answer"].startswith("आज चरण II में स्टोन क्रशरों पर")
