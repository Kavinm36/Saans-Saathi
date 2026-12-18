"""Write data/rules/grap_rules.json (and the Lambda's copy) from the entries below.

text_en is copied from the revised schedule; the tests check it word for word against data/clean.
Edit here, then run: python scripts/build_rules.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = "2026-09-29_direction-104_revised-grap-schedule.pdf"
HVD = ["Delhi", "Gurugram", "Faridabad", "Ghaziabad", "Gautam Budh Nagar", "Sonipat"]
ALL_DISTRICTS = HVD + ["other"]
ALL_TYPES = ["car", "two_wheeler", "goods", "bus", "taxi"]
ALL_FUELS = ["petrol", "diesel", "cng", "electric"]
ALL_BS = ["BS-III", "BS-IV", "BS-VI"]
OLD = ["BS-III", "BS-IV"]
PWD = ("Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, "
       "provided that these are specifically adopted for them and are run only for their personal use.")
CLEAN_TRUCKS = "All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi."


def rule(rule_id, page, clause, effect, text_en, types, fuels=ALL_FUELS, bs=ALL_BS,
         districts=ALL_DISTRICTS, exemptions=(), needs_review=False, cond=("", ""), requires=None):
    return {
        "rule_id": rule_id, "stage": int(rule_id[1]), "category": "vehicles",
        "applies_to": {"vehicle_type": types, "fuel": fuels, "bs_norm": bs, "districts": districts},
        "requires": requires or {},
        "effect": effect, "exemptions": list(exemptions), "text_en": text_en,
        "condition_en": cond[0], "condition_hi": cond[1],
        "source": {"file": FILE, "page": page, "clause": clause}, "needs_review": needs_review,
    }


def diesel_and_petrol_trucks(rule_id, page, clause, text_en):
    """Stage IV entry ban: every HGV except LNG/CNG/electric/BS-VI diesel."""
    # p.27 item 1 has no registration condition (M-2 decision: literal reading, any registration)
    entry = ("Applies to all Heavy Goods Vehicles (HGVs) entering Delhi, whatever their registration.",
             "दिल्ली में प्रवेश करने वाले सभी भारी मालवाहक वाहनों (HGV) पर लागू, चाहे उनका पंजीकरण कहीं का भी हो।")
    hgv = {"goods_class": ["HGV"]}
    return [
        rule(f"{rule_id}A", page, clause, "not_allowed", text_en, ["goods"], ["diesel"], OLD, ["Delhi"],
             [CLEAN_TRUCKS], cond=entry, requires=hgv),
        rule(f"{rule_id}B", page, clause, "not_allowed", text_en, ["goods"], ["petrol"], districts=["Delhi"],
             exemptions=[CLEAN_TRUCKS], cond=entry, requires=hgv),
    ]


BUS = ("Applies only to inter-city/inter-state buses coming from Haryana, Uttar Pradesh, Rajasthan, "
       "Punjab, Himachal Pradesh, Madhya Pradesh, Uttarakhand or J&K.",
       "केवल हरियाणा, उत्तर प्रदेश, राजस्थान, पंजाब, हिमाचल, मध्य प्रदेश, उत्तराखंड या जम्मू-कश्मीर से "
       "आने वाली अंतर-शहर/अंतर-राज्य बसों पर लागू।")
BUS_TEXT = ("Do not permit inter-city/ inter-state buses from any city/ town of the states of Haryana, "
            "Uttar Pradesh, Rajasthan and also from the adjoining states of Punjab, Himachal Pradesh, "
            "Madhya Pradesh, Uttarakhand and J&K, other than EV / CNG / BS-VI Diesel, to ply in Delhi- NCR.")

RULES = [
    rule("S1-VEH-01", 14, "Stage I, 9", "advisory",
         "Strict vigilance and enforcement of PUC norms for vehicles and stop visibly polluting vehicles "
         "by impounding and / or levying maximum penalty.", ALL_TYPES,
         cond=("Keep a valid PUC certificate; visibly polluting vehicles can be impounded.",
               "वैध PUC प्रमाणपत्र रखें; साफ़ धुआँ छोड़ते वाहन ज़ब्त हो सकते हैं।")),
    rule("S1-VEH-02", 14, "Stage I, 10", "advisory",
         "Strictly enforce the Hon’ble Supreme Court’s order regarding diversion of non- destined truck "
         "traffic for Delhi, through Eastern and Western Peripheral Expressways.", ["goods"],
         cond=("Trucks not destined for Delhi must go via the Eastern/Western Peripheral Expressways.",
               "जिन ट्रकों की मंज़िल दिल्ली नहीं है, उन्हें पेरिफेरल एक्सप्रेसवे से जाना होगा।")),
    rule("S1-VEH-03", 15, "Stage I, 11", "advisory",
         "Strictly enforce NGT / Hon’ble Supreme Court orders regarding ban on plying of overaged diesel "
         "/ petrol vehicles and other restrictions as per extant statutes.", ALL_TYPES,
         ["petrol", "diesel"],
         cond=("Overaged diesel/petrol vehicles are banned under NGT/Supreme Court orders.",
               "NGT/सुप्रीम कोर्ट के आदेशों के तहत पुराने (अवधि पार) डीज़ल/पेट्रोल वाहन प्रतिबंधित हैं।")),
    rule("S1-VEH-04", 17, "Stage I, 19", "not_allowed", BUS_TEXT, ["bus"], ["diesel"], OLD,
         cond=BUS, requires={"interstate_bus": [True]}),
    rule("S1-VEH-05", 17, "Stage I, 19", "not_allowed", BUS_TEXT, ["bus"], ["petrol"],
         cond=BUS, requires={"interstate_bus": [True]}),
    rule("S1-VEH-06", 13, "Stage I, 1", "advisory",
         "transportation of C&D materials/ waste only in covered vehicles", ["goods"],
         cond=("Construction material and debris must be carried only in covered vehicles.",
               "निर्माण सामग्री और मलबा केवल ढके हुए वाहनों में ले जाएँ।")),
    rule("S2-VEH-01", 21, "Stage II, 5", "advisory",
         "Enhance vehicle parking fees to discourage private transport.", ["car", "two_wheeler"],
         cond=("Parking fees may be higher.", "पार्किंग शुल्क बढ़ सकता है।")),
    rule("S3-VEH-01", 24, "Stage III, 4", "not_allowed",
         "NCR State Govts. / GNCTD to impose strict restrictions on plying of BS III petrol and BS IV "
         "diesel or below standard Light Motor Vehicles (LMVs) (4 wheelers) in Delhi and in the High "
         "Vehicle Density (HVD) districts of Gurugram, Faridabad, Sonipat, Ghaziabad and Gautam Budha Nagar.",
         ["car", "taxi"], ["petrol"], ["BS-III"], HVD, [PWD]),
    rule("S3-VEH-02", 24, "Stage III, 4", "not_allowed",
         "NCR State Govts. / GNCTD to impose strict restrictions on plying of BS III petrol and BS IV "
         "diesel or below standard Light Motor Vehicles (LMVs) (4 wheelers) in Delhi and in the High "
         "Vehicle Density (HVD) districts of Gurugram, Faridabad, Sonipat, Ghaziabad and Gautam Budha Nagar.",
         ["car", "taxi"], ["diesel"], OLD, HVD, [PWD]),
    rule("S3-VEH-03", 24, "Stage III, 5", "not_allowed",
         "GNCTD to impose strict restrictions on plying of Delhi - registered diesel operated BS-IV and "
         "below standard Medium Goods Vehicles (MGVs), in Delhi.", ["goods"], ["diesel"], OLD, ["Delhi"],
         requires={"goods_class": ["MGV"], "registered_in": ["delhi"]},
         cond=("Applies to Delhi-registered Medium Goods Vehicles (MGVs).",
               "दिल्ली में पंजीकृत मध्यम मालवाहक वाहनों (MGV) पर लागू।")),
    rule("S3-VEH-04", 24, "Stage III, 6", "not_allowed",
         "GNCTD to not permit diesel operated BS-IV and below standard MGVs, registered outside Delhi, "
         "to enter Delhi.", ["goods"], ["diesel"], OLD, ["Delhi"],
         requires={"goods_class": ["MGV"], "registered_in": ["outside"]},
         cond=("Applies to MGVs registered outside Delhi that enter Delhi.",
               "दिल्ली के बाहर पंजीकृत MGV के दिल्ली में प्रवेश पर लागू।")),
    rule("S3-VEH-05", 25, "Stage III, 7", "not_allowed",
         "GNCTD to not permit diesel operated BS-IV and below standard Light Goods Vehicles (LGVs), "
         "registered outside Delhi, to enter Delhi.", ["goods"], ["diesel"], OLD, ["Delhi"],
         requires={"goods_class": ["LGV"], "registered_in": ["outside"]},
         cond=("Applies to LGVs registered outside Delhi that enter Delhi.",
               "दिल्ली के बाहर पंजीकृत LGV के दिल्ली में प्रवेश पर लागू।")),
    rule("S3-VEH-06", 23, "Stage III, 1(i)", "advisory",
         "Movement of vehicles carrying construction materials or C&D waste on unpaved roads.", ["goods"],
         cond=("Carrying construction material or debris on unpaved roads is restricted.",
               "कच्ची सड़कों पर निर्माण सामग्री या मलबा ढोना प्रतिबंधित है।")),
    *diesel_and_petrol_trucks(
        "S4-VEH-01", 27, "Stage IV, 1",
        "Stop entry of trucks i.e. Heavy Goods Vehicles (HGVs) into Delhi. " + CLEAN_TRUCKS),
    rule("S4-VEH-02", 27, "Stage IV, 2", "not_allowed",
         "Enforce strict ban on plying of Delhi - registered diesel operated BS-IV and below standard "
         "HGVs in Delhi.", ["goods"], ["diesel"], OLD, ["Delhi"], [CLEAN_TRUCKS],
         requires={"goods_class": ["HGV"], "registered_in": ["delhi"]},
         cond=("Applies to Delhi-registered Heavy Goods Vehicles (HGVs).",
               "दिल्ली में पंजीकृत भारी मालवाहक वाहनों (HGV) पर लागू।")),
    rule("S4-VEH-03", 28, "Stage IV, 5", "advisory",
         "State Governments may consider additional emergency measures like closure of colleges/ "
         "educational institutions and closure of non-emergency commercial activities, permitting "
         "running of vehicles on odd-even basis of registration numbers etc.", ALL_TYPES,
         cond=("The state government may introduce odd-even; check for a separate order.",
               "राज्य सरकार ऑड-ईवन लागू कर सकती है; अलग आदेश देखें।")),
]

DATA = {
    "schedule": "GRAP revised 29.09.2026 (Direction No. 104)",
    "order": {"order_no": "Direction No. 104 (F. No. A-110018/01/2021-CAQM)", "date": "2026-09-29",
              "title": "Revised Schedule of GRAP for NCR", "file": FILE},
    "general": {"page": 4, "vehicle_page": 24, "text_en": "The measures prescribed under the respective stages of GRAP shall "
                "be applicable as and when the respective stage is invoked through appropriate orders."},
    "rules": RULES,
}


def main() -> None:
    text = json.dumps(DATA, indent=2, ensure_ascii=False) + "\n"
    for path in (ROOT / "data/rules/grap_rules.json", ROOT / "backend/src/vehicle/grap_rules.json"):
        path.write_text(text, encoding="utf-8", newline="\n")
    state = ROOT / "data/grap_state.json"
    (ROOT / "backend/src/vehicle/grap_state.json").write_bytes(state.read_bytes())
    print(f"{len(RULES)} rules written")


if __name__ == "__main__":
    main()
