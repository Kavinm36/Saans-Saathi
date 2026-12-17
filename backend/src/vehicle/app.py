import json
import logging
import os
from typing import Any

import boto3
from botocore.config import Config

from common.ddb import table
from common.http import read_body, respond
from vehicle.engine import CHOICES, DATA, HERE, OPTIONAL, decide

log = logging.getLogger()
log.setLevel(logging.INFO)
FAST = Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 1})

VERDICT_EN = {
    "allowed": "Allowed: no rule up to Stage {stage} restricts this vehicle.",
    "not_allowed": "Not allowed under Stage {stage}.",
    "check_exemptions": "Check before driving: a Stage {stage} restriction may apply.",
}
ASK_EN = {"goods_class": "goods_class (LGV, MGV or HGV)", "registered_in": "registered_in (delhi or outside)",
          "interstate_bus": "interstate_bus (true if it is an inter-city/inter-state bus)"}
ASK_HI = {"goods_class": "वाहन श्रेणी (LGV, MGV या HGV)", "registered_in": "पंजीकरण (दिल्ली या बाहर)",
          "interstate_bus": "क्या यह अंतर-शहर/अंतर-राज्य बस है"}
NO_ESSENTIAL_EN = "No essential-goods exemption in the revised GRAP schedule (29.09.2026)."
NO_ESSENTIAL_HI = "संशोधित GRAP अनुसूची (29.09.2026) में आवश्यक सामान के लिए कोई छूट नहीं है।"
VERDICT_HI = {
    "allowed": "अनुमति है: चरण {stage} तक कोई नियम इस वाहन पर रोक नहीं लगाता।",
    "not_allowed": "चरण {stage} के तहत अनुमति नहीं है।",
    "check_exemptions": "चलाने से पहले जाँचें: चरण {stage} की एक पाबंदी लागू हो सकती है।",
}


def current_stage() -> int:
    try:
        return int(table("STATE_TABLE").get_item(Key={"id": "current"})["Item"]["stage"])
    except Exception as error:  # table unreachable or not seeded: use the packaged seed
        log.warning("grap_state unavailable, using seed file: %r", error)
        return int(json.loads((HERE / "grap_state.json").read_text(encoding="utf-8"))["stage"])


def reword(clause: str, language: str) -> str:
    """One plain sentence restating the clause, or "" if Bedrock is unavailable."""
    try:
        reply = boto3.client("bedrock-runtime", config=FAST).converse(
            modelId=os.environ["ANSWER_MODEL_ID"],
            system=[{"text": f"Restate the clause in one plain {language} sentence. Add no facts. "
                             "Do not say whether anyone's vehicle is allowed."}],
            messages=[{"role": "user", "content": [{"text": clause}]}],
            inferenceConfig={"maxTokens": 200, "temperature": 0},
        )
        return reply["output"]["message"]["content"][0]["text"].strip()
    except Exception as error:
        log.warning("reword failed: %r", error)
        return ""


def pdf_url(filename: str) -> str:
    try:
        return boto3.client("s3").generate_presigned_url(
            "get_object", ExpiresIn=3600,
            Params={"Bucket": os.environ["CORPUS_BUCKET"], "Key": f"raw/{filename}"})
    except Exception as error:
        log.warning("presign failed: %r", error)
        return ""


def explain(verdict: str, stage: int, rules: list[dict[str, Any]], missing: list[str]) -> tuple[str, str]:
    """Verdict sentence from the engine, then conditions; the LLM only restates the clause."""
    english = [VERDICT_EN[verdict].format(stage=stage)]
    hindi = [VERDICT_HI[verdict].format(stage=stage)]
    if missing:
        english.append("To decide, tell us " + " and ".join(ASK_EN[f] for f in missing) + ".")
        hindi.append("तय करने के लिए बताएँ: " + " और ".join(ASK_HI[f] for f in missing) + "।")
    if verdict == "not_allowed":
        english.append(reword(rules[0]["text_en"], "English"))
        hindi.append(reword(rules[0]["text_en"], "Hindi"))
        if rules[0]["exemptions"]:
            english.append("Exemption: " + " ".join(rules[0]["exemptions"]))
            hindi.append("छूट केवल दिव्यांग व्यक्तियों के निजी उपयोग के अनुकूलित वाहनों के लिए है।")
    if verdict != "allowed":  # exact clause, so the user never depends on a rewording
        english.append(f'Rule text: “{rules[0]["text_en"]}”')
        hindi.append(f'नियम का मूल पाठ (अंग्रेज़ी): “{rules[0]["text_en"]}”')
    english += dict.fromkeys(r["condition_en"] for r in rules if r["condition_en"])
    hindi += dict.fromkeys(r["condition_hi"] for r in rules if r["condition_hi"])
    return " ".join(filter(None, english)), " ".join(filter(None, hindi))


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = read_body(event)
    if body is None:
        return respond({"error": "invalid JSON body"}, 400)
    bad = [name for name, allowed in CHOICES.items() if body.get(name) not in allowed]
    # type check too: 1 == True in Python, but interstate_bus must be a JSON boolean
    bad += [name for name, allowed in OPTIONAL.items() if body.get(name) is not None
            and (body[name] not in allowed or type(body[name]) is not type(allowed[0]))]
    if not isinstance(body.get("essential_goods", False), bool):
        bad.append("essential_goods")
    if bad:
        return respond({"error": f"invalid or missing: {', '.join(bad)}"}, 400)

    stage = current_stage()
    verdict, rules, missing = decide(body, stage)
    explanation, explanation_hi = explain(verdict, stage, rules, missing)
    if body.get("essential_goods"):
        explanation += " " + NO_ESSENTIAL_EN
        explanation_hi += " " + NO_ESSENTIAL_HI
    url = pdf_url(DATA["order"]["file"])
    # what if the stage rises: same engine, every stage above today's
    outlook = [{"stage": s, "verdict": v, **cite(r, url)}
               for s in range(stage + 1, 5) for v, r, _ in [decide(body, s)]]
    log.info(json.dumps({"vehicle": body, "stage": stage, "verdict": verdict,
                         "rules": [r["rule_id"] for r in rules], "missing": missing,
                         "outlook": [o["verdict"] for o in outlook]}, ensure_ascii=False))
    return respond({
        "verdict": verdict,
        "stage": stage,
        **cite(rules, url),
        "explanation": explanation,
        "explanation_hi": explanation_hi,
        "outlook": outlook,
    })


def cite(rules: list[dict[str, Any]], url: str) -> dict[str, Any]:
    """rule_id + citation of the deciding rule (no rule: the schedule's general clause)."""
    order, top = DATA["order"], rules[0] if rules else None
    return {"rule_id": top["rule_id"] if top else "NONE",
            "citation": {"order_no": order["order_no"], "date": order["date"], "title": order["title"],
                         "page": top["source"]["page"] if top else DATA["general"]["page"], "url": url}}
