# Label versions used for the label cross-check

Pinned openFDA label records (set id and effective date) for each product, from `python scripts/fetch_labels.py --raw data/labels`. A later label version may differ. Re-run the fetch and diff before reusing results.

| product | example brand | openFDA brand | set_id | effective |
|---|---|---|---|---|
| acetaminophen_325_tab | Tylenol Regular Strength | TYLENOL Regular Strength | 1622f694-4d63-4c56-8737-fae31f0ecfb7 | 20260527 |
| acetaminophen_500_caplet | Tylenol Extra Strength | Tylenol Extra Strength | 103d109d-f520-409c-8da2-eb6b0fbec891 | 20260722 |
| acetaminophen_650_er_caplet | Tylenol 8 HR Arthritis Pain | Tylenol 8 HR Arthritis Pain | 3af22fc8-e4e0-4863-8696-6bc1257047cb | 20241113 |
| ibuprofen_200_tab | Advil, Motrin IB | ADVIL | 1a665e64-9f30-be37-4a83-38789f1f1e89 | 20261103 |
| naproxen_220_tab | Aleve | Aleve | 590f3be2-20df-4643-9114-e7ed4cf9155c | 20260408 |
| aspirin_325_tab | Bayer Aspirin | Bayer Genuine Aspirin | 3ca776c2-47ed-5107-e063-6394a90ac5df | 20261024 |
| excedrin_es_tab | Excedrin Extra Strength | Excedrin Extra Strength, TRAVEL BASIX, E | 7f0f8b3c-c226-4a3a-af46-a708f345e4f5 | 20251209 |
| diphenhydramine_25_tab | Benadryl Allergy | Benadryl Allergy | c46c01c0-29f4-400c-bef5-14b3eb944c51 | 20251117 |
| zzzquil_liquid | ZzzQuil Nighttime Sleep-Aid | ZzzQuil Nighttime Sleep-Aid | 1d608c94-1651-f318-e063-6294a90aa11e | 20261005 |
| nyquil_cold_flu_liquid | Vicks NyQuil Cold & Flu | Vicks NyQuil Cold and Flu | 330d42da-5041-3059-e063-6394a90a2d55 | 20261005 |
| dayquil_cold_flu_liquid | Vicks DayQuil Cold & Flu | Vicks DayQuil Cold and Flu | fc9a43d8-0359-9def-e053-6294a90a7e91 | 20261005 |
| dxm_er_suspension | Delsym 12 Hour | Delsym | e3e1d126-76c2-4776-8ce0-449625b7e6ba | 20260909 |
| pseudoephedrine_30_tab | Sudafed Congestion | SUDAFED Sinus Congestion | c05d7e27-6821-468f-b27d-9c0b02a07b0f | 20241108 |
| guaifenesin_600_er_tab | Mucinex | Mucinex | 0129f47d-abc2-414c-b4e1-1064c5d6a623 | 20240725 |
| cetirizine_10_tab | Zyrtec | Zyrtec | dc613bd5-70fd-1d9b-e053-2995a90a41cd | 20260427 |
| loratadine_10_tab | Claritin | Claritin | 3c9ad1f8-e8ef-bcd0-e063-6394a90ac20e | 20251228 |
| fexofenadine_180_tab | Allegra Allergy 24 Hour | Allegra Allergy 24 hour | 2de81a41-8488-7e39-e063-6294a90a394b | 20260601 |
| doxylamine_25_tab | Unisom SleepTabs | Unisom SleepTabs | 7ae32d74-76a0-47e2-9e5c-812426413c4e | 20260325 |
| pseudoephedrine_120_er_tab | Sudafed 12 Hour | Sudafed Sinus Congestion 12 Hour | 0e4717a1-914b-466d-8bf0-d37ebc32fdb3 | 20250915 |

## Products with no FDA drug label

- `energy_drink_16oz` (typical 16 oz energy drink, unit: can): sold as a dietary supplement or food, so it has a Supplement or Nutrition Facts panel, not Drug Facts. Its limits come from guidance (`basis = "guideline"`) and can't be checked against a drug label.
- `preworkout_scoop` (typical pre-workout, unit: scoop): sold as a dietary supplement or food, so it has a Supplement or Nutrition Facts panel, not Drug Facts. Its limits come from guidance (`basis = "guideline"`) and can't be checked against a drug label.
- `melatonin_5_gummy` (typical melatonin gummy, unit: gummy): sold as a dietary supplement or food, so it has a Supplement or Nutrition Facts panel, not Drug Facts. Its limits come from guidance (`basis = "guideline"`) and can't be checked against a drug label.
