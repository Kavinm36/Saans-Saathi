import logging
from typing import Any

log = logging.getLogger()
log.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    # G0 stub: G4 calls data.gov.in and writes to aqi_readings.
    log.info("aqi_ingest stub invoked")
    return {"written": 0}
