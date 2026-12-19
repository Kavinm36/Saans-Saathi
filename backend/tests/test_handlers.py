import json
from unittest.mock import MagicMock

from ask.app import lambda_handler as ask
from status.app import lambda_handler as status
from vehicle.app import lambda_handler as vehicle

CITATION_KEYS = {"order_no", "date", "title", "page", "url"}
VEHICLE = {"vehicle_type": "car", "fuel": "diesel", "bs_norm": "BS-IV",
           "district": "Gautam Budh Nagar", "essential_goods": False}


def event(path: str, body: dict | None = None) -> dict:
    return {"rawPath": path, "body": None if body is None else json.dumps(body)}


def body_of(response: dict, status_code: int = 200) -> dict:
    assert response["statusCode"] == status_code
    return json.loads(response["body"])


def test_status_keys():
    data = body_of(status(event("/status"), None))
    assert set(data) == {"stage", "stage_name", "since", "order_no", "order_url",
                         "latest_order_no", "latest_order_date", "aqi", "trend"}


def test_ask_keys():
    data = body_of(ask(event("/ask", {"question": "Can I drive my BS-IV diesel car in Delhi today?", "lang": "auto"}), None))
    assert set(data) == {"answer_id", "answer", "lang", "mode", "citations", "stage", "disclaimer"}
    assert data["mode"] in {"rules", "rag", "declined"}
    assert set(data["citations"][0]) == CITATION_KEYS
    assert set(data["stage"]) == {"stage", "since"}


def test_vehicle_keys():
    data = body_of(vehicle(event("/vehicle-check", VEHICLE), None))
    assert set(data) == {"verdict", "stage", "rule_id", "explanation", "explanation_hi", "citation",
                         "advisories", "missing_fields", "outlook"}
    assert data["verdict"] in {"allowed", "not_allowed", "check_exemptions"}
    assert set(data["citation"]) == CITATION_KEYS


def test_feedback(monkeypatch):
    fake = MagicMock()
    monkeypatch.setattr("ask.app.table", lambda name: fake if name == "FEEDBACK_TABLE" else None)
    payload = {"question": "q", "answer_id": "a1", "helpful": True}
    assert body_of(ask(event("/feedback", payload), None)) == {"ok": True}
    assert fake.put_item.call_count == 1
    item = fake.put_item.call_args.kwargs["Item"]
    assert set(item) == {"answer_id", "helpful", "question", "ts"}
    assert (item["answer_id"], item["helpful"], item["question"]) == ("a1", True, "q")
    assert item["ts"].endswith("+05:30")


def test_feedback_bad_input_is_400(monkeypatch):
    fake = MagicMock()
    monkeypatch.setattr("ask.app.table", lambda name: fake)
    for bad in ({"helpful": True}, {"answer_id": " ", "helpful": True}, {"answer_id": "a", "helpful": 1},
                {"answer_id": "a", "helpful": "yes"}, {"answer_id": "a", "helpful": False, "question": 5}):
        body_of(ask(event("/feedback", bad), None), 400)
    body_of(ask({"rawPath": "/feedback", "body": "{"}, None), 400)
    assert fake.put_item.call_count == 0


def test_bad_input_is_400():
    body_of(ask(event("/ask"), None), 400)
    body_of(ask(event("/ask", {"question": " "}), None), 400)
    body_of(vehicle(event("/vehicle-check", {"vehicle_type": "car"}), None), 400)
