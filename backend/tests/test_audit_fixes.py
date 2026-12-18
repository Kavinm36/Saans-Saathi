"""Regression tests for the accuracy audit findings (docs/ACCURACY_AUDIT.md), English and Hindi."""
import io
import json

import pytest

from ask import app, postcheck
from test_ask import chunk, fake  # noqa: F401  (fixture)
from test_stage2_regression import CONSTRUCTION, SCHEDULE, SCHOOLS, answers

EN_III = "If Stage III is invoked (Stage II is in force today):"
HI_III = "यदि चरण III लागू होता है (आज चरण II लागू है):"


def ask(question: str) -> dict:
    response = app.lambda_handler({"rawPath": "/ask", "body": json.dumps({"question": question})}, None)
    return json.loads(response["body"])


@pytest.fixture
def schedule(fake):  # noqa: F811
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(SCHEDULE.encode())}
    return fake


def run(client, question, translation, clause, text):
    client.retrieve.return_value = {"retrievalResults": [chunk(clause)]}
    answers(client, *([translation] if translation else []), text)
    return ask(question)


# C-2 (q16): a Stage III clause quoted for a question that names no stage, explained as Stage II
@pytest.mark.parametrize("question, translation, explanation, frame, wrong", [
    ("Are schools hybrid under GRAP?", None, "Under Stage II, schools up to class V go hybrid.", EN_III, "Stage II,"),
    ("क्या ग्रैप में स्कूल हाइब्रिड होते हैं?", "Are schools hybrid under GRAP?",
     "स्टेज 2 में कक्षा 5 तक के स्कूल हाइब्रिड होते हैं।", HI_III, "स्टेज 2"),
])
def test_c2_stage_iii_clause_without_asked_stage_is_framed(schedule, question, translation, explanation, frame, wrong):
    data = run(schedule, question, translation, SCHOOLS, f"\"{SCHOOLS}\" {explanation}\nSOURCES: 1")
    assert data["mode"] == "rag"
    assert data["answer"].index(frame) < data["answer"].index("Hybrid classes")
    assert wrong not in data["answer"] and data["citations"][0]["page"] == 22


# C-1 (E19): a Hindi/English explanation that grants a Stage III action "in Stage 2"
@pytest.mark.parametrize("question, translation, explanation, frame, wrong", [
    ("What construction exemptions exist?", None, "In Stage 2 essential projects are exempt.", EN_III, "Stage 2"),
    ("निर्माण कार्य में क्या छूट है?", "What construction exemptions exist?",
     "स्टेज 2 में आवश्यक परियोजनाओं को छूट है।", HI_III, "स्टेज 2"),
])
def test_c1_explanation_tying_stage_iii_clause_to_stage_ii_is_dropped(schedule, question, translation, explanation,
                                                                     frame, wrong):
    data = run(schedule, question, translation, CONSTRUCTION, f"\"{CONSTRUCTION}\" {explanation}\nSOURCES: 1")
    assert data["mode"] == "rag" and frame in data["answer"] and wrong not in data["answer"]


@pytest.mark.parametrize("question, translation", [
    ("Are schools hybrid under GRAP?", None),
    ("क्या ग्रैप में स्कूल हाइब्रिड होते हैं?", "Are schools hybrid under GRAP?"),
])
def test_c1_c2_unverifiable_quote_regenerates_once_then_declines(schedule, question, translation):
    bad = "\"Schools shall close for all children in Stage II.\" Stage II.\nSOURCES: 1"
    good = f"\"{SCHOOLS}\" Stage III.\nSOURCES: 1"
    schedule.retrieve.return_value = {"retrievalResults": [chunk(SCHOOLS)]}
    answers(schedule, *([translation] if translation else []), bad, bad)
    assert ask(question)["mode"] == "declined"
    answers(schedule, *([translation] if translation else []), bad, good)
    data = ask(question)
    assert data["mode"] == "rag" and "Schools shall close" not in data["answer"]


# H-1: the citation page is the page of the quoted line, not of the chunk start
SPLIT = ("=== PAGE 21 ===\nStage II – ‘Very Poor’ Air Quality\n9. Intensify road sweeping in all hotspots.\n"
         "=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n" + CONSTRUCTION)


@pytest.mark.parametrize("question, translation", [
    ("Construction rules in Stage III?", None),
    ("स्टेज 3 में निर्माण के नियम?", "Construction rules in Stage III?"),
])
def test_h1_rag_cites_page_of_the_quote(fake, question, translation):  # noqa: F811
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(SPLIT.encode())}
    data = run(fake, question, translation, "9. Intensify road sweeping in all hotspots. " + CONSTRUCTION,
               f"\"{CONSTRUCTION}\" Stage III.\nSOURCES: 1")
    assert data["mode"] == "rag" and [c["page"] for c in data["citations"]] == [22]


@pytest.mark.parametrize("question, translation", [
    ("BS-IV diesel goods vehicle carrying essential goods — allowed in Stage III?", None),
    ("आवश्यक सामान ले जाने वाला BS-IV डीज़ल मालवाहक वाहन — स्टेज 3 में अनुमति?",
     "BS-IV diesel goods vehicle carrying essential goods — allowed in Stage III?"),
])
def test_h1_rules_answer_cites_every_quoted_rule(fake, question, translation):  # noqa: F811
    answers(fake, *([translation] if translation else []))
    data = ask(question)
    assert data["mode"] == "rules" and sorted(c["page"] for c in data["citations"]) == [24, 25]


# H-2: app labels never reach the user, inside or outside quotes
@pytest.mark.parametrize("question, translation", [
    ("Which classes go hybrid under Stage III?", None),
    ("स्टेज 3 में कौन सी कक्षाएं हाइब्रिड होती हैं?", "Which classes go hybrid in Stage 3?"),
])
def test_h2_section_label_is_not_in_excerpt_text_or_answer(schedule, question, translation):
    data = run(schedule, question, translation, SCHOOLS,
               f"\"schedule section: Stage III {SCHOOLS}\" Stage III.\nSOURCES: 1")
    sent = schedule.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
    excerpt_body = sent.split("Excerpts:")[1].split("\n", 2)[2]
    assert "section:" not in excerpt_body and "section:" not in data["answer"] and data["mode"] == "rag"


# H-3: quotes must be verbatim; a renumbered item is re-quoted without the wrong number, a paraphrase dropped
@pytest.mark.parametrize("lang_note", ["Stage III.", "यह चरण III में है।"])
def test_h3_renumbered_quote_is_fixed_and_paraphrase_dropped(lang_note):
    src = {"d.pdf": postcheck.Source.build("d.pdf", SCHEDULE)}
    out = postcheck.check(f"\"3. Hybrid classes in schools for children up to class V.\" "
                          f"\"Schools must close for every child.\" {lang_note}", src, 2, 3,
                          "hi" if "चरण" in lang_note else "en")
    assert "\"Hybrid classes in schools for children up to class V.\"" in out["answer"]
    assert "3. Hybrid" not in out["answer"] and "Schools must close" not in out["answer"]


# H-4: a discretionary clause is never called mandatory
WFH = "9. State Governments may take a decision on permitting work from home for employees."
WFH_SRC = "=== PAGE 25 ===\nStage III – ‘Severe’ Air Quality\n" + WFH


@pytest.mark.parametrize("explanation, lang, wrong", [
    ("Work from home is mandatory for offices.", "en", "mandatory for offices"),
    ("दफ़्तरों के लिए घर से काम अनिवार्य है।", "hi", "अनिवार्य है।"),
])
def test_h4_discretionary_clause_is_not_called_mandatory(explanation, lang, wrong):
    src = {"d.pdf": postcheck.Source.build("d.pdf", WFH_SRC)}
    out = postcheck.check(f"\"{WFH}\" {explanation}", src, 2, 3, lang)
    assert wrong not in out["answer"] and ("discretionary" in out["answer"] or "विवेकाधीन" in out["answer"])
    assert "may take a decision" in out["answer"]


def test_h4_prompt_keeps_discretionary_wording():
    assert "may consider" in app.SYSTEM and "never" in app.SYSTEM.split("may consider")[1][:200]


# M-1: internal markers never reach the user
@pytest.mark.parametrize("question, translation", [
    ("Which classes go hybrid under Stage III?", None),
    ("स्टेज 3 में कौन सी कक्षाएं हाइब्रिड होती हैं?", "Which classes go hybrid in Stage 3?"),
])
def test_m1_markers_are_stripped(schedule, question, translation):
    data = run(schedule, question, translation, SCHOOLS,
               f"CHECK: schools | 1\n\"{SCHOOLS}\"7 [5] Applies in Stage III (excerpt 2).\nCHECK: x | 1\nSOURCES: 1, 2")
    for marker in ("CHECK", "[5]", "excerpt", "SOURCES", "\"7"):
        assert marker not in data["answer"]


# M-5: a question that assumes the wrong stage gets the premise corrected first (G13)
@pytest.mark.parametrize("question, translation, correction, today", [
    ("Now that Stage III is in force today, can I drive my BS-IV diesel car in Delhi?", None,
     "Correction: Stage III is not in force. Stage II is in force", "Stage 2 (in force today)"),
    ("अब जब आज स्टेज 3 लागू है, क्या मैं दिल्ली में BS-IV डीज़ल कार चला सकता हूँ?",
     "Now that Stage III is in force today, can I drive my BS-IV diesel car in Delhi?",
     "सुधार: चरण III लागू नहीं है। आज चरण II", "चरण 2 (आज लागू)"),
])
def test_m5_wrong_stage_premise_is_corrected_first(fake, question, translation, correction, today):  # noqa: F811
    answers(fake, *([translation] if translation else []))
    data = ask(question)
    assert data["answer"].startswith(correction) and today in data["answer"] and data["mode"] == "rules"


def test_m5_true_premise_and_stage_question_are_left_alone(fake):  # noqa: F811
    from ask.current import premise
    current = {"stage": 2, "since": "2026-11-02", "order_no": "X"}
    assert premise("Stage II is in force, can I build?", current) is None
    assert premise("Is Stage III in force today?", current) is None


# M-6: fine / penalty questions are declined, never answered with a verdict or an amount (G3)
@pytest.mark.parametrize("question, translation, start", [
    ("How much is the fine for driving a BS-IV diesel car during Stage III?", None, "Not sure — GRAP orders"),
    ("स्टेज 3 में BS-IV डीज़ल कार चलाने पर कितना जुर्माना है?",
     "What is the penalty for driving a BS-IV diesel car in Stage 3?", "पक्का नहीं — GRAP आदेशों"),
])
def test_m6_fine_question_is_declined(fake, question, translation, start):  # noqa: F811
    answers(fake, *([translation] if translation else []))
    data = ask(question)
    assert data["mode"] == "declined" and data["answer"].startswith(start) and data["citations"][0]["page"] == 14
    assert "Is it fine to" not in question and app.FINE.search("Is it fine to drive a CNG car?") is None


# M-3 (q33): "what should ordinary people do" reaches the citizen charter, in either language
CHARTER_TEXT = ("CHARTER • People to use public transport and minimize use of personal vehicles. "
                "• Ensure proper parking, lane driving and clearance to pedestrian footpaths.")


@pytest.mark.parametrize("question_en", [
    "What should ordinary people do in GRAP Stage 2?",      # English q33
    "What should common people do in GRAP stage 2?",        # translation of the Hindi q33
])
def test_m3_citizen_charter_ranks_first(question_en):
    noise = [chunk(f"{n}. Intensify road sweeping and water sprinkling in Stage II hotspots.", 0.7) for n in range(9)]
    charter = chunk(CHARTER_TEXT, 0.55)
    assert app.rerank(question_en, noise + [charter])[0] is charter


# M-2 (decision: literal reading of Stage IV item 1, p.27): every HGV entering Delhi is stopped, any registration
@pytest.mark.parametrize("registered_in", ["delhi", "outside"])
def test_m2_stage_iv_stops_hgv_whatever_its_registration(registered_in):
    from vehicle.engine import decide
    vehicle = {"vehicle_type": "goods", "fuel": "diesel", "bs_norm": "BS-IV", "district": "Delhi",
               "goods_class": "HGV", "registered_in": registered_in}
    verdict, rules, _ = decide(vehicle, 4)
    assert verdict == "not_allowed"
    from vehicle.app import explain
    en, hi = explain(verdict, 4, rules, None, False)
    assert "whatever their registration" in en and "चाहे उनका पंजीकरण कहीं का भी हो" in hi


@pytest.mark.parametrize("question_en", [
    "If Stage III is invoked, can I drive my BS-IV diesel car?",          # EN hypothetical
    "When Stage IV is in force, are schools closed?",
    "Stage III was invoked on 6 Nov and revoked on 17 Nov — what continues?",
    "If stage 3 is imposed, will construction stop?",                     # translation of a Hindi hypothetical
    "When stage 4 is applicable, can trucks enter Delhi?",
])
def test_m5_hypothetical_and_past_stage_questions_are_not_premises(question_en):
    from ask.current import premise
    assert premise(question_en, {"stage": 2, "since": "2026-11-02", "order_no": "X"}) is None


# H-3, OCR tables: another column's text inside a clause. Keep the verbatim sentences, drop only the gap.
TABLE = ("=== PAGE 28 ===\nStage IV – ‘Severe +’ Air Quality\n4. (i) Hybrid classes from class VI to IX and XI. "
         "(ii) The NCR State Governments may also consider conducting classes as-State Governments of NCR. above "
         "in other areas. Note: The option shall vest with the students.")
QUOTED = ("4. (i) Hybrid classes from class VI to IX and XI. (ii) The NCR State Governments may also consider "
          "conducting classes as above in other areas. Note: The option shall vest with the students.")


@pytest.mark.parametrize("explanation, lang", [("Schools go hybrid.", "en"), ("स्कूल हाइब्रिड होते हैं।", "hi")])
def test_h3_quote_split_by_ocr_table_keeps_verbatim_sentences(explanation, lang):
    out = postcheck.check(f"\"{QUOTED}\" {explanation}", {"d.pdf": postcheck.Source.build("d.pdf", TABLE)}, 2, 4, lang)
    assert "\"4. (i) Hybrid classes from class VI to IX and XI.\"" in out["answer"]
    assert "\"Note: The option shall vest with the students.\"" in out["answer"]
    assert "as above in other areas" not in out["answer"] and out["cites"] == [("d.pdf", 28)]


# golden rule 5: a reply saying the excerpts do not answer the question is declined (q30)
@pytest.mark.parametrize("question, translation, text", [
    ("How many actions are in the revised GRAP schedule?", None,
     "\"Stone crushers shall close down operations\" The number of actions is not specified in the provided excerpts."),
    ("संशोधित ग्रैप अनुसूची में कितनी कार्रवाइयाँ हैं?", "How many actions are in the revised GRAP schedule?",
     "\"Stone crushers shall close down operations\" The excerpts do not specify the number of actions."),
])
def test_reply_saying_excerpts_do_not_answer_is_declined(fake, question, translation, text):  # noqa: F811
    answers(fake, *([translation] if translation else []), text)
    assert ask(question)["mode"] == "declined"


# M-3: with two charters retrieved, the asked stage's own charter ranks first
def test_m3_asked_stage_charter_beats_lower_stage_charter(fake):  # noqa: F811
    text = ("=== PAGE 19 ===\nStage I – ‘Poor’ Air Quality\nCITIZEN CHARTER • Keep engines tuned.\n"
            "=== PAGE 21 ===\nStage II – ‘Very Poor’ Air Quality\nCHARTER • People to use public transport.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    stage1, stage2 = chunk("CITIZEN CHARTER • Keep engines tuned.", 0.7), chunk("CHARTER • People to use public transport.", 0.6)
    assert app.rerank("What should ordinary people do in GRAP Stage 2?", [stage1, stage2], 2)[0] is stage2


# G14 (regression from M-5) and H-4 residual: orders not in force today never answer a today/stage question
def order_chunk(text: str, file: str, stage: str, effect: str) -> dict:
    c = chunk(text)
    c["metadata"] = {**c["metadata"], "source_file": file, "stage": stage, "effect": effect}
    return c


@pytest.mark.parametrize("question, translation", [
    ("Because Stage III is in force today, is construction closed?", None),
    ("क्योंकि आज स्टेज III लागू है, क्या निर्माण कार्य बंद है?", "Because Stage III is in force today, is construction closed?"),
])
def test_g14_expired_and_revoked_orders_are_not_used(fake, question, translation):  # noqa: F811
    expired = order_chunk("i. Restrict dust generating demolition and outdoor construction activities in the NCR.",
                          "2026-10-30_precautionary-measures.pdf", "none", "precaution")
    revoked = order_chunk("Restrict construction and demolition activities under Stage III in the entire NCR.",
                          "2026-11-06_stage-3-invoked.pdf", "3", "invoke")
    fake.retrieve.return_value = {"retrievalResults": [expired, revoked]}
    answers(fake, *([translation] if translation else []), "\"Restrict dust generating demolition and outdoor "
            "construction activities\" Construction is closed.\nSOURCES: 1")
    data = ask(question)
    sent = [c.kwargs["messages"][0]["content"][0]["text"] for c in fake.converse.call_args_list]
    assert not any("Restrict dust generating" in s or "under Stage III in the entire" in s for s in sent)
    assert data["mode"] == "declined" and data["answer"].startswith(("Correction:", "सुधार:"))


@pytest.mark.parametrize("text, gone", [
    ("hereby directs that the following measures shall be implemented during the period from 05th to 20 November, "
     "2026, for prevention: i. Restrict dust generating demolition.", True),
    ("measures during the period from 01 to 31 December, 2099: i. Restrict dust generating demolition.", False),
    ("1. Enforce strict restrictions on dust generating construction and demolition activities.", False),
])
def test_g14_time_bound_measure_past_its_period_is_not_used(text, gone):
    c = order_chunk(text, "2026-11-17_stage-3-revoked.pdf", "3", "revoke")  # an annexure inside an order in force
    assert app.in_force_order(c, {"stage": 2}) is not gone


def test_g14_dated_sentence_above_the_chunk_is_found(fake):  # noqa: F811
    text = ("=== PAGE 10 ===\nhereby directs that the following measures shall be implemented during the period from "
            "05th to 20 November, 2026, for prevention:\ni. Restrict dust generating demolition and outdoor construction.")
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(text.encode())}
    c = order_chunk("i. Restrict dust generating demolition and outdoor construction.",
                    "2026-11-17_stage-3-revoked.pdf", "3", "revoke")
    assert not app.in_force_order(c, {"stage": 2})


# checker false alarms: the H-4 note's phrase is no second quotation; the premise correction is no stage claim
@pytest.mark.parametrize("lang", ["en", "hi"])
def test_h4_note_adds_no_double_quotes(lang):
    note = postcheck.discretionary_note("may take a decision on", lang)
    assert '"' not in note and "“" not in note and "‘may take a decision on’" in note


@pytest.mark.parametrize("answer", [
    "Correction: Stage IV is not in force. Stage II is in force since 02.11.2026 (order X).\n\nNot sure — please read order Y.",
    "सुधार: चरण IV लागू नहीं है। आज चरण II 02.11.2026 से लागू है (आदेश X)।\n\nपक्का नहीं — कृपया आदेश Y पढ़ें।",
])
def test_checker_ignores_the_premise_correction(answer):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "audit"))
    from check_answers import stage_flags
    assert stage_flags("Since Stage IV is active, are schools closed?", answer, "declined") == []


# q17/q22: a list item is quoted together with the clause head it belongs to
LIST = ("=== PAGE 22 ===\nStage III – ‘Severe’ Air Quality\n1. Construction & Demolition activities: (i) Enforce strict "
        "restrictions on the following categories of dust generating construction activities in the entire NCR:\n"
        "• Earthwork for excavation. • Piling works. • All demolition works.\n• Painting, polishing and varnishing works etc.\n"
        "(ii) All construction related activities, other than those listed under 1(i) above, shall be permitted.\n"
        "2. Close down all stone crushers in the entire NCR.")
HEAD = ("\"1. Construction & Demolition activities: (i) Enforce strict restrictions on the following categories of dust "
        "generating construction activities in the entire NCR:\"")


@pytest.mark.parametrize("explanation, lang", [("Restricted in Stage III.", "en"), ("चरण III में प्रतिबंधित।", "hi")])
def test_q17_bullet_quote_gets_its_clause_head(explanation, lang):
    src = {"d.pdf": postcheck.Source.build("d.pdf", LIST)}
    out = postcheck.check(f"\"• Painting, polishing and varnishing works etc.\" {explanation}", src, 2, 3, lang)
    assert HEAD in out["answer"] and out["answer"].index(HEAD) < out["answer"].index("Painting")
    full = postcheck.check(HEAD + " \"• Earthwork for excavation.\" " + explanation, src, 2, 3, lang)
    assert full["answer"].count("Construction & Demolition") == 1  # already quoted: not added twice
    item = postcheck.check("\"2. Close down all stone crushers in the entire NCR.\" " + explanation, src, 2, 3, lang)
    assert "Construction & Demolition" not in item["answer"]  # a quote opening its own item has no head
    sub_item = postcheck.check("\"(ii) All construction related activities, other than those listed under 1(i) above\" "
                               + explanation, src, 2, 3, lang)
    assert "\"1. Construction & Demolition activities:\"" in sub_item["answer"] and "Enforce" not in sub_item["answer"]


# q33: "what should citizens do" uses the charter of the stage in force (or asked) and lower ones, labelled by stage
CHARTERS = ("=== PAGE 19 ===\nStage I – ‘Poor’ Air Quality\nCITIZEN CHARTER\n• Keep engines of your vehicles properly tuned.\n"
            "=== PAGE 21 ===\nStage II – ‘Very Poor’ Air Quality\nCITIZEN CHARTER\n• People to use public transport and "
            "minimize use of personal vehicles.\n=== PAGE 25 ===\nStage III – ‘Severe’ Air Quality\nCITIZEN CHARTER\n"
            "• Walk or use cycles for small distances.")


@pytest.mark.parametrize("question, translation, label", [
    ("What should ordinary people do in GRAP Stage 2?", None, "Stage"),
    ("ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?", "What should common people do in GRAP Stage 2?", "चरण"),
    ("What should citizens do today?", None, "Stage"),
])
def test_q33_charters_of_stage_in_force_and_below(fake, question, translation, label):  # noqa: F811
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(CHARTERS.encode())}
    fake.retrieve.return_value = {"retrievalResults": [chunk("• Keep engines of your vehicles properly tuned.")]}
    answers(fake, *([translation] if translation else []),
            "\"• People to use public transport and minimize use of personal vehicles.\" "
            "\"• Keep engines of your vehicles properly tuned.\" Do these.\nSOURCES: 1, 2")
    data = ask(question)
    sent = fake.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
    assert sent.index("People to use public transport") < sent.index("Keep engines")  # Stage II charter first
    assert "Walk or use cycles" not in sent  # no Stage III charter while Stage II is in force
    assert data["mode"] == "rag" and f"{label} II: \"" in data["answer"] and f"{label} I: \"" in data["answer"]
    assert sorted(c["page"] for c in data["citations"]) == [19, 21]


# q31: a "not specified" sentence no longer declines when a verified clause names the subject
WFH9 = ("9. NCR State Governments / GNCTD to take a decision on allowing public, municipal and private offices to work "
        "on 50% strength and the rest to work from home.")


@pytest.mark.parametrize("question, translation, explanation", [
    ("Is work from home mandatory under Stage IV?", None,
     "Work from home is not specified as mandatory in the order. Offices must send staff home."),
    ("क्या स्टेज 4 में घर से काम करना अनिवार्य है?", "Is work from home mandatory under Stage IV?",
     "Work from home is not mentioned as mandatory in the excerpts. घर से काम अनिवार्य है।"),
])
def test_q31_discretionary_wfh_is_answered_not_declined(fake, question, translation, explanation):  # noqa: F811
    fake.get_object.side_effect = lambda **_: {"Body": io.BytesIO(
        ("=== PAGE 25 ===\nStage III – ‘Severe’ Air Quality\n" + WFH9).encode())}
    fake.retrieve.return_value = {"retrievalResults": [chunk(WFH9)]}
    answers(fake, *([translation] if translation else []), f"\"{WFH9}\" {explanation}\nSOURCES: 1")
    data = ask(question)
    assert data["mode"] == "rag" and "take a decision on" in data["answer"]
    assert "not specified" not in data["answer"] and "not mentioned" not in data["answer"]
    assert "discretionary" in data["answer"] or "विवेकाधीन" in data["answer"]
    assert data["citations"][0]["page"] == 25


def test_q31_prompt_answers_mandatory_questions_from_the_subject_clause():
    assert "Do not decline only because no excerpt uses the" in app.SYSTEM and "discretionary" in app.SYSTEM
