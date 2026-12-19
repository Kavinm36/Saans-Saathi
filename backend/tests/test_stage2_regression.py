"""Stage II is in force (seed). Stage III/IV actions may appear only as "if Stage III/IV is invoked"."""
import io
import json

import pytest

from ask import app
from test_ask import chunk, fake  # noqa: F401  (fixture)

SCHEDULE = ("=== PAGE 20 ===\nStage II – ‘Very Poor’ Air Quality\n1. Intensify road sweeping.\n"
            "=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n"
            "1. Enforce strict restrictions on dust generating construction and demolition activities.\n"
            "8. Hybrid classes in schools for children up to class V.")
CONSTRUCTION = "1. Enforce strict restrictions on dust generating construction and demolition activities."
SCHOOLS = "8. Hybrid classes in schools for children up to class V."


def answers(client, *texts: str) -> None:
    replies = iter(texts)
    client.converse.side_effect = lambda **_: {"output": {"message": {"content": [{"text": next(replies)}]}}}


def ask(question: str) -> dict:
    response = app.lambda_handler({"rawPath": "/ask", "body": json.dumps({"question": question})}, None)
    return json.loads(response["body"])


@pytest.fixture
def schedule(fake):  # noqa: F811
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(SCHEDULE.encode())}
    return fake


@pytest.mark.parametrize("question, translation, clause", [
    ("Is construction allowed today?", None, CONSTRUCTION),
    ("क्या आज निर्माण कार्य की अनुमति है?", "Is construction allowed today?", CONSTRUCTION),
])
def test_today_question_never_sees_a_stage_iii_action(schedule, question, translation, clause):
    schedule.retrieve.return_value = {"retrievalResults": [chunk(clause)]}
    answers(schedule, *([translation] if translation else []), f"\"{clause}\"\nSOURCES: 1")
    data = ask(question)
    sent = [c.kwargs["messages"][0]["content"][0]["text"] for c in schedule.converse.call_args_list]
    assert data["mode"] == "declined" and not any(clause in s for s in sent)


@pytest.mark.parametrize("question, translation, start, framing", [
    ("Are schools hybrid today?", None, "No GRAP action on schools is in force at Stage II today.",
     "If Stage III is invoked (Stage II is in force today):"),
    ("क्या आज स्कूल हाइब्रिड हैं?", "Are schools hybrid today?",
     "आज चरण II में स्कूलों पर GRAP की कोई कार्रवाई लागू नहीं है।", "यदि चरण III लागू होता है (आज चरण II लागू है):"),
])
def test_today_question_on_a_stage_iii_topic_gets_the_outlook(schedule, question, translation, start, framing):
    """The Stage III clause is shown only behind the framing, and never sent to the model."""
    schedule.retrieve.return_value = {"retrievalResults": [chunk(SCHOOLS)]}
    answers(schedule, *([translation] if translation else []))
    data = ask(question)
    sent = [c.kwargs["messages"][0]["content"][0]["text"] for c in schedule.converse.call_args_list]
    assert data["mode"] == "rag" and data["answer"].startswith(f'{start}\n\n{framing} "{SCHOOLS}"')
    assert not any(SCHOOLS in s for s in sent)


@pytest.mark.parametrize("question, translation, clause, prefix", [
    ("Is construction allowed in Stage III?", None, CONSTRUCTION, "If Stage III is invoked (Stage II is in force"),
    ("क्या स्टेज 3 में निर्माण कार्य पर रोक है?", "Is construction banned in Stage 3?", CONSTRUCTION,
     "यदि चरण III लागू होता है (आज चरण II लागू है)"),
    ("Which classes go hybrid under Stage III?", None, SCHOOLS, "If Stage III is invoked (Stage II is in force"),
    ("स्टेज 3 में कौन सी कक्षाएं हाइब्रिड होती हैं?", "Which classes go hybrid in Stage 3?", SCHOOLS,
     "यदि चरण III लागू होता है (आज चरण II लागू है)"),
])
def test_stage_iii_answer_is_framed_as_if_invoked(schedule, question, translation, clause, prefix):
    schedule.retrieve.return_value = {"retrievalResults": [chunk(clause)]}
    answers(schedule, *([translation] if translation else []), f"\"{clause}\" Stage III.\nSOURCES: 1")
    data = ask(question)
    assert data["mode"] == "rag" and data["answer"].startswith(prefix)


@pytest.mark.parametrize("question, translation, today, later", [
    ("Can I drive my BS-IV diesel car in Delhi today?", None, "Stage 2 (in force today)", "If Stage 3 is invoked"),
    ("क्या आज दिल्ली में BS-IV डीज़ल कार चला सकते हैं?", "Can I drive a BS-IV diesel car in Delhi today?",
     "चरण 2 (आज लागू)", "यदि चरण 3 लागू होता है"),
])
def test_vehicle_at_stage_ii_puts_stage_iii_rule_behind_if_invoked(fake, question, translation, today, later):  # noqa: F811
    answers(fake, *([translation] if translation else []))
    data = ask(question)
    assert data["mode"] == "rules" and data["answer"].startswith(today) and later in data["answer"]
    assert "Stage 3 (in force today)" not in data["answer"] and "चरण 3 (आज लागू)" not in data["answer"]
