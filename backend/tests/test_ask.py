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
            "metadata": {"source_file": "2026-09-29_direction-104_revised-grap-schedule.pdf", "order_no": "Direction No. 104", "date": "2026-09-29",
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
    reply(fake, "\"Stone crushers shall close down operations\" Stage III.\nSOURCES: 1")
    data = ask("Is stone crushing allowed in Stage III?")
    assert data["mode"] == "rag" and data["answer"].endswith("Stage III.")
    assert data["citations"] == [{"order_no": "Direction No. 104", "date": "2026-09-29",
                                  "title": "Revised Schedule", "page": 2, "url": "https://signed.example/x.pdf"}]


def test_model_decline_or_missing_sources_declines(fake):
    for text in ("DECLINE", "Some answer without sources"):
        reply(fake, text)
        data = ask("Which stone crushers operate?")  # the cited page names the subject
        assert data["mode"] == "declined" and data["answer"].startswith("Not sure")
        assert [(c["order_no"], c["page"]) for c in data["citations"]] == [("Direction No. 104", 2)]
        data = ask("Which mask brand should I buy?")  # no page does: nothing to cite
        assert data["mode"] == "declined" and data["answer"].startswith("Not sure") and data["citations"] == []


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


@pytest.mark.parametrize("question", ["What GRAP stage is in force today and since when?",
                                      "When was Stage III revoked in November 2026?",
                                      "What is the latest CAQM order?", "aaj kaun sa grap stage lagu hai"])
def test_current_stage_questions_answer_from_grap_state_without_llm(fake, question):
    fake.converse.side_effect = AssertionError("the LLM must not answer this")
    fake.retrieve.side_effect = AssertionError("no retrieval needed")
    reply_en = question.isascii() and not question.startswith("aaj")
    if not reply_en:  # Hinglish is translated first; the translation must not decide the facts
        fake.converse.side_effect = None
        fake.converse.return_value = {"output": {"message": {"content": [{"text": "Which GRAP stage is in force today?"}]}}}
    data = ask(question)
    assert data["mode"] == "rules"
    assert [c["order_no"][-6:] for c in data["citations"]] == ["1675DT", "1690DT"]
    text = data["answer"]
    for term in ("02.11.2026", "17.11.2026", "Stage-I & II shall, however, remain invoked", "Revocation of actions"):
        assert term in text


def test_current_stage_hindi_answer_is_in_devanagari(fake):
    reply(fake, "Which GRAP stage is in force today?")
    data = ask("आज कौन सा GRAP चरण लागू है?")
    assert data["mode"] == "rules" and data["lang"] == "hi"
    assert "चरण II" in data["answer"] and "02.11.2026 से लागू" in data["answer"]
    assert len(data["citations"]) == 2


@pytest.mark.parametrize("question", ["Brick kilns — what stage restricts them?", "What AQI range is Stage II?",
                                      "Do Stage I actions continue when Stage III is invoked?",
                                      "Are Delhi schools online today?"])
def test_other_questions_are_not_current_stage(question):
    from ask.current import asks_current
    assert not asks_current(question, question)


def test_current_stage_answer_accepts_dynamodb_decimals():
    from decimal import Decimal

    from ask.current import answer
    seed = json.loads((app.VEHICLE_DIR / "grap_state.json").read_text(encoding="utf-8"))
    result = answer({**seed, "latest_order_page": Decimal(1)})
    assert json.loads(json.dumps(result))["citations"][1]["page"] == 1


def test_section_of_finds_the_stage_heading_before_the_chunk(fake):
    text = ("=== PAGE 20 ===\nStage II – ‘Very Poor’ Air Quality\n1. Intensify sweeping.\n"
            "=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n1. Close down stone crushers.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    assert app.section_of(chunk("Intensify sweeping.")) == "II"
    assert app.section_of(chunk("Close down stone crushers.")) == "III"
    assert app.section_of(chunk("Stage III – ‘Severe’ Air Quality 1. Close")) == "III"
    assert app.section_of(chunk("Not in the text")) is None
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(b"Stage Ill - \xe2\x80\x98Severe\xe2\x80\x99 Air Quality\n1. Close.")}
    app._texts.clear()
    assert app.section_of(chunk("1. Close.")) == "III"


def test_check_line_is_stripped_and_none_declines(fake):
    reply(fake, "CHECK: stone crushers | 1\n\"Stone crushers shall close down operations\" Stage III.\nSOURCES: 1")
    data = ask("Is stone crushing allowed in Stage III?")
    assert data["mode"] == "rag" and data["answer"].startswith("If Stage III is invoked") and "CHECK" not in data["answer"]
    reply(fake, "CHECK: CNG autos | none\nCNG autos are allowed.\nSOURCES: 1")
    assert ask("CNG auto in Delhi — allowed in Stage IV?")["mode"] == "declined"


def test_higher_stage_excerpts_are_dropped_for_a_lower_stage_question(fake):
    text = ("=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n1. Hybrid classes up to class V.\n"
            "=== PAGE 27 ===\nStage IV – ‘Severe +’ Air Quality\n4. Hybrid classes from class VI to IX and XI.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    fake.retrieve.return_value = {"retrievalResults": [chunk("4. Hybrid classes from class VI to IX and XI."),
                                                       chunk("1. Hybrid classes up to class V.")]}
    reply(fake, "\"1. Hybrid classes up to class V.\" Stage III.\nSOURCES: 1")
    data = ask("Which classes go hybrid under Stage III?")
    sent = fake.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
    assert "class VI to IX" not in sent and "up to class V" in sent and data["citations"][0]["page"] == 22


def test_rerank_lifts_the_chunk_that_names_the_asked_subject():
    noise = chunk("Intensify road sweeping and water sprinkling.", 0.65)
    kilns = chunk("13. Enforce pollution control in industries, brick kilns, hot mix plants.", 0.60)
    assert app.rerank("Brick kilns — what stage restricts them?", [noise, kilns])[0] is kilns


def test_today_question_drops_excerpts_above_the_stage_in_force(fake):
    text = ("=== PAGE 20 ===\nStage II – ‘Very Poor’ Air Quality\n1. Intensify sweeping.\n"
            "=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n8. Hybrid classes up to class V.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    fake.retrieve.return_value = {"retrievalResults": [chunk("8. Hybrid classes up to class V.")]}
    reply(fake, "\"8. Hybrid classes up to class V.\"\nSOURCES: 1")
    assert ask("Are Delhi schools online today?")["mode"] == "declined"  # the seed's stage is II
    fake.converse.assert_not_called()


def test_reply_without_a_verbatim_quote_is_retried_once(fake):
    texts = iter(["Stone crushers must close.\nSOURCES: 1",
                  "\"Stone crushers shall close down operations\" Stage III.\nSOURCES: 1"])
    fake.converse.side_effect = lambda **_: {"output": {"message": {"content": [{"text": next(texts)}]}}}
    data = ask("Is stone crushing allowed in Stage III?")
    assert "\"Stone crushers shall close" in data["answer"] and fake.converse.call_count == 2


def test_postcheck_rejects_elision_and_paraphrase():
    from ask import postcheck
    sources = {"d.pdf": postcheck.Source.build("d.pdf", CLEAN)}
    assert postcheck.check("“Stone crushers shall close down operations” here.", sources, 2, None, "en")
    assert not postcheck.check("\"Stone crushers shall ... in entire NCR\" here.", sources, 2, None, "en")
    assert not postcheck.check("\"Stone crushers must stop working everywhere\" here.", sources, 2, None, "en")


def test_router_quotes_every_rule_when_verdict_depends_on_one_detail():
    answer = route("BS-IV diesel goods vehicle carrying essential goods — allowed in Stage III?", 2)
    assert "Medium Goods Vehicles (MGVs), in Delhi" in answer["en"]
    assert "registered outside Delhi, to enter Delhi" in answer["en"]


def test_schedule_copies_enclosed_in_other_orders_are_dropped(fake):
    from vehicle.engine import DATA
    text = "=== PAGE 16 ===\nStage III – ‘Severe’ Air Quality\n3. Close down all mining."
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    copy, original = chunk("3. Close down all mining."), chunk("3. Close down all mining.")
    copy["metadata"] = {**copy["metadata"], "source_file": "2026-11-06_stage-3-invoked.pdf"}
    original["metadata"] = {**original["metadata"], "source_file": DATA["order"]["file"]}
    fake.retrieve.return_value = {"retrievalResults": [copy, original]}
    reply(fake, "\"3. Close down all mining.\" Stage III.\nSOURCES: 1")
    data = ask("Mining activities under Stage III?")
    assert data["mode"] == "rag" and len(data["citations"]) == 1
    sent = fake.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
    assert "[2]" not in sent


def test_every_nova_call_is_greedy(fake):
    reply(fake, "\"Stone crushers shall close down operations\" Stage III.\nSOURCES: 1")
    ask("Is stone crushing allowed in Stage III?")
    from vehicle.app import reword
    reword("clause", "English")
    for call in fake.converse.call_args_list:
        assert call.kwargs["inferenceConfig"]["temperature"] == 0 and call.kwargs["inferenceConfig"]["topP"] == 1
        assert call.kwargs["additionalModelRequestFields"] == {"inferenceConfig": {"topK": 1}}


def test_rerank_prefers_the_schedule_over_a_stage_order_repeating_it():
    copy = chunk("Citizens are requested to adhere to the citizen charter.", 0.66)
    copy["metadata"] = {**copy["metadata"], "source_file": "2026-11-06_stage-3-invoked.pdf"}
    charter = chunk("CITIZEN CHARTER • Prefer public transport. • Use air filters.", 0.62)
    assert app.rerank("What should citizens do in Stage II?", [copy, charter])[0] is charter


def test_excerpt_is_widened_so_a_clause_cut_at_the_chunk_edge_arrives_whole(fake):
    text = ("=== PAGE 22 ===\n• Painting, polishing and varnishing works etc.\n"
            "• Cement, Plaster / other coatings, except for minor indoor repairs / maintenance.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    out = app.widened(chunk("• Cement, Plaster / other coatings, except for"))
    assert "Painting, polishing and varnishing" in out and "minor indoor repairs / maintenance" in out
    assert "=== PAGE" not in out


def test_widening_stops_at_stage_headings(fake):
    text = ("Stage III – ‘Severe’ Air Quality\n8. Hybrid classes up to class V.\n"
            "Stage IV – ‘Severe +’ Air Quality\n4. Hybrid classes from class VI to IX and XI.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    assert "class VI" not in app.widened(chunk("8. Hybrid classes up to class V."))
    assert "class V." not in app.widened(chunk("4. Hybrid classes from class VI to IX and XI."))
