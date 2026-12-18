import logging
from typing import Any

from boto3.dynamodb.conditions import Key

from aqi_ingest.app import CITY
from ask.app import state
from common.ddb import table
from common.http import respond
from vehicle.app import pdf_url

log = logging.getLogger()
log.setLevel(logging.INFO)

STAGE_NAMES = {1: "Poor", 2: "Very Poor", 3: "Severe", 4: "Severe+"}
TREND_MARGIN = 10  # AQI points; smaller moves over the last 6 readings are "steady"


def last_readings() -> list[dict[str, Any]]:
    """Up to 6 readings, newest first. Empty if there are none or the table is unreachable."""
    try:
        return table("AQI_TABLE").query(KeyConditionExpression=Key("city").eq(CITY),
                                        ScanIndexForward=False, Limit=6)["Items"]
    except Exception as error:  # the stage must still be served without AQI
        log.warning("aqi_readings unavailable: %r", error)
        return []


def trend(readings: list[dict[str, Any]]) -> str:
    change = int(readings[0]["value"]) - int(readings[-1]["value"]) if readings else 0
    return "rising" if change > TREND_MARGIN else "falling" if change < -TREND_MARGIN else "steady"


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    current, readings = state(), last_readings()  # golden rule 1: the stage never comes from the AQI
    aqi = None
    if readings:
        last = readings[0]
        aqi = {"value": int(last["value"]), "category": last["category"], "updated_at": last["ts"],
               "station_count": int(last["station_count"])}
    return respond({
        "stage": current["stage"],
        "stage_name": STAGE_NAMES[current["stage"]],
        "since": current["since"],
        "order_no": current["order_no"],
        "order_url": pdf_url(current["order_file"]),
        "latest_order_no": current.get("latest_order_no", current["order_no"]),
        "latest_order_date": current.get("latest_order_date", current["since"]),
        "aqi": aqi,
        "trend": trend(readings),
    })
