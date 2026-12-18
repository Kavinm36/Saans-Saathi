"""Vehicle questions go to the deterministic rules engine. Regex parses the (English) question;
the LLM never picks a verdict."""
import itertools
import re
from typing import Any

from vehicle.app import EXEMPTION_HI, NEVER_EN, NEVER_HI, VERDICT_EN, VERDICT_HI, cite, pdf_url
from vehicle.engine import CHOICES, DATA, decide

# first match wins, so specific names come before general ones (Noida before Delhi, taxi before car)
FIELDS: dict[str, list[tuple[str, str]]] = {
    "vehicle_type": [("two_wheeler", r"two[- ]?wheelers?|bikes?|scooters?|motorcycles?"),
                     ("taxi", r"taxis?|cabs?"), ("bus", r"bus|buses"),
                     ("goods", r"trucks?|lorry|lorries|goods vehicles?|goods carriers?|[lmh]gvs?"),
                     ("car", r"cars?")],
    "fuel": [("diesel", r"diesel"), ("petrol", r"petrol|gasoline"), ("cng", r"cng"),
             ("electric", r"electric|evs?")],
    "bs_norm": [("BS-III", r"bs[- ]?(iii|3)"), ("BS-IV", r"bs[- ]?(iv|4)"), ("BS-VI", r"bs[- ]?(vi|6)")],
    "district": [("Gautam Budh Nagar", r"(greater )?noida|gautam budh?a? nagar"),
                 ("Gurugram", r"gurugram|gurgaon"), ("Faridabad", r"faridabad"),
                 ("Ghaziabad", r"ghaziabad"), ("Sonipat", r"sonipat|sonepat"), ("Delhi", r"delhi")],
}
STAGE = re.compile(r"\b(?:stage|grap)[- ]?(iv|iii|ii|i|[1-4])\b", re.I)
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
SHORT_EN = {"allowed": "allowed", "not_allowed": "not allowed", "check_exemptions": "check exemptions"}
SHORT_HI = {"allowed": "अनुमति है", "not_allowed": "अनुमति नहीं", "check_exemptions": "छूट जाँचें"}


def find(pattern: str, text: str) -> bool:
    return re.search(rf"\b(?:{pattern})\b", text, re.I) is not None


def parse(question: str) -> dict[str, Any]:
    found = {k: next((v for v, p in options if find(p, question)), None) for k, options in FIELDS.items()}
    vehicle = {k: v for k, v in found.items() if v}
    if find(r"[lmh]gv", question):
        vehicle["goods_class"] = re.search(r"\b([lmh])gv", question, re.I).group(1).upper() + "GV"
    elif find(r"trucks?", question):  # the schedule reads "trucks i.e. Heavy Goods Vehicles (HGVs)"
        vehicle["goods_class"] = "HGV"
    if find(r"from outside|registered outside|outside[- ]registered|non[- ]delhi", question):
        vehicle["registered_in"] = "outside"
    if find(r"inter[- ]?(state|city)", question):
        vehicle["interstate_bus"] = True
    return vehicle


def asked_stage(question: str) -> int | None:
    match = STAGE.search(question)
    return None if not match else int(ROMAN.get(match.group(1).lower(), match.group(1)))


def clause_lines(rule: dict[str, Any]) -> tuple[list[str], list[str]]:
    english = [f"Rule text: “{rule['text_en']}”"] + [f"Exemption: {e}" for e in rule["exemptions"]]
    hindi = [f"नियम का मूल पाठ (अंग्रेज़ी): “{rule['text_en']}”"]
    hindi += [next(v for k, v in EXEMPTION_HI.items() if e.startswith(k)) for e in rule["exemptions"]]
    return english, hindi


def route(question_en: str, current: int) -> dict[str, Any] | None:
    """Rules-engine answer for a vehicle question, or None if it is not one."""
    vehicle = parse(question_en)
    if "vehicle_type" not in vehicle:
        return None
    stage = asked_stage(question_en) or current
    missing = [k for k in CHOICES if k not in vehicle]
    variants = [{**vehicle, **dict(zip(missing, values))}
                for values in itertools.product(*(CHOICES[k] for k in missing))]
    results = [decide(v, stage) for v in variants]
    verdicts = {r[0] for r in results}
    url = pdf_url(DATA["order"]["file"])
    head_en = f"Stage {stage}" + (" (in force today)" if stage == current else " (if invoked)")
    head_hi = f"चरण {stage}" + (" (आज लागू)" if stage == current else " (लागू होने पर)")

    if len(verdicts) == 1:
        verdict, rules, unknown = results[0]
        english = [f"{head_en}: {VERDICT_EN[verdict].format(stage=stage)}"]
        hindi = [f"{head_hi}: {VERDICT_HI[verdict].format(stage=stage)}"]
        cited = rules
        if verdict == "allowed":
            later = next(((s, r[1][0]) for s in range(stage + 1, 5)
                          for r in [decide(v, s) for v in variants] if r[0] != "allowed"), None)
            if later is None:
                english, hindi, cited = [NEVER_EN], [NEVER_HI], []
            else:
                english.append(f"If Stage {later[0]} is invoked, this rule applies:")
                hindi.append(f"यदि चरण {later[0]} लागू होता है, तो यह नियम लागू होगा:")
                cited = [later[1]]
        if cited:
            more_en, more_hi = clause_lines(cited[0])
            english += more_en
            hindi += more_hi
        if unknown:
            english.append("Depends on: " + ", ".join(unknown) + ". Use “Check my vehicle” to add it.")
            hindi.append("यह इन पर निर्भर है: " + ", ".join(unknown) + "। “वाहन जाँचें” में यह जोड़ें।")
        citation = cite(cited, url, DATA["general"]["vehicle_page"] if not cited else None)["citation"]
        return {"mode": "rules", "en": " ".join(english), "hi": " ".join(hindi), "citations": [citation]}

    if len(missing) == 1:  # one unknown detail: show the verdict for each value
        name = missing[0]
        english = [f"{head_en}: depends on {name}."] + [
            f"{v[name]}: {SHORT_EN[r[0]]}." for v, r in zip(variants, results)]
        hindi = [f"{head_hi}: यह {name} पर निर्भर है।"] + [
            f"{v[name]}: {SHORT_HI[r[0]]}।" for v, r in zip(variants, results)]
        # quote every distinct rule behind the verdicts, not only the first one
        rules = list({rule["rule_id"]: rule for r in results if r[0] != "allowed" for rule in r[1]}.values())
        for rule in rules:
            more_en, more_hi = clause_lines(rule)
            english += more_en
            hindi += more_hi
        return {"mode": "rules", "en": " ".join(english), "hi": " ".join(hindi),
                "citations": list({(c["order_no"], c["page"]): c for c in
                                   (cite([rule], url)["citation"] for rule in rules)}.values())}  # every quoted rule

    need = ", ".join(missing)
    return {"mode": "declined",
            "en": f"Not sure — the answer depends on your vehicle's {need}. Use “Check my vehicle”.",
            "hi": f"पक्का नहीं — जवाब आपके वाहन के {need} पर निर्भर है। “वाहन जाँचें” का उपयोग करें।",
            "citations": [cite([], url, DATA["general"]["vehicle_page"])["citation"]]}
