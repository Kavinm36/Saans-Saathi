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
    verdict, used = decide(sample, rule["stage"])
    if rule["effect"] == "advisory":
        assert verdict == "allowed" or rule not in used
    else:
        assert rule in used and verdict in (rule["effect"], "not_allowed")
    assert rule not in decide(sample, rule["stage"] - 1)[1]


@pytest.mark.parametrize("body,stage,expected", [
    (vehicle(district="other"), 4, "allowed"),
    (vehicle(fuel="electric"), 4, "allowed"),
    (vehicle(fuel="cng", vehicle_type="goods"), 4, "allowed"),
    (vehicle(bs_norm="BS-VI"), 4, "allowed"),
    (vehicle("goods", essential_goods=True), 3, "check_exemptions"),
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
