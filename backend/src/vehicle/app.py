from typing import Any

from common.http import read_body, respond

FIELDS = ("vehicle_type", "fuel", "bs_norm", "district")


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = read_body(event)
    if body is None or any(not body.get(f) for f in FIELDS):
        return respond({"error": f"required fields: {', '.join(FIELDS)}"}, 400)
    # G0 stub: sample data only. G3 adds the rules engine.
    return respond({
        "verdict": "check_exemptions",
        "stage": 2,
        "rule_id": "S2-SAMPLE",
        "explanation": "[SAMPLE] Placeholder, not a real verdict.",
        "explanation_hi": "[नमूना] यह असली निर्णय नहीं है।",
        "citation": {"order_no": "SAMPLE-ORDER", "date": "2026-11-02",
                     "title": "Sample citation", "page": 1,
                     "url": "https://example.com/sample.pdf"},
    })
