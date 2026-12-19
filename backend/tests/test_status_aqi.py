import json
import urllib.error
import urllib.request
from decimal import Decimal
from unittest.mock import MagicMock

import boto3
import pytest

from aqi_ingest import app as ingest
from status import app as status

TS = "18-12-2026 01:00:00"


def rows(station: str, **values: str) -> list[dict]:
    return [{"station": station, "pollutant_id": k.replace("PM25", "PM2.5"), "avg_value": v, "last_update": TS}
            for k, v in values.items()]


GOOD = rows("A", PM25="315", PM10="211", CO="45", SO2="NA") + rows("B", PM10="193", CO="83", NO2="63")


def city(count: int) -> list[dict]:
    """`count` valid stations, alternating AQI 315 and 193 (mean 254 when even)."""
    return [row for i in range(count)
            for row in rows(f"S{i}", PM25="315" if i % 2 == 0 else "193", PM10="150", CO="45")]


@pytest.fixture
def store(monkeypatch):
    """In-memory aqi_readings behind the real handlers."""
    items: dict[str, dict] = {}
    table = MagicMock()
    table.put_item.side_effect = lambda Item: items.__setitem__(
        Item["ts"], {k: Decimal(v) if isinstance(v, int) else v for k, v in Item.items()})
    table.query.side_effect = lambda **k: {"Items": [items[t] for t in sorted(items, reverse=True)][:k["Limit"]]}
    monkeypatch.setattr(ingest, "table", lambda _: table)
    monkeypatch.setattr(status, "table", lambda _: table)
    return items


def get_status() -> dict:
    return json.loads(status.lambda_handler({}, None)["body"])


def test_reading_is_mean_of_station_maxima():
    assert ingest.reading(GOOD) == {"city": "Delhi", "ts": "2026-12-18T01:00:00+05:30", "value": 254,
                                    "category": "Poor", "station_count": 2}


def test_station_needs_three_pollutants_and_a_pm_value():
    weak = rows("two only", PM25="400", CO="10") + rows("no PM", CO="90", NO2="90", SO2="90")
    assert ingest.reading(GOOD + weak)["station_count"] == 2
    assert ingest.reading(weak) is None


@pytest.mark.parametrize("value, name", [(50, "Good"), (51, "Satisfactory"), (200, "Moderate"), (300, "Poor"),
                                         (400, "Very Poor"), (401, "Severe")])
def test_category_bands(value, name):
    assert ingest.category(value) == name


def test_fetch_sends_a_user_agent(monkeypatch):
    ssm = MagicMock()
    ssm.get_parameter.return_value = {"Parameter": {"Value": "k\n"}}
    monkeypatch.setattr(boto3, "client", lambda *a, **k: ssm)
    opened = MagicMock()
    opened.return_value.__enter__.return_value.read.return_value = json.dumps({"records": GOOD})
    monkeypatch.setattr(urllib.request, "urlopen", opened)
    assert ingest.fetch() == GOOD
    request = opened.call_args.args[0]
    assert request.get_header("User-agent") and "api-key=k&" in request.full_url


def test_failed_fetch_keeps_last_good_reading(store, monkeypatch):
    monkeypatch.setattr(ingest, "fetch", lambda: city(20))
    assert ingest.lambda_handler({}, None)["written"] == 1
    before = get_status()["aqi"]
    assert before == {"value": 254, "category": "Poor", "updated_at": "2026-12-18T01:00:00+05:30",
                      "station_count": 20}

    monkeypatch.setattr(ingest, "fetch", MagicMock(side_effect=TimeoutError("data.gov.in down")))
    with pytest.raises(TimeoutError):
        ingest.lambda_handler({}, None)
    assert get_status()["aqi"] == before


@pytest.mark.parametrize("records, stations", [([], 0), (city(19), 19), (rows("dead", PM25="NA", CO="NA"), 0)])
def test_too_few_valid_stations_is_a_soft_skip(store, monkeypatch, caplog, records, stations):
    monkeypatch.setattr(ingest, "fetch", lambda: city(20))
    assert ingest.lambda_handler({}, None)["written"] == 1  # 20 is enough
    before = get_status()["aqi"]

    caplog.clear()
    monkeypatch.setattr(ingest, "fetch", lambda: records)
    skipped = {"written": 0, "records": len(records), "stations": stations}
    assert ingest.lambda_handler({}, None) == skipped  # no raise, so Lambda does not retry
    warnings = [json.loads(r.getMessage()) for r in caplog.records if r.levelname == "WARNING"]
    assert [(w["records"], w["stations"]) for w in warnings] == [(len(records), stations)]
    assert get_status()["aqi"] == before


@pytest.mark.parametrize("failure", [
    {"side_effect": urllib.error.HTTPError("https://api.data.gov.in", 403, "Forbidden", {}, None)},
    {"body": {"error": "Key not authorised"}},  # 200 without "records"
])
def test_real_failures_still_raise(store, monkeypatch, failure):
    ssm = MagicMock()
    ssm.get_parameter.return_value = {"Parameter": {"Value": "bad"}}
    monkeypatch.setattr(boto3, "client", lambda *a, **k: ssm)
    opened = MagicMock(side_effect=failure.get("side_effect"))
    opened.return_value.__enter__.return_value.read.return_value = json.dumps(failure.get("body"))
    monkeypatch.setattr(urllib.request, "urlopen", opened)
    with pytest.raises((urllib.error.HTTPError, KeyError)):
        ingest.lambda_handler({}, None)
    assert store == {}


@pytest.mark.parametrize("values, expected", [([300, 305], "steady"), ([300, 340], "rising"),
                                              ([340, 300], "falling"), ([300], "steady"),
                                              ([100, 300, 300, 300, 300, 300, 300], "steady")])
def test_trend_uses_last_six(store, values, expected):
    for hour, value in enumerate(values):
        store[f"2026-12-18T0{hour}:00:00+05:30"] = {"value": value, "category": "Poor", "station_count": 1,
                                                    "ts": f"2026-12-18T0{hour}:00:00+05:30"}
    assert get_status()["trend"] == expected


def test_status_without_dynamodb_serves_seeded_stage_and_null_aqi():
    data = get_status()  # conftest makes every DynamoDB call fail
    assert (data["stage"], data["stage_name"], data["aqi"], data["trend"]) == (2, "Very Poor", None, "steady")
    assert (data["since"], data["order_no"]) == ("2026-11-02", "No.120017/27/GRAP/2021/CAQM-1675DT")
    assert (data["latest_order_no"], data["latest_order_date"]) == ("No.120017/27/GRAP/2021/CAQM-1690DT",
                                                                    "2026-11-17")
    assert data["order_url"] == "https://signed.example/raw.pdf"
