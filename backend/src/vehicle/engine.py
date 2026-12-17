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


def matching(vehicle: dict[str, Any], stage: int) -> list[dict[str, Any]]:
    """Rules of this and every lower stage that fit the vehicle."""
    keys = (("vehicle_type", "vehicle_type"), ("fuel", "fuel"), ("bs_norm", "bs_norm"),
            ("district", "districts"))
    return [r for r in DATA["rules"]
            if r["stage"] <= stage and all(vehicle[k] in r["applies_to"][a] for k, a in keys)]


def decide(vehicle: dict[str, Any], stage: int) -> tuple[str, list[dict[str, Any]]]:
    """(verdict, rules behind it, highest stage first). Advisory rules never change the verdict.

    essential_goods is ignored on purpose: the revised schedule has no such exemption.
    """
    matched = sorted(matching(vehicle, stage), key=lambda r: -r["stage"])
    for effect in ("not_allowed", "check_exemptions"):
        if deciding := [r for r in matched if r["effect"] == effect]:
            return effect, deciding
    return "allowed", sorted(matched, key=lambda r: r["rule_id"])
