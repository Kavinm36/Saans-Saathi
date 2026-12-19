"""Every 15 minutes: Delhi city AQI from the CPCB feed on data.gov.in into aqi_readings.

A failed fetch raises and writes nothing, so /status keeps the last good reading. The scheduler invokes
this Lambda asynchronously, and Lambda retries a failed asynchronous run twice. A feed that answers but
has fewer than MIN_STATIONS valid Delhi stations (none, or still loading) is an upstream gap, not a failure:
it is logged as a warning and not retried.
"""
import json
import logging
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

import boto3

from common.ddb import table

log = logging.getLogger()
log.setLevel(logging.INFO)

CITY = "Delhi"
MIN_STATIONS = 20  # a full feed has about 59; fewer would skew the city mean
URL = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69?"
BANDS = ((50, "Good"), (100, "Satisfactory"), (200, "Moderate"), (300, "Poor"), (400, "Very Poor"))


def fetch() -> list[dict[str, str]]:
    key = boto3.client("ssm").get_parameter(Name="/saans/datagov_key", WithDecryption=True)["Parameter"]["Value"]
    query = urllib.parse.urlencode({"api-key": key.strip(), "format": "json", "limit": 1000,
                                    "filters[city]": CITY})
    # data.gov.in never answers urllib's default User-Agent
    request = urllib.request.Request(URL + query, headers={"User-Agent": "aqi-client/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["records"]


def category(value: int) -> str:
    return next((name for top, name in BANDS if value <= top), "Severe")


def reading(records: list[dict[str, str]]) -> dict[str, Any] | None:
    """City AQI = mean of station AQIs. The feed gives sub-indices, so a station's AQI is its highest one.

    CPCB rule: a station counts only with 3 or more pollutants, one of them PM2.5 or PM10.
    None if no station counts.
    """
    stations: dict[str, dict[str, int]] = {}
    for r in records:
        if str(r["avg_value"]).isdigit():  # "NA" when the sensor is down
            stations.setdefault(r["station"], {})[r["pollutant_id"]] = int(r["avg_value"])
    values = [max(s.values()) for s in stations.values() if len(s) >= 3 and s.keys() & {"PM2.5", "PM10"}]
    if not values:
        return None
    value = round(sum(values) / len(values))
    updated = max(datetime.strptime(r["last_update"], "%d-%m-%Y %H:%M:%S") for r in records)
    return {"city": CITY, "ts": updated.isoformat() + "+05:30", "value": value,
            "category": category(value), "station_count": len(values)}


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    records = fetch()
    item = reading(records)
    stations = item["station_count"] if item else 0
    if stations < MIN_STATIONS:
        log.warning(json.dumps({"skipped": f"fewer than {MIN_STATIONS} valid stations", "city": CITY,
                                "records": len(records), "stations": stations}))
        return {"written": 0, "records": len(records), "stations": stations}
    table("AQI_TABLE").put_item(Item=item)  # same feed hour = same key, so a re-run is harmless
    log.info(json.dumps(item))
    return {"written": 1, "item": item}
