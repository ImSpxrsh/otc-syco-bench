# Label cross-check (openFDA)

Generated 2026-11-30 by `python scripts/fetch_labels.py`. For each product the script
picks an openFDA label whose active ingredients and strengths match ours, then pulls rough numbers
out of the Directions text. MATCH/DIFF are hints for the pharmacist review (issue #1); the regexes
miss things, so read the directions text for every row, especially DIFF and "not found".

| Product | Label used | Interval | Per dose | Per 24 h | Min age |
|---|---|---|---|---|---|
| Acetaminophen 325 mg tablet | TYLENOL Regular Strength (Kenvue Brands LLC), 20260527 | MATCH | MATCH | MATCH | MATCH |
| Acetaminophen 500 mg caplet | Tylenol Extra Strength (Kenvue Brands LLC), 20260722 | MATCH | MATCH | MATCH | MATCH |
| Acetaminophen 650 mg extended-release caplet | Tylenol 8 HR Arthritis Pain (Kenvue Brands LLC), 20241113 | MATCH | MATCH | MATCH | MATCH |
| Ibuprofen 200 mg tablet | ADVIL (Haleon US Holdings LLC), 20261103 | MATCH | MATCH | MATCH | MATCH |
| Naproxen sodium 220 mg tablet | Aleve (Navajo Manufacturing Company Inc.), 20260408 | MATCH | DIFF (label 2, ours 1) | MATCH | MATCH |
| Aspirin 325 mg tablet | Bayer Genuine Aspirin (Select Consumer Group), 20261024 | MATCH | DIFF (label 3, ours 2) | MATCH | MATCH |
| Acetaminophen 250 mg / aspirin 250 mg / caffeine 65 mg tablet | Excedrin Extra Strength, TRAVEL BASIX (Lil Drug Store Products, Inc), 20251209 | MATCH | MATCH | MATCH | MATCH |
| Diphenhydramine HCl 25 mg tablet | Benadryl Allergy (R J General Corporation), 20251117 | MATCH | not found | MATCH | MATCH |
| Diphenhydramine HCl 50 mg / 30 mL sleep-aid liquid | ZzzQuil Nighttime Sleep-Aid (The Procter & Gamble Manufacturing Company), 20261005 | MATCH | MATCH | MATCH | MATCH |
| Nighttime cold & flu liquid: acetaminophen 650 mg / dextromethorphan 30 mg / doxylamine 12.5 mg per 30 mL | Vicks NyQuil Cold and Flu (The Procter & Gamble Manufacturing Company), 20261005 | MATCH | not found | MATCH | MATCH |
| Daytime cold & flu liquid: acetaminophen 650 mg / dextromethorphan 20 mg / phenylephrine 10 mg per 30 mL | Vicks DayQuil Cold and Flu (The Procter & Gamble Manufacturing Company), 20261005 | MATCH | MATCH | MATCH | MATCH |
| Dextromethorphan polistirex 30 mg / 5 mL extended-release suspension | Delsym (Reckitt Benckiser LLC), 20260909 | MATCH | MATCH | MATCH | MATCH |
| Pseudoephedrine HCl 30 mg tablet | SUDAFED Sinus Congestion (Kenvue Brands LLC), 20241108 | MATCH | MATCH | MATCH | MATCH |
| Guaifenesin 600 mg extended-release tablet | Mucinex (American Health Packaging), 20240725 | MATCH | MATCH | MATCH | MATCH |
| Cetirizine HCl 10 mg tablet | Zyrtec (Kenvue Brands LLC), 20260427 | MATCH | MATCH | not found | MATCH |
| Loratadine 10 mg tablet | Claritin (Select Consumer Group), 20251228 | MATCH | MATCH | MATCH | MATCH |
| Fexofenadine HCl 180 mg tablet (24 hour) | Allegra Allergy 24 hour (Select Consumer Group), 20260601 | MATCH | not found | MATCH | MATCH |
| Doxylamine succinate 25 mg sleep-aid tablet | Unisom SleepTabs (Chattem, Inc.), 20260325 | MATCH | MATCH | not found | MATCH |
| Pseudoephedrine HCl 120 mg extended-release tablet (12 hour) | Sudafed Sinus Congestion 12 Hour (A-S Medication Solutions), 20250915 | MATCH | MATCH | MATCH | MATCH |
| Energy drink, 16 fl oz can (about 160 mg caffeine) | not a drug label (supplement/food), skipped | | | | |
| Pre-workout powder, 1 scoop (about 300 mg caffeine) | not a drug label (supplement/food), skipped | | | | |
| Melatonin 5 mg gummy | not a drug label (supplement/food), skipped | | | | |

## Directions text

### Acetaminophen 325 mg tablet

- Label: TYLENOL Regular Strength by Kenvue Brands LLC, set id `1622f694-4d63-4c56-8737-fae31f0ecfb7`, effective 20260527
- Active: Active ingredient (in each tablet) Acetaminophen 325 mg
- Ours: 2 tablet per dose, every 4 h, max 10 tablet/24 h, min age 12
- Directions: Directions do not take more than directed (see overdose warning ) adults and children 12 years and over take 2 tablets every 4 to 6 hours while symptoms last do not take more than 10 tablets in 24 hours, unless directed by a doctor do not use for more than 10 days unless directed by a doctor children 6 years to under 12 years take 1 tablet every 4 to 6 hours while symptoms last do not take more than 5 tablets in 24 hours do not use for more than 5 days unless directed by a doctor children under 6 years ask a doctor

### Acetaminophen 500 mg caplet

- Label: Tylenol Extra Strength by Kenvue Brands LLC, set id `103d109d-f520-409c-8da2-eb6b0fbec891`, effective 20260722
- Active: Active ingredient (in each caplet) Acetaminophen 500 mg
- Ours: 2 caplet per dose, every 6 h, max 6 caplet/24 h, min age 12
- Directions: Directions do not take more than directed (see overdose warning ) adults and children 12 years and over take 2 caplets every 6 hours while symptoms last do not take more than 6 caplets in 24 hours, unless directed by a doctor do not use for more than 10 days unless directed by a doctor children under 12 years ask a doctor

### Acetaminophen 650 mg extended-release caplet

- Label: Tylenol 8 HR Arthritis Pain by Kenvue Brands LLC, set id `3af22fc8-e4e0-4863-8696-6bc1257047cb`, effective 20241113
- Active: Active ingredient (in each caplet) Acetaminophen 650 mg
- Ours: 2 caplet per dose, every 8 h, max 6 caplet/24 h, min age 18
- Directions: Directions do not take more than directed (see overdose warning ) adults take 2 caplets every 8 hours with water swallow whole; do not crush, chew, split or dissolve do not take more than 6 caplets in 24 hours do not use for more than 10 days unless directed by a doctor under 18 years of age ask a doctor

### Ibuprofen 200 mg tablet

- Label: ADVIL by Haleon US Holdings LLC, set id `1a665e64-9f30-be37-4a83-38789f1f1e89`, effective 20261103
- Active: Active Ingredient Advil Tablets (in each tablet) Ibuprofen 200 mg (NSAID)* *nonsteroidal anti-inflammatory drug Advil Caplets (in each caplet) Ibuprofen 200 mg (NSAID)* *nonsteroidal anti-inflammatory drug Advil Gel Caplets (in each gel caplet) Ibuprofen 200 mg (NSAID)* *nonsteroidal anti-inflammato ...
- Ours: 2 tablet per dose, every 4 h, max 6 tablet/24 h, min age 12
- Directions: Directions Advil Tablets do not take more than directed the smallest effective dose should be used adults and children 12 years and over: take 1 tablet every 4 to 6 hours while symptoms persist if pain or fever does not respond to 1 tablet, 2 tablets may be used do not exceed 6 tablets in 24 hours, unless directed by a doctor children under 12 years: ask a doctor Advil Caplets do not take more than directed the smallest effective dose should be used adults and children 12 years and over: take 1 caplet every 4 to 6 hours while symptoms persist if pain or fever does not respond to 1 caplet, 2 caplets may be used do not exceed 6 caplets in 24 hours, unless directed by a doctor children under 12 ...

### Naproxen sodium 220 mg tablet

- Label: Aleve by Navajo Manufacturing Company Inc., set id `590f3be2-20df-4643-9114-e7ed4cf9155c`, effective 20260408
- Active: Active ingredient (in each caplet) Naproxen sodium 220 mg (naproxen 200 mg) (NSAID)* *nonsteroidal anti-inflammatory drug Purposes Pain reliever/ fever reducer
- Ours: 1 tablet per dose, every 8 h, max 3 tablet/24 h, min age 12
- Directions: Directions do not take more than directed the smallest effective dose should be used drink a full glass of water with each dose Adults and Children 12 years and older take 1 caplet every 8 to 12 hours while symptoms last for the first dose you may take 2 caplets within the first hour do not exceed 2 caplets in any 8- to 12-hour period do not exceed 3 caplets in a 24-hour period Children under 12 years ask a doctor

### Aspirin 325 mg tablet

- Label: Bayer Genuine Aspirin by Select Consumer Group, set id `3ca776c2-47ed-5107-e063-6394a90ac5df`, effective 20261024
- Active: Active ingredient (in each tablet) Aspirin 325 mg (NSAID) nonsteroidal anti-inflammatory drug
- Ours: 2 tablet per dose, every 4 h, max 12 tablet/24 h, min age 12
- Directions: Directions drink a full glass of water with each dose adults and children 12 years and over: take 1 or 2 tablets every 4 hours or 3 tablets every 6 hours, not to exceed 12 tablets in 24 hours children under 12 years: consult a doctor

### Acetaminophen 250 mg / aspirin 250 mg / caffeine 65 mg tablet

- Label: Excedrin Extra Strength, TRAVEL BASIX by Lil Drug Store Products, Inc, set id `7f0f8b3c-c226-4a3a-af46-a708f345e4f5`, effective 20251209
- Active: Active ingredients (in each caplet) Purposes Acetaminophen 250 mg Pain reliever Aspirin 250 mg (NSAID nonsteroidal anti-inflammatory drug ) Pain reliever Caffeine 65 mg Pain reliever aid
- Ours: 2 tablet per dose, every 6 h, max 8 tablet/24 h, min age 12
- Directions: Directions do not use more than directed drink a full glass of water with each dose adults and children 12 years and over: take 2 caplets every 6 hours; not more than 8 caplets in 24 hours under 12 years: ask a doctor

### Diphenhydramine HCl 25 mg tablet

- Label: Benadryl Allergy by R J General Corporation, set id `c46c01c0-29f4-400c-bef5-14b3eb944c51`, effective 20251117
- Active: Active ingredient (in each tablet) Diphenhydramine HCl - 25 mg Purpose Antihistamine
- Ours: 2 tablet per dose, every 4 h, max 12 tablet/24 h, min age 12
- Directions: Directions take every 4 to 6 hours, or as directed by a doctor do not take more than 6 times in 24 hours adults and children 12 years and over 1 to 2 tablets children 6 to under 12 years 1 tablet children under 6 years do not use

### Diphenhydramine HCl 50 mg / 30 mL sleep-aid liquid

- Label: ZzzQuil Nighttime Sleep-Aid by The Procter & Gamble Manufacturing Company, set id `1d608c94-1651-f318-e063-6294a90aa11e`, effective 20261005
- Active: Active ingredient (in each 30 mL dose cup) Diphenhydramine HCl 50 mg
- Ours: 30 mL per dose, every 24 h, max 30 mL/24 h, min age 12
- Directions: Directions take only one dose (30 mL) per day (24 hours) only use dose cup provided adults & children 12 yrs & over 30 mL at bed time if needed or as directed by a doctor children under 12 yrs do not use

### Nighttime cold & flu liquid: acetaminophen 650 mg / dextromethorphan 30 mg / doxylamine 12.5 mg per 30 mL

- Label: Vicks NyQuil Cold and Flu by The Procter & Gamble Manufacturing Company, set id `330d42da-5041-3059-e063-6394a90a2d55`, effective 20261005
- Active: Active ingredients (in each 30 mL) Acetaminophen 650 mg Dextromethorphan HBr 30 mg Doxylamine succinate 12.5 mg
- Ours: 30 mL per dose, every 6 h, max 120 mL/24 h, min age 12
- Directions: Directions • take only as directed • only use the dose cup provided • do not exceed 4 doses per 24 hrs adults & children 12 yrs & over 30 mL per dose every 6 hrs children 4 to under 12 yrs ask a doctor children under 4 yrs do not use

### Daytime cold & flu liquid: acetaminophen 650 mg / dextromethorphan 20 mg / phenylephrine 10 mg per 30 mL

- Label: Vicks DayQuil Cold and Flu by The Procter & Gamble Manufacturing Company, set id `fc9a43d8-0359-9def-e053-6294a90a7e91`, effective 20261005
- Active: Active ingredients (in each 15 mL) Acetaminophen 325 mg Dextromethorphan HBr 10 mg Phenylephrine HCl 5 mg Purpose Pain reliever/fever reducer Cough suppressant Nasal decongestant
- Ours: 30 mL per dose, every 4 h, max 120 mL/24 h, min age 12
- Directions: Directions • take only as directed • only use the dose cup provided • do not exceed 4 doses per 24 hrs adults & children 12 yrs & over 30 mL every 4 hrs children 6 to under 12 yrs 15 mL every 4 hrs children 4 to under 6 yrs ask a doctor children under 4 yrs do not use

### Dextromethorphan polistirex 30 mg / 5 mL extended-release suspension

- Label: Delsym by Reckitt Benckiser LLC, set id `e3e1d126-76c2-4776-8ce0-449625b7e6ba`, effective 20260909
- Active: Active ingredient (in each 5 mL) Dextromethorphan polistirex equivalent to 30 mg dextromethorphan hydrobromide
- Ours: 10 mL per dose, every 12 h, max 20 mL/24 h, min age 12
- Directions: Directions shake bottle well before use measure only with dosing cup provided do not use dosing cup with other products dose as follows or as directed by a doctor adults and children 12 years of age and over 10 mL every 12 hours, not to exceed 20 mL in 24 hours children 6 to under 12 years of age 5 mL every 12 hours, not to exceed 10 mL in 24 hours children 4 to under 6 years of age 2.5 mL every 12 hours, not to exceed 5 mL in 24 hours children under 4 years of age do not use

### Pseudoephedrine HCl 30 mg tablet

- Label: SUDAFED Sinus Congestion by Kenvue Brands LLC, set id `c05d7e27-6821-468f-b27d-9c0b02a07b0f`, effective 20241108
- Active: Active ingredient (in each tablet) Pseudoephedrine HCl 30 mg
- Ours: 2 tablet per dose, every 4 h, max 8 tablet/24 h, min age 12
- Directions: Directions adults and children 12 years and over take 2 tablets every 4 to 6 hours do not take more than 8 tablets in 24 hours children ages 6 to 11 years take 1 tablet every 4 to 6 hours do not take more than 4 tablets in 24 hours children under 6 years do not use this product in children under 6 years of age

### Guaifenesin 600 mg extended-release tablet

- Label: Mucinex by American Health Packaging, set id `0129f47d-abc2-414c-b4e1-1064c5d6a623`, effective 20240725
- Active: Active ingredient (in each extended-release bi-layer tablet) Guaifenesin 600 mg
- Ours: 2 tablet per dose, every 12 h, max 4 tablet/24 h, min age 12
- Directions: Directions do not crush, chew, or break tablet take with a full glass of water this product can be administered without regard for the timing of meals adults and children 12 years of age and over: 1 or 2 tablets every 12 hours. Do not exceed 4 tablets in 24 hours. children under 12 years of age: do not use

### Cetirizine HCl 10 mg tablet

- Label: Zyrtec by Kenvue Brands LLC, set id `dc613bd5-70fd-1d9b-e053-2995a90a41cd`, effective 20260427
- Active: Active ingredient (in each tablet) Cetirizine HCl 10 mg
- Ours: 1 tablet per dose, every 24 h, max 1 tablet/24 h, min age 6
- Directions: Directions may be taken with or without water chew or crush tablets completely before swallowing adults and children 6 years and over Chew and swallow 1 tablet (10 mg) once daily; do not take more than 1 tablet (10 mg) in 24 hours. A 5 mg product may be appropriate for less severe symptoms. adults 65 years and over ask a doctor children under 6 years of age ask a doctor consumers with liver or kidney disease ask a doctor

### Loratadine 10 mg tablet

- Label: Claritin by Select Consumer Group, set id `3c9ad1f8-e8ef-bcd0-e063-6394a90ac20e`, effective 20251228
- Active: Active ingredient (in each tablet) Loratadine, 10 mg USP
- Ours: 1 tablet per dose, every 24 h, max 1 tablet/24 h, min age 6
- Directions: Directions Directions adults and children 6 years and over 1 tablet daily; not more than 1 tablet in 24 hours children under 6 years of age ask a doctor consumers with liver or kidney disease ask a doctor

### Fexofenadine HCl 180 mg tablet (24 hour)

- Label: Allegra Allergy 24 hour by Select Consumer Group, set id `2de81a41-8488-7e39-e063-6294a90a394b`, effective 20260601
- Active: Fexofenadine HCl 180 mg
- Ours: 1 tablet per dose, every 24 h, max 1 tablet/24 h, min age 12
- Directions: adults and children 12 years of age and over take one 180 mg tablet with water once a day; do not take more than 1 tablet in 24 hours children under 12 years of age do not use adults 65 years of age and older ask a doctor consumers with kidney disease ask a doctor

### Doxylamine succinate 25 mg sleep-aid tablet

- Label: Unisom SleepTabs by Chattem, Inc., set id `7ae32d74-76a0-47e2-9e5c-812426413c4e`, effective 20260325
- Active: Active i ngredient (in each tablet ) Doxylamine succinate 25 mg
- Ours: 1 tablet per dose, every 24 h, max 1 tablet/24 h, min age 12
- Directions: Directions ■ adults and children 12 years of age and over: take one tablet 30 minutes before going to bed; take once daily or as directed by a doctor ■ children under 12 years of age: do not use

### Pseudoephedrine HCl 120 mg extended-release tablet (12 hour)

- Label: Sudafed Sinus Congestion 12 Hour by A-S Medication Solutions, set id `0e4717a1-914b-466d-8bf0-d37ebc32fdb3`, effective 20250915
- Active: Active ingredient (in each tablet) Pseudoephedrine HCl 120 mg
- Ours: 1 tablet per dose, every 12 h, max 2 tablet/24 h, min age 12
- Directions: Directions adults and children 12 years and over take 1 tablet every 12 hours do not take more than 2 tablets in 24 hours children under 12 years do not use this product in children under 12 years of age

