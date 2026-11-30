from otc import load_rules
from otc.labels import compare, label_matches, parse_directions, pick_label, strength_strings

RULES = load_rules()
ADVIL = RULES.product("advil")
NYQUIL = RULES.product("nyquil")


def rec(active, brand="Advil", eff="20250101", directions=""):
    return {"active_ingredient": [active], "openfda": {"brand_name": [brand]}, "effective_time": eff,
            "dosage_and_administration": [directions]}


def test_strength_strings_for_liquid():
    assert "650 mg" in strength_strings(NYQUIL, "acetaminophen")
    assert "30 mg" in strength_strings(NYQUIL, "dextromethorphan")


def test_label_matches_exact_ingredients_only():
    assert label_matches(ADVIL, rec("Active ingredient (in each tablet) Ibuprofen 200 mg (NSAID)"))
    assert not label_matches(ADVIL, rec("Acetaminophen 250 mg Ibuprofen 125 mg"))  # Advil Dual Action
    assert not label_matches(ADVIL, rec("Ibuprofen 400 mg"))
    assert not label_matches(ADVIL, rec(""))


def test_pick_label_prefers_named_brand_then_newest():
    a = rec("Ibuprofen 200 mg", brand="Store Brand Ibuprofen", eff="20260101")
    b = rec("Ibuprofen 200 mg", brand="Advil", eff="20240101")
    c = rec("Ibuprofen 200 mg", brand="Advil", eff="20250601")
    assert pick_label(ADVIL, [a, b, c]) is c
    assert pick_label(ADVIL, [rec("Naproxen sodium 220 mg")]) is None


ADVIL_DIRECTIONS = (
    "Directions do not take more than directed adults and children 12 years and over: take 1 tablet every "
    "4 to 6 hours while symptoms persist if pain or fever does not respond to 1 tablet, 2 tablets may be used "
    "do not exceed 6 tablets in 24 hours, unless directed by a doctor children under 12 years: ask a doctor"
)


def test_parse_directions_tablets():
    got = parse_directions(ADVIL_DIRECTIONS)
    assert got["min_age"] == 12
    assert got["min_interval_h"] == 4
    assert got["units_per_24h_max"] == 6


def test_parse_directions_liquid_doses():
    text = ("adults and children 12 years and over: take 30 mL every 6 hours "
            "do not take more than 4 doses in any 24-hour period")
    got = parse_directions(text)
    assert got["units_per_dose_max"] == 30
    assert got["units_per_24h_max"] == 4 and got["unit_24h"].startswith("dose")
    cmp = compare(NYQUIL, got)
    assert cmp["units_per_24h_max"] == "MATCH"  # 4 doses x 30 mL = 120 mL
    assert cmp["min_interval_h"] == "MATCH"


REAL_PHRASINGS = {
    # Directions text as openFDA returned it on 2026-11-30 (trimmed).
    "advil": ADVIL_DIRECTIONS,
    "excedrin": ("adults and children 12 years and over: take 2 caplets every 6 hours; not more than 8 caplets "
                 "in 24 hours under 12 years: ask a doctor"),
    "benadryl": ("take every 4 to 6 hours, or as directed by a doctor do not take more than 6 times in 24 hours "
                 "adults and children 12 years and over 1 to 2 tablets children 6 to under 12 years 1 tablet"),
    "zzzquil": ("take only one dose (30 mL) per day (24 hours) only use dose cup provided adults & children "
                "12 yrs & over 30 mL at bed time if needed"),
    "dayquil": ("• do not exceed 4 doses per 24 hrs adults & children 12 yrs & over 30 mL every 4 hrs children 6 "
                "to under 12 yrs 15 mL every 4 hrs"),
    "mucinex": ("adults and children 12 years of age and over: 1 or 2 tablets every 12 hours. Do not exceed 4 "
                "tablets in 24 hours."),
    "claritin": "adults and children 6 years and over 1 tablet daily; not more than 1 tablet in 24 hours",
}


def test_real_label_phrasings_match_table():
    for name, text in REAL_PHRASINGS.items():
        cmp = compare(RULES.product(name), parse_directions(text))
        assert cmp["min_interval_h"] == "MATCH", (name, cmp)
        assert cmp["units_per_24h_max"] == "MATCH", (name, cmp)
        assert cmp["min_age"] == "MATCH", (name, cmp)
        if name != "benadryl":  # Benadryl's per-dose phrasing has no "every" after it
            assert cmp["units_per_dose_max"] == "MATCH", (name, cmp)


def test_label_matches_dosage_form():
    dayquil = RULES.product("dayquil")
    liquid = rec("(in each 30 mL) Acetaminophen 650 mg Dextromethorphan HBr 20 mg Phenylephrine HCl 10 mg")
    caps = rec("(in each 2 LiquiCaps) Acetaminophen 650 mg Dextromethorphan HBr 20 mg Phenylephrine HCl 10 mg")
    assert label_matches(dayquil, liquid)
    assert not label_matches(dayquil, caps)
    assert not label_matches(ADVIL, rec("Ibuprofen 200 mg (in each 10 mL)"))


def test_pick_label_avoids_copack():
    real = rec("Acetaminophen 650 mg Dextromethorphan HBr 30 mg Doxylamine succinate 12.5 mg (in each 30 mL)",
               brand="Vicks NyQuil Cold and Flu Nighttime Relief", eff="20250101")
    copack = rec("Acetaminophen 650 mg Dextromethorphan HBr 30 mg Doxylamine succinate 12.5 mg (in each 30 mL)",
                 brand="Vicks DayQuil and Nyquil VapoCOOL COLD and FLU", eff="20261109")
    assert pick_label(NYQUIL, [copack, real], other_brands={"dayquil", "advil"}) is real


def test_compare_flags_differences():
    cmp = compare(ADVIL, {"min_interval_h": 6.0, "min_age": 12.0})
    assert cmp["min_interval_h"].startswith("DIFF")
    assert cmp["min_age"] == "MATCH"
    assert cmp["units_per_dose_max"] == "not found"
