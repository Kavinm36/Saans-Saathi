import uuid
from typing import Any

from common.http import DISCLAIMER, read_body, respond


def _ask(body: dict[str, Any]) -> dict[str, Any]:
    if not str(body.get("question") or "").strip():
        return respond({"error": "question is required"}, 400)
    # G0 stub: sample data only. G2 adds retrieval.
    return respond({
        "answer_id": str(uuid.uuid4()),
        "answer": "[SAMPLE] This is placeholder text, not real GRAP guidance.",
        "lang": "hi" if body.get("lang") == "hi" else "en",
        "mode": "rag",
        "citations": [{"order_no": "SAMPLE-ORDER", "date": "2026-11-02",
                       "title": "Sample citation", "page": 1,
                       "url": "https://example.com/sample.pdf"}],
        "stage": {"stage": 2, "since": "2026-11-02"},
        "disclaimer": DISCLAIMER,
    })


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = read_body(event)
    if body is None:
        return respond({"error": "invalid JSON body"}, 400)
    if str(event.get("rawPath", "")).endswith("/feedback"):
        # G0 stub: not stored yet.
        return respond({"ok": True})
    return _ask(body)
