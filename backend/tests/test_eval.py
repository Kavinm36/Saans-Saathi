import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from run_eval import problems, vehicle_from  # noqa: E402


def test_vehicle_from_question():
    body, stage = vehicle_from("BS-III petrol car in Gurugram under Stage III — allowed?")
    assert (body["fuel"], body["bs_norm"], body["district"], stage) == ("petrol", "BS-III", "Gurugram", 3)
    body, stage = vehicle_from("Diesel truck entering Delhi from outside — Stage IV?")
    assert (body["vehicle_type"], body["district"], stage) == ("goods", "Delhi", 4)
    assert (body["goods_class"], body["registered_in"]) == ("HGV", "outside")


def test_scoring():
    row = {"expected_mode": "rag", "must_include": ["निर्माण", "Hybrid"], "expected_order_no": "A"}
    assert problems(row, "rag", "निर्माण hybrid", ["A"]) == []
    assert len(problems(row, "declined", "", [])) == 3
