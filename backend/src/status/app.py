from typing import Any

from common.http import respond


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    # G0 stub: sample data only. G4 reads DynamoDB.
    return respond({
        "stage": 2,
        "stage_name": "Very Poor",
        "since": "2026-11-02",
        "order_no": "SAMPLE-ORDER",
        "order_url": "https://example.com/sample.pdf",
        "aqi": {"value": 350, "category": "Very Poor",
                "updated_at": "2026-12-17T10:00:00+05:30", "station_count": 38},
        "trend": "steady",
    })
