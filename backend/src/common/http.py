import json
from typing import Any

DISCLAIMER = "Not legal advice. Official CAQM orders prevail."


def respond(body: dict[str, Any], status: int = 200) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def read_body(event: dict[str, Any]) -> dict[str, Any] | None:
    """Parsed JSON object body, or None if it is missing or malformed."""
    try:
        body = json.loads(event.get("body") or "")
    except ValueError:
        return None
    return body if isinstance(body, dict) else None
