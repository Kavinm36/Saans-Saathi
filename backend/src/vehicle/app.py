import json
import logging
import os
from typing import Any

import boto3
from botocore.config import Config

from common.bedrock import DETERMINISTIC, NOVA_FIELDS
from common.ddb import table
from common.http import read_body, respond
from vehicle.engine import CHOICES, DATA, HERE, OPTIONAL, decide, matching

log = logging.getLogger()
log.setLevel(logging.INFO)
FAST = Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 1})

VERDICT_EN = {
    "allowed": "Allowed: no rule up to Stage {stage} restricts this vehicle.",
    "not_allowed": "Not allowed under Stage {stage}.",
    "check_exemptions": "Check before driving: a Stage {stage} restriction may apply.",
}
NEVER_EN = "No GRAP restriction applies to this vehicle at any stage (revised schedule, 29.09.2026)."
NEVER_HI = "संशोधित अनुसूची (29.09.2026) के तहत किसी भी चरण में इस वाहन पर GRAP की कोई पाबंदी नहीं है।"
EXEMPTION_HI = {  # keyed by the exemption's first words in grap_rules.json
    "Persons with Disabilities": "छूट: दिव्यांग व्यक्तियों के लिए विशेष रूप से अनुकूलित और केवल उनके निजी "
                                 "उपयोग वाले BS-III पेट्रोल / BS-IV डीज़ल वाहन चल सकते हैं।",
    "All LNG/ CNG": "छूट: LNG / CNG / इलेक्ट्रिक / BS-VI डीज़ल ट्रक दिल्ली में प्रवेश कर सकते हैं।",
}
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
            inferenceConfig={"maxTokens": 200, **DETERMINISTIC}, additionalModelRequestFields=NOVA_FIELDS,
        )
        return reply["output"]["message"]["content"][0]["text"].strip()
    except Exception as error:
        log.warning("reword failed: %r", error)
        return ""


def pdf_url(filename: str) -> str:
    try:
        region = os.environ.get("AWS_REGION", "ap-southeast-2")
        # regional endpoint + SigV4: the global endpoint answers a new bucket outside us-east-1 with 307
        return boto3.client("s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
                            config=Config(signature_version="s3v4")).generate_presigned_url(
            "get_object", ExpiresIn=3600,
            Params={"Bucket": os.environ["CORPUS_BUCKET"], "Key": f"raw/{filename}"})
    except Exception as error:
        log.warning("presign failed: %r", error)
        return ""


def clause(rule: dict[str, Any]) -> tuple[list[str], list[str]]:
    """LLM rewording (may be empty), exemption, then the exact clause so nobody depends on the rewording."""
    text = rule["text_en"]
    english, hindi = [reword(text, "English")], [reword(text, "Hindi")]
    for exemption in rule["exemptions"]:
        english.append("Exemption: " + exemption)
        hindi.append(next(v for k, v in EXEMPTION_HI.items() if exemption.startswith(k)))
    english.append(f"Rule text: “{text}”")
    hindi.append(f"नियम का मूल पाठ (अंग्रेज़ी): “{text}”")
    return english, hindi


def explain(verdict: str, stage: int, rules: list[dict[str, Any]],
            later: tuple[int, dict[str, Any]] | None, never: bool) -> tuple[str, str]:
    """Sentences fixed by the engine's verdicts; the LLM only restates clauses."""
    if later:
        english = [f"Allowed today (Stage {stage}). If Stage {later[0]} is invoked: “{later[1]['text_en']}”"]
        hindi = [f"आज अनुमति है (चरण {stage})। यदि चरण {later[0]} लागू होता है: “{later[1]['text_en']}”"]
    elif never:
        english, hindi = [NEVER_EN], [NEVER_HI]
    else:
        english = [VERDICT_EN[verdict].format(stage=stage)]
        hindi = [VERDICT_HI[verdict].format(stage=stage)]
    if verdict != "allowed" or later:
        more_en, more_hi = clause(later[1] if later else rules[0])
        if later:  # the exact clause is already in the first sentence
            more_en, more_hi = more_en[:-1], more_hi[:-1]
        english += more_en
        hindi += more_hi
    # conditions of the restricting rules only; advisory notes go to the "advisories" field
    restricting = [r for r in rules if r["effect"] != "advisory"]
    english += dict.fromkeys(r["condition_en"] for r in restricting if r["condition_en"])
    hindi += dict.fromkeys(r["condition_hi"] for r in restricting if r["condition_hi"])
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
    # what if the stage rises: same engine, every stage above today's
    ahead = [(s, *decide(body, s)) for s in range(stage + 1, 5)]
    later = next(((s, r[0]) for s, v, r, _ in ahead if v == "not_allowed"), None) if verdict == "allowed" else None
    never = verdict == "allowed" and all(v == "allowed" for _, v, _, _ in ahead)
    explanation, explanation_hi = explain(verdict, stage, rules, later, never)
    if body.get("essential_goods"):
        explanation += " " + NO_ESSENTIAL_EN
        explanation_hi += " " + NO_ESSENTIAL_HI
    url = pdf_url(DATA["order"]["file"])
    outlook = [{"stage": s, "verdict": v, **cite(r, url)} for s, v, r, _ in ahead]
    cited = cite([later[1]], url) if later else cite([], url, DATA["general"]["vehicle_page"]) if never \
        else cite(rules, url)
    log.info(json.dumps({"vehicle": body, "stage": stage, "verdict": verdict,
                         "rules": [r["rule_id"] for r in rules], "missing": missing,
                         "outlook": [o["verdict"] for o in outlook]}, ensure_ascii=False))
    return respond({
        "verdict": verdict,
        "stage": stage,
        **cited,
        "explanation": explanation,
        "explanation_hi": explanation_hi,
        "advisories": advisories(body, stage),
        "missing_fields": missing,
        "outlook": outlook,
    })


def advisories(vehicle: dict[str, Any], stage: int) -> list[dict[str, Any]]:
    """General advisory notes in force for this vehicle up to the current stage."""
    return [{"text_en": r["condition_en"], "text_hi": r["condition_hi"], "rule_id": r["rule_id"],
             "page": r["source"]["page"]}
            for r in sorted(matching(vehicle, stage), key=lambda r: r["rule_id"])
            if r["effect"] == "advisory" and r["condition_en"].strip() and r["condition_hi"].strip()]


def cite(rules: list[dict[str, Any]], url: str, page: int | None = None) -> dict[str, Any]:
    """rule_id + citation of the deciding rule (no rule: the given page, else the general clause)."""
    order, top = DATA["order"], rules[0] if rules else None
    return {"rule_id": top["rule_id"] if top else "NONE",
            "citation": {"order_no": order["order_no"], "date": order["date"], "title": order["title"],
                         "page": top["source"]["page"] if top else page or DATA["general"]["page"], "url": url}}
