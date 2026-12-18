"""F. Exhaustive rules-engine check against an INDEPENDENT reference written from the PDF clauses.

Reference (Direction No. 104, revised GRAP schedule 29.09.2026):
  S1 p.17 item 19  inter-city/inter-state buses "other than EV / CNG / BS-VI Diesel" not to ply in Delhi-NCR
  S3 p.24 item 4   "BS III petrol and BS IV diesel or below standard" LMVs (4 wheelers), in Delhi + HVD districts
                   Gurugram, Faridabad, Sonipat, Ghaziabad, Gautam Budha Nagar
  S3 p.24 item 5   Delhi-registered diesel BS-IV and below MGVs, in Delhi
  S3 p.24 item 6   diesel BS-IV and below MGVs registered outside Delhi: not to enter Delhi
  S3 p.25 item 7   diesel BS-IV and below LGVs registered outside Delhi: not to enter Delhi
  S4 p.27 item 1   stop entry of HGVs into Delhi; "LNG/ CNG / Electric/ BS-VI diesel trucks" permitted
  S4 p.27 item 2   Delhi-registered diesel BS-IV and below HGVs, in Delhi
Higher stages include all lower-stage actions. A field left unknown (None) is resolved by trying every
value: one common verdict wins, otherwise "check_exemptions".

Reference interpretations (stated, not taken from the app):
  - car and taxi are LMVs (4 wheelers); two_wheeler, bus and goods are not covered by item 4.
  - district "other" is outside the six named districts: item 4 does not apply; item 19 ("Delhi-NCR")
    is applied there too, and disagreements that hinge on this are marked as interpretation.
  - items 5-7 and S4 items 1-2 are about plying in / entering Delhi, so they need district == Delhi.
  - S4 item 1 ("Stop entry of trucks i.e. Heavy Goods Vehicles (HGVs) into Delhi") has no registration condition.
    Default reading (ENTRY=any, the team's M-2 decision): every HGV in Delhi, Delhi-registered too, is stopped.
    Alternative (set env AUDIT_ENTRY=outside): only an HGV registered outside Delhi is "entering".

The deployed code is the system under test: the VehicleFunction package downloaded from Lambda runs
locally with Bedrock rewording switched off (the verdict never depends on it). A live sample through
POST /vehicle-check confirms the local package matches the endpoint.
"""
import itertools
import json
import os
import random
import sys
from pathlib import Path

from audit_common import OUT, calls_used, vehicle_check

sys.stdout.reconfigure(encoding="utf-8")
PACKAGE = Path(sys.argv[1])  # unzipped deployed VehicleFunction code
LIVE_SAMPLE = int(sys.argv[2]) if len(sys.argv) > 2 else 40
ENTRY = os.environ.get("AUDIT_ENTRY", "any")

TYPES = ["car", "two_wheeler", "goods", "bus", "taxi"]
FUELS = ["petrol", "diesel", "cng", "electric"]
NORMS = ["BS-III", "BS-IV", "BS-VI"]
DISTRICTS = ["Delhi", "Gurugram", "Faridabad", "Ghaziabad", "Gautam Budh Nagar", "Sonipat", "other"]
HVD = {"Delhi", "Gurugram", "Faridabad", "Ghaziabad", "Gautam Budh Nagar", "Sonipat"}
OPTIONS = {"goods_class": ["LGV", "MGV", "HGV"], "registered_in": ["delhi", "outside"], "interstate_bus": [True, False]}
LOW = {"BS-III", "BS-IV"}


def clauses(v: dict, stage: int) -> list[str]:
    """Clauses that forbid this fully known vehicle at this stage."""
    t, f, bs, d = v["vehicle_type"], v["fuel"], v["bs_norm"], v["district"]
    clean_bus = f in ("electric", "cng") or (f == "diesel" and bs == "BS-VI")
    clean_truck = clean_bus
    hit = []
    if stage >= 1 and t == "bus" and v["interstate_bus"] and not clean_bus:
        hit.append("S1 p17 item19")
    if stage >= 3:
        if t in ("car", "taxi") and d in HVD and ((f == "petrol" and bs == "BS-III") or (f == "diesel" and bs in LOW)):
            hit.append("S3 p24 item4")
        if t == "goods" and d == "Delhi" and f == "diesel" and bs in LOW:
            if v["goods_class"] == "MGV" and v["registered_in"] == "delhi":
                hit.append("S3 p24 item5")
            if v["goods_class"] == "MGV" and v["registered_in"] == "outside":
                hit.append("S3 p24 item6")
            if v["goods_class"] == "LGV" and v["registered_in"] == "outside":
                hit.append("S3 p25 item7")
    if stage >= 4 and t == "goods" and d == "Delhi" and v["goods_class"] == "HGV":
        if (ENTRY == "any" or v["registered_in"] == "outside") and not clean_truck:
            hit.append("S4 p27 item1")
        if v["registered_in"] == "delhi" and f == "diesel" and bs in LOW:
            hit.append("S4 p27 item2")
    return hit


def relevant(v: dict) -> list[str]:
    need = []
    if v["vehicle_type"] == "goods":
        need += ["goods_class", "registered_in"]
    if v["vehicle_type"] == "bus":
        need += ["interstate_bus"]
    return need


def reference(v: dict, stage: int) -> tuple[str, list[str]]:
    unknown = [k for k in relevant(v) if v.get(k) is None]
    outcomes = []
    for values in itertools.product(*(OPTIONS[k] for k in unknown)):
        full = {**v, **dict(zip(unknown, values))}
        hit = clauses(full, stage)
        outcomes.append(("not_allowed" if hit else "allowed", hit))
    verdicts = {o[0] for o in outcomes}
    if len(verdicts) == 1:
        return verdicts.pop(), sorted({c for o in outcomes for c in o[1]})
    return "check_exemptions", sorted({c for o in outcomes for c in o[1]})


def deployed():
    sys.path.insert(0, str(PACKAGE))
    from vehicle import app  # the deployed package, not backend/
    app.reword = lambda *a, **k: ""
    app.pdf_url = lambda f: "u"
    app.advisories = lambda *a, **k: []

    def run(body: dict, stage: int) -> dict:
        app.current_stage = lambda: stage
        return json.loads(app.lambda_handler({"body": json.dumps(body)}, None)["body"])
    return run


def combos():
    for t, f, bs, d in itertools.product(TYPES, FUELS, NORMS, DISTRICTS):
        for gc, reg, ib in itertools.product([*OPTIONS["goods_class"], None], [*OPTIONS["registered_in"], None],
                                             [*OPTIONS["interstate_bus"], None]):
            body = {"vehicle_type": t, "fuel": f, "bs_norm": bs, "district": d, "essential_goods": False}
            for k, val in (("goods_class", gc), ("registered_in", reg), ("interstate_bus", ib)):
                if val is not None:
                    body[k] = val
            yield body


def main() -> int:
    run = deployed()
    results, disagreements = [], []
    for body in combos():
        out = run(body, 1)  # stage 1 + outlook for 2, 3, 4
        app_by_stage = {1: (out["verdict"], out["rule_id"])}
        app_by_stage.update({o["stage"]: (o["verdict"], o.get("rule_id")) for o in out["outlook"]})
        v = {**{k: None for k in OPTIONS}, **body}
        for stage in (1, 2, 3, 4):
            ref, why = reference(v, stage)
            got, rule_id = app_by_stage[stage]
            results.append((stage, ref == got))
            if ref != got:
                disagreements.append({"body": body, "stage": stage, "reference": ref, "reference_clauses": why,
                                      "app": got, "app_rule_id": rule_id, "missing_fields": out["missing_fields"]})
    total = len(results)
    ok = sum(r[1] for r in results)
    print(f"F local (deployed package): {ok}/{total} stage-verdicts agree, {len(disagreements)} disagreements")

    # live sample: same bodies through the real endpoint (stage 2 + outlook 3, 4) vs the local package
    random.seed(7)
    pool = list(combos())
    sample = [d["body"] for d in disagreements[:10]] + random.sample(pool, max(0, LIVE_SAMPLE - 10))
    live = []
    for body in sample[:LIVE_SAMPLE]:
        data, _ = vehicle_check(body)
        local = run(body, 2)
        same = (data["verdict"], [o["verdict"] for o in data["outlook"]]) == \
               (local["verdict"], [o["verdict"] for o in local["outlook"]])
        live.append({"body": body, "live": data["verdict"], "live_outlook": [o["verdict"] for o in data["outlook"]],
                     "local": local["verdict"], "same": same})
    print(f"F live sample: {sum(x['same'] for x in live)}/{len(live)} match the local package; "
          f"calls used {calls_used()}/400")
    (OUT / ("f_rules.json" if ENTRY == "any" else "f_rules_entry_outside.json")).write_text(json.dumps({"total": total, "agree": ok, "disagreements": disagreements,
                                                  "live_sample": live}, indent=1, ensure_ascii=False),
                                      encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
