import io
import json
from unittest.mock import MagicMock

import boto3
import pytest

from ask import app
from ask.rules import parse, route

CLEAN = "=== PAGE 1 ===\nIntro text.\n=== PAGE 2 ===\nStone crushers shall close down operations in entire NCR."


def chunk(text: str, score: float = 0.7) -> dict:
    return {"score": score, "content": {"text": text},
            "metadata": {"source_file": "x.pdf", "order_no": "Direction No. 104", "date": "2026-09-29",
                         "subject": "Revised Schedule"}}


@pytest.fixture
def fake(monkeypatch):
    app._texts.clear()
    client = MagicMock()
    client.retrieve.return_value = {"retrievalResults": [chunk("Stone crushers shall close down operations")]}
    client.get_object.side_effect = lambda **_: {"Body": io.BytesIO(CLEAN.encode())}
    client.generate_presigned_url.return_value = "https://signed.example/x.pdf"
    monkeypatch.setattr(boto3, "client", lambda *a, **k: client)
    monkeypatch.setenv("KB_ID", "kb")
    monkeypatch.setenv("ANSWER_MODEL_ID", "nova")
    return client


def ask(question: str) -> dict:
    response = app.lambda_handler({"rawPath": "/ask", "body": json.dumps({"question": question})}, None)
    return json.loads(response["body"])


def reply(client: MagicMock, text: str) -> None:
    client.converse.side_effect = None
    client.converse.return_value = {"output": {"message": {"content": [{"text": text}]}}}


def test_rag_answer_cites_page_from_clean_text(fake):
    reply(fake, "Stage III: stone crushers close down.\nSOURCES: 1")
    data = ask("Is stone crushing allowed in Stage III?")
    assert data["mode"] == "rag" and data["answer"] == "Stage III: stone crushers close down."
    assert data["citations"] == [{"order_no": "Direction No. 104", "date": "2026-09-29",
                                  "title": "Revised Schedule", "page": 2, "url": "https://signed.example/x.pdf"}]


def test_model_decline_or_missing_sources_declines(fake):
    for text in ("DECLINE", "Some answer without sources"):
        reply(fake, text)
        data = ask("Does GRAP apply in Bengaluru?")
        assert data["mode"] == "declined" and data["answer"].startswith("Not sure")
        assert data["citations"][0]["order_no"] == "Direction No. 104"


def test_low_score_chunks_decline_without_calling_model(fake):
    fake.retrieve.return_value = {"retrievalResults": [chunk("noise", 0.1)]}
    assert ask("What will the AQI be next week?")["mode"] == "declined"
    fake.converse.assert_not_called()


def test_vehicle_question_uses_rules_engine_not_llm(fake):
    reply(fake, "Allowed, drive freely.\nSOURCES: 1")  # must be ignored
    data = ask("Can I drive my BS-IV diesel car in Delhi in Stage III?")
    assert data["mode"] == "rules"
    assert "Not allowed under Stage 3" in data["answer"] and "strict restrictions" in data["answer"]
    fake.converse.assert_not_called()
    fake.retrieve.assert_not_called()


def test_hindi_is_translated_then_answered_in_hindi(fake):
    reply(fake, "Can I drive my BS-VI petrol car in Noida?")
    data = ask("क्या मैं नोएडा में BS-VI पेट्रोल कार चला सकता हूँ?")
    assert data["lang"] == "hi" and data["mode"] == "rules"
    assert "किसी भी चरण" in data["answer"]  # no GRAP restriction at any stage


def test_parse_and_route():
    assert parse("Diesel truck entering Delhi from outside") == {
        "vehicle_type": "goods", "fuel": "diesel", "district": "Delhi",
        "goods_class": "HGV", "registered_in": "outside"}
    assert route("Are schools online?", 2) is None
    # one detail missing (BS norm) and it changes the verdict: show each value
    answer = route("Diesel truck entering Delhi from outside, Stage IV?", 2)
    assert answer["mode"] == "rules" and "BS-VI: allowed" in answer["en"] and "BS-IV: not allowed" in answer["en"]
    # several unknown details: do not guess
    assert route("Can a bus run?", 2)["mode"] == "declined"


def test_language_detection():
    assert app.detect("Is construction allowed?", "auto") == "en"
    assert app.detect("kya aaj gaadi chala sakte hai", "auto") == "hi"
    assert app.detect("Is it allowed?", "hi") == "hi"
