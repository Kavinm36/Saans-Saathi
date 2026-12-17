import json
import re
from pathlib import Path
from unittest.mock import MagicMock

import boto3
import jsonschema
import pytest

from vehicle import app
from vehicle.engine import DATA, decide

ROOT = Path(__file__).resolve().parents[2]
RULES = DATA["rules"]
OPPOSITE = {"not_allowed": "This vehicle is fully allowed.", "allowed": "This vehicle is banned."}


def vehicle(vehicle_type="car", fuel="diesel", bs_norm="BS-IV", district="Delhi", **extra):
    return {"vehicle_type": vehicle_type, "fuel": fuel, "bs_norm": bs_norm, "district": district, **extra}


def call(body, stage, monkeypatch, llm_text="Reworded."):
    fake = MagicMock()
    fake.converse.return_value = {"output": {"message": {"content": [{"text": llm_text}]}}}
    fake.generate_presigned_url.return_value = "https://signed.example/raw.pdf"
    monkeypatch.setattr(boto3, "client", lambda *a, **k: fake)
    monkeypatch.setattr(app, "current_stage", lambda: stage)
    response = app.lambda_handler({"body": json.dumps(body)}, None)
    return response["statusCode"], json.loads(response["body"])


def squash(text):
    return re.sub(r"\s", "", text)


def pages(stem):
    text = (ROOT / "data/clean" / f"{stem}.txt").read_text(encoding="utf-8")
    text = re.sub(r"Direction No\. 104 *\n", "", text)  # running header
    parts = re.split(r"^=== PAGE (\d+) ===$", text, flags=re.M)
    return {int(n): squash(body) for n, body in zip(parts[1::2], parts[2::2])}


def test_schema():
    schema = json.loads((ROOT / "data/rules/schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(DATA, schema)
    assert len({r["rule_id"] for r in RULES}) == len(RULES)


def test_lambda_copies_match_data():
    for copy, source in (("grap_rules.json", "data/rules/grap_rules.json"),
                         ("grap_state.json", "data/grap_state.json")):
        assert (ROOT / "backend/src/vehicle" / copy).read_bytes() == (ROOT / source).read_bytes(), \
            "run: python scripts/build_rules.py"


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r["rule_id"])
def test_each_rule(rule):
    """Word for word on its cited page, and applied from its stage on (not before)."""
    page, text = rule["source"]["page"], pages(Path(rule["source"]["file"]).stem)
    assert squash(rule["text_en"]) in text[page] + text.get(page + 1, "")
    sample = {k: rule["applies_to"][a][0] for k, a in (
        ("vehicle_type", "vehicle_type"), ("fuel", "fuel"), ("bs_norm", "bs_norm"), ("district", "districts"))}
    sample |= {field: values[0] for field, values in rule["requires"].items()}
    verdict, used, missing = decide(sample, rule["stage"])
    if rule["effect"] == "advisory":
        assert verdict == "allowed" or rule not in used
    else:
        assert rule in used and verdict == "not_allowed" and missing == []
    assert rule not in decide(sample, rule["stage"] - 1)[1]
    for field in rule["requires"]:  # without the deciding field: not definite, and the field is named
        verdict, used, missing = decide({k: v for k, v in sample.items() if k != field}, rule["stage"])
        assert field in missing or verdict == "not_allowed"


@pytest.mark.parametrize("body,stage,expected", [
    (vehicle(district="other"), 4, "allowed"),
    (vehicle(fuel="electric"), 4, "allowed"),
    (vehicle(fuel="cng", vehicle_type="goods"), 4, "allowed"),
    (vehicle(bs_norm="BS-VI"), 4, "allowed"),
    (vehicle("goods", essential_goods=True), 3, "check_exemptions"),
    (vehicle("goods", district="Gurugram"), 4, "allowed"),
    (vehicle(), 1, "allowed"),
    (vehicle(), 4, "not_allowed"),
    (vehicle(district="Sonipat"), 3, "not_allowed"),
    (vehicle(fuel="petrol"), 3, "allowed"),
    (vehicle(district="Gautam Budh Nagar"), 2, "allowed"),
    (vehicle("two_wheeler", "petrol", "BS-III"), 4, "allowed"),
    (vehicle("bus"), 1, "check_exemptions"),
])
def test_edge_cases(body, stage, expected, monkeypatch):
    status, data = call(body, stage, monkeypatch)
    assert status == 200 and data["verdict"] == expected
    assert data["citation"]["page"] >= 1 and data["citation"]["url"]


@pytest.mark.parametrize("body", [
    {"vehicle_type": "car"}, vehicle(fuel="hydrogen"), vehicle(district="Mumbai"),
    vehicle(essential_goods="yes"), None,
])
def test_invalid_input_is_400(body, monkeypatch):
    assert call(body, 3, monkeypatch)[0] == 400


@pytest.mark.parametrize("body,expected", [(vehicle(), "not_allowed"), (vehicle(bs_norm="BS-VI"), "allowed")])
def test_llm_cannot_change_verdict(body, expected, monkeypatch):
    data = call(body, 3, monkeypatch, llm_text=OPPOSITE[expected])[1]
    assert data["verdict"] == expected


def test_bedrock_failure_uses_template(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("no bedrock")
    monkeypatch.setattr(boto3, "client", boom)
    monkeypatch.setattr(app, "current_stage", lambda: 3)
    data = json.loads(app.lambda_handler({"body": json.dumps(vehicle())}, None)["body"])
    assert data["verdict"] == "not_allowed"
    assert data["explanation"].startswith("Not allowed under Stage 3.")


def test_stage_falls_back_to_seed(monkeypatch):
    monkeypatch.setattr(app, "table", MagicMock(side_effect=RuntimeError("unreachable")))
    assert app.current_stage() == json.loads((ROOT / "data/grap_state.json").read_text())["stage"]


def test_stage_from_dynamodb(monkeypatch):
    fake = MagicMock()
    fake.return_value.get_item.return_value = {"Item": {"stage": 4}}
    monkeypatch.setattr(app, "table", fake)
    assert app.current_stage() == 4


GOODS = vehicle("goods")  # diesel BS-IV in Delhi


@pytest.mark.parametrize("extra,stage,expected,rule_id", [
    # Stage III item 5: Delhi-registered MGV
    ({"goods_class": "MGV", "registered_in": "delhi"}, 3, "not_allowed", "S3-VEH-03"),
    # Stage III items 6-7: outside-registered MGV / LGV entering Delhi
    ({"goods_class": "MGV", "registered_in": "outside"}, 3, "not_allowed", "S3-VEH-04"),
    ({"goods_class": "LGV", "registered_in": "outside"}, 3, "not_allowed", "S3-VEH-05"),
    # LGVs registered in Delhi are not named in Stage III
    ({"goods_class": "LGV", "registered_in": "delhi"}, 3, "allowed", None),
    # HGVs have no Stage III rule; Stage IV items 1-2
    ({"goods_class": "HGV", "registered_in": "outside"}, 3, "allowed", None),
    ({"goods_class": "HGV", "registered_in": "outside"}, 4, "not_allowed", "S4-VEH-01A"),
    ({"goods_class": "HGV", "registered_in": "delhi"}, 4, "not_allowed", "S4-VEH-01A"),
    ({"goods_class": "HGV"}, 4, "not_allowed", "S4-VEH-01A"),
    ({"goods_class": "HGV", "bs_norm": "BS-VI"}, 4, "allowed", None),
    ({"goods_class": "HGV", "fuel": "cng"}, 4, "allowed", None),
    ({"goods_class": "HGV", "fuel": "electric"}, 4, "allowed", None),
    ({"goods_class": "HGV", "fuel": "petrol", "bs_norm": "BS-VI"}, 4, "not_allowed", "S4-VEH-01B"),
    # outside Delhi none of the truck rules apply
    ({"goods_class": "MGV", "registered_in": "outside", "district": "Ghaziabad"}, 4, "allowed", None),
])
def test_trucks(extra, stage, expected, rule_id, monkeypatch):
    data = call(GOODS | extra, stage, monkeypatch)[1]
    assert data["verdict"] == expected
    if rule_id:
        assert data["rule_id"] == rule_id


@pytest.mark.parametrize("extra,field", [
    ({}, "goods_class"),
    ({"goods_class": "MGV"}, "registered_in"),
    ({"registered_in": "outside"}, "goods_class"),
])
def test_trucks_missing_field_names_it(extra, field, monkeypatch):
    data = call(GOODS | extra, 3, monkeypatch)[1]
    assert data["verdict"] == "check_exemptions"
    assert field in data["missing_fields"]
    assert field not in data["explanation"]


@pytest.mark.parametrize("extra,stage,expected", [
    ({"interstate_bus": True}, 1, "not_allowed"),
    ({"interstate_bus": True, "fuel": "petrol", "bs_norm": "BS-VI"}, 1, "not_allowed"),
    ({"interstate_bus": True, "bs_norm": "BS-VI"}, 1, "allowed"),
    ({"interstate_bus": True, "fuel": "cng"}, 4, "allowed"),
    ({"interstate_bus": True, "fuel": "electric"}, 4, "allowed"),
    ({"interstate_bus": False}, 4, "allowed"),
])
def test_buses(extra, stage, expected, monkeypatch):
    data = call(vehicle("bus") | extra, stage, monkeypatch)[1]
    assert data["verdict"] == expected


def test_bus_missing_field_names_it(monkeypatch):
    data = call(vehicle("bus"), 1, monkeypatch)[1]
    assert data["verdict"] == "check_exemptions" and data["missing_fields"] == ["interstate_bus"]


@pytest.mark.parametrize("body", [
    vehicle(essential_goods=True), vehicle(bs_norm="BS-VI", essential_goods=True),
    GOODS | {"goods_class": "MGV", "registered_in": "delhi", "essential_goods": True},
])
def test_essential_goods_never_changes_verdict(body, monkeypatch):
    with_flag = call(body, 3, monkeypatch)[1]
    without = call({k: v for k, v in body.items() if k != "essential_goods"}, 3, monkeypatch)[1]
    assert with_flag["verdict"] == without["verdict"]
    assert "No essential-goods exemption in the revised GRAP schedule (29.09.2026)" in with_flag["explanation"]
    assert "No essential-goods" not in without["explanation"]


@pytest.mark.parametrize("extra", [{"goods_class": "truck"}, {"registered_in": "Delhi"},
                                   {"interstate_bus": "yes"}, {"interstate_bus": 1}])
def test_invalid_optional_fields_are_400(extra, monkeypatch):
    assert call(GOODS | extra, 3, monkeypatch)[0] == 400


def test_optional_null_means_unknown(monkeypatch):
    data = call(GOODS | {"goods_class": None, "registered_in": None, "interstate_bus": None}, 3, monkeypatch)[1]
    assert data["verdict"] == "check_exemptions"


def outlook(body, stage, monkeypatch):
    data = call(body, stage, monkeypatch, llm_text="This vehicle is fully allowed at every stage.")[1]
    return data["verdict"], {o["stage"]: (o["verdict"], o["rule_id"], o["citation"]["page"]) for o in data["outlook"]}


def test_outlook_bs4_diesel_car(monkeypatch):
    today, ahead = outlook(vehicle(), 2, monkeypatch)
    assert today == "allowed"
    assert ahead == {3: ("not_allowed", "S3-VEH-02", 24), 4: ("not_allowed", "S3-VEH-02", 24)}


def test_outlook_bs6_diesel_car(monkeypatch):
    today, ahead = outlook(vehicle(bs_norm="BS-VI"), 1, monkeypatch)
    assert today == "allowed" and set(ahead) == {2, 3, 4}
    assert all(verdict == "allowed" for verdict, _, _ in ahead.values())


def test_outlook_outside_hgv(monkeypatch):
    truck = GOODS | {"goods_class": "HGV", "registered_in": "outside"}
    today, ahead = outlook(truck, 2, monkeypatch)
    assert today == "allowed"
    assert ahead[3][0] == "allowed"
    assert ahead[4] == ("not_allowed", "S4-VEH-01A", 27)


@pytest.mark.parametrize("stage", [1, 2, 3, 4])
def test_outlook_covers_every_higher_stage(stage, monkeypatch):
    data = call(vehicle(), stage, monkeypatch)[1]
    assert [o["stage"] for o in data["outlook"]] == list(range(stage + 1, 5))
    for o in data["outlook"]:
        assert set(o) == {"stage", "verdict", "rule_id", "citation"}
        assert o["verdict"] == app.decide(vehicle(), o["stage"])[0]


def test_allowed_today_quotes_higher_stage_clause(monkeypatch):
    data = call(vehicle(), 2, monkeypatch, llm_text="This vehicle is fully allowed.")[1]
    assert data["verdict"] == "allowed"
    clause = next(r for r in RULES if r["rule_id"] == "S3-VEH-02")["text_en"]
    assert data["explanation"].startswith(f"Allowed today (Stage 2). If Stage 3 is invoked: “{clause}”")
    assert data["explanation_hi"].startswith(f"आज अनुमति है (चरण 2)। यदि चरण 3 लागू होता है: “{clause}”")
    assert (data["rule_id"], data["citation"]["page"]) == ("S3-VEH-02", 24)


def test_allowed_today_truck_quotes_stage_4(monkeypatch):
    truck = GOODS | {"goods_class": "HGV", "registered_in": "outside"}
    data = call(truck, 2, monkeypatch)[1]
    assert data["explanation"].startswith("Allowed today (Stage 2). If Stage 4 is invoked: “Stop entry of trucks")
    assert "LNG / CNG / इलेक्ट्रिक / BS-VI" in data["explanation_hi"]
    assert (data["rule_id"], data["citation"]["page"]) == ("S4-VEH-01A", 27)


@pytest.mark.parametrize("body,stage", [(vehicle(bs_norm="BS-VI"), 1), (vehicle(fuel="electric"), 3),
                                        (vehicle(district="other"), 4)])
def test_allowed_at_every_stage(body, stage, monkeypatch):
    data = call(body, stage, monkeypatch, llm_text="LLM: this vehicle is banned.")[1]
    assert data["verdict"] == "allowed"
    assert data["explanation"].startswith(
        "No GRAP restriction applies to this vehicle at any stage (revised schedule, 29.09.2026).")
    assert data["explanation_hi"].startswith("संशोधित अनुसूची (29.09.2026) के तहत किसी भी चरण में")
    assert "LLM:" not in data["explanation"]
    assert (data["rule_id"], data["citation"]["page"]) == ("NONE", 24)


def test_allowed_with_only_unknowns_ahead_keeps_plain_sentence(monkeypatch):
    data = call(GOODS, 2, monkeypatch)[1]  # goods_class unknown: stage 3+ only check_exemptions
    assert data["verdict"] == "allowed"
    assert data["explanation"].startswith("Allowed: no rule up to Stage 2")


def test_hindi_exemption_matches_rule(monkeypatch):
    car = call(vehicle(), 3, monkeypatch)[1]
    truck = call(GOODS | {"goods_class": "HGV"}, 4, monkeypatch)[1]
    assert "दिव्यांग" in car["explanation_hi"] and "दिव्यांग" not in truck["explanation_hi"]


def test_advisories_are_structured_not_in_explanation(monkeypatch):
    data = call(vehicle(), 2, monkeypatch)[1]
    assert [a["rule_id"] for a in data["advisories"]] == ["S1-VEH-01", "S1-VEH-03", "S2-VEH-01"]
    assert data["advisories"][0] == {"text_en": "Keep a valid PUC certificate; visibly polluting vehicles can be impounded.",
                                     "text_hi": "वैध PUC प्रमाणपत्र रखें; साफ़ धुआँ छोड़ते वाहन ज़ब्त हो सकते हैं।",
                                     "rule_id": "S1-VEH-01", "page": 14}
    for a in data["advisories"]:
        assert a["text_en"] not in data["explanation"] and a["text_hi"] not in data["explanation_hi"]
    assert data["missing_fields"] == []


def test_advisories_kept_when_not_allowed(monkeypatch):
    data = call(vehicle(), 3, monkeypatch)[1]
    assert data["verdict"] == "not_allowed"
    assert "S1-VEH-01" in [a["rule_id"] for a in data["advisories"]]
    assert "PUC" not in data["explanation"]


def test_explanation_keeps_rule_conditions(monkeypatch):
    data = call(vehicle("bus", interstate_bus=True), 1, monkeypatch)[1]
    assert "Applies only to inter-city/inter-state buses" in data["explanation"]
