# Vehicle rules: hand-verify against the PDF

Source: `data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf` (PDF page numbers).
`advisory` rules never change a verdict. applies_to = types · fuels · BS norms · districts · then any optional field the rule requires.

| rule_id | stage | applies_to | effect | exemptions | page | needs_review |
|---|---|---|---|---|---|---|
| S1-VEH-01 | 1 | car/two_wheeler/goods/bus/taxi · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 14 | no |
| S1-VEH-02 | 1 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 14 | no |
| S1-VEH-03 | 1 | car/two_wheeler/goods/bus/taxi · petrol/diesel · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 15 | no |
| S1-VEH-04 | 1 | bus · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other · interstate_bus=True | not_allowed | - | 17 | no |
| S1-VEH-05 | 1 | bus · petrol · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other · interstate_bus=True | not_allowed | - | 17 | no |
| S1-VEH-06 | 1 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 13 | no |
| S2-VEH-01 | 2 | car/two_wheeler · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 21 | no |
| S3-VEH-01 | 3 | car/taxi · petrol · BS-III · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat | not_allowed | Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, provided that these are specifically adopted for them and are run only for their personal use. | 24 | no |
| S3-VEH-02 | 3 | car/taxi · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat | not_allowed | Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, provided that these are specifically adopted for them and are run only for their personal use. | 24 | no |
| S3-VEH-03 | 3 | goods · diesel · BS-III/BS-IV · Delhi · goods_class=MGV · registered_in=delhi | not_allowed | - | 24 | no |
| S3-VEH-04 | 3 | goods · diesel · BS-III/BS-IV · Delhi · goods_class=MGV · registered_in=outside | not_allowed | - | 24 | no |
| S3-VEH-05 | 3 | goods · diesel · BS-III/BS-IV · Delhi · goods_class=LGV · registered_in=outside | not_allowed | - | 25 | no |
| S3-VEH-06 | 3 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 23 | no |
| S4-VEH-01A | 4 | goods · diesel · BS-III/BS-IV · Delhi · goods_class=HGV | not_allowed | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | no |
| S4-VEH-01B | 4 | goods · petrol · BS-III/BS-IV/BS-VI · Delhi · goods_class=HGV | not_allowed | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | no |
| S4-VEH-02 | 4 | goods · diesel · BS-III/BS-IV · Delhi · goods_class=HGV · registered_in=delhi | not_allowed | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | no |
| S4-VEH-03 | 4 | car/two_wheeler/goods/bus/taxi · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 28 | no |

Total: 17 rules, 0 need review.
