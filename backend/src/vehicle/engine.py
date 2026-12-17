"""Deterministic GRAP vehicle verdicts. No AWS, no LLM."""
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
DATA: dict[str, Any] = json.loads((HERE / "grap_rules.json").read_text(encoding="utf-8"))

CHOICES = {
    "vehicle_type": ("car", "two_wheeler", "goods", "bus", "taxi"),
    "fuel": ("petrol", "diesel", "cng", "electric"),
    "bs_norm": ("BS-III", "BS-IV", "BS-VI"),
    "district": ("Delhi", "Gurugram", "Faridabad", "Ghaziabad", "Gautam Budh Nagar", "Sonipat", "other"),
}
# Optional: they only decide rules with a matching "requires"; absent (or null) means unknown.
OPTIONAL = {"goods_class": ("LGV", "MGV", "HGV"), "registered_in": ("delhi", "outside"),
            "interstate_bus": (True, False)}
KEYS = (("vehicle_type", "vehicle_type"), ("fuel", "fuel"), ("bs_norm", "bs_norm"), ("district", "districts"))


def unknown(rule: dict[str, Any], vehicle: dict[str, Any]) -> list[str]:
    """Optional fields this rule needs that the request left out."""
    return [field for field in rule["requires"] if vehicle.get(field) is None]


def matching(vehicle: dict[str, Any], stage: int) -> list[dict[str, Any]]:
    """Rules of this and every lower stage that fit the vehicle (unknown optional fields still fit)."""
    return [r for r in DATA["rules"]
            if r["stage"] <= stage
            and all(vehicle[k] in r["applies_to"][a] for k, a in KEYS)
            and all(vehicle.get(f) is None or vehicle[f] in allowed for f, allowed in r["requires"].items())]


def decide(vehicle: dict[str, Any], stage: int) -> tuple[str, list[dict[str, Any]], list[str]]:
    """(verdict, rules behind it with highest stage first, optional fields that would decide it).

    Advisory rules never change the verdict. essential_goods is not an input: the revised schedule
    has no such exemption.
    """
    matched = sorted(matching(vehicle, stage), key=lambda r: (-r["stage"], r["rule_id"]))
    restricting = [r for r in matched if r["effect"] == "not_allowed"]
    if definite := [r for r in restricting if not unknown(r, vehicle)]:
        return "not_allowed", definite, []
    if restricting:
        missing = list(dict.fromkeys(f for r in restricting for f in unknown(r, vehicle)))
        return "check_exemptions", restricting, missing
    return "allowed", sorted(matched, key=lambda r: r["rule_id"]), []
