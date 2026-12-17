import json

from ask.app import lambda_handler as ask
from aqi_ingest.app import lambda_handler as aqi_ingest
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
    assert set(data) == {"stage", "stage_name", "since", "order_no", "order_url", "aqi", "trend"}
    assert set(data["aqi"]) == {"value", "category", "updated_at", "station_count"}


def test_ask_keys():
    data = body_of(ask(event("/ask", {"question": "क्या स्कूल खुले हैं?", "lang": "auto"}), None))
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


def test_feedback():
    payload = {"question": "q", "answer_id": "a1", "helpful": True}
    assert body_of(ask(event("/feedback", payload), None)) == {"ok": True}


def test_bad_input_is_400():
    body_of(ask(event("/ask"), None), 400)
    body_of(ask(event("/ask", {"question": " "}), None), 400)
    body_of(vehicle(event("/vehicle-check", {"vehicle_type": "car"}), None), 400)


def test_aqi_ingest_runs():
    assert aqi_ingest({}, None) == {"written": 0}
