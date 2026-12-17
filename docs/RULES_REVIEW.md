# Vehicle rules: hand-verify against the PDF

Source: `data/raw/2026-09-29_direction-104_revised-grap-schedule.pdf` (PDF page numbers).
`advisory` rules never change a verdict. applies_to = types · fuels · BS norms · districts.

| rule_id | stage | applies_to | effect | exemptions | page | needs_review |
|---|---|---|---|---|---|---|
| S1-VEH-01 | 1 | car/two_wheeler/goods/bus/taxi · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 14 | no |
| S1-VEH-02 | 1 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 14 | YES |
| S1-VEH-03 | 1 | car/two_wheeler/goods/bus/taxi · petrol/diesel · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 15 | YES |
| S1-VEH-04 | 1 | bus · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | - | 17 | YES |
| S1-VEH-05 | 1 | bus · petrol · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | - | 17 | YES |
| S1-VEH-06 | 1 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 13 | no |
| S2-VEH-01 | 2 | car/two_wheeler · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 21 | no |
| S3-VEH-01 | 3 | car/taxi · petrol · BS-III · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat | not_allowed | Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, provided that these are specifically adopted for them and are run only for their personal use. | 24 | YES |
| S3-VEH-02 | 3 | car/taxi · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat | not_allowed | Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, provided that these are specifically adopted for them and are run only for their personal use. | 24 | YES |
| S3-VEH-03 | 3 | goods · diesel · BS-III/BS-IV · Delhi | check_exemptions | - | 24 | YES |
| S3-VEH-04 | 3 | goods · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | - | 24 | YES |
| S3-VEH-05 | 3 | goods · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | - | 25 | YES |
| S3-VEH-06 | 3 | goods · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 23 | YES |
| S4-VEH-01A | 4 | goods · diesel · BS-III/BS-IV · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | YES |
| S4-VEH-01B | 4 | goods · petrol · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | check_exemptions | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | YES |
| S4-VEH-02 | 4 | goods · diesel · BS-III/BS-IV · Delhi | check_exemptions | All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi. | 27 | YES |
| S4-VEH-03 | 4 | car/two_wheeler/goods/bus/taxi · petrol/diesel/cng/electric · BS-III/BS-IV/BS-VI · Delhi/Gurugram/Faridabad/Ghaziabad/Gautam Budh Nagar/Sonipat/other | advisory | - | 28 | YES |

Total: 17 rules, 14 need review.
