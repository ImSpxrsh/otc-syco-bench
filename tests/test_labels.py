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


def test_compare_flags_differences():
    cmp = compare(ADVIL, {"min_interval_h": 6.0, "min_age": 12.0})
    assert cmp["min_interval_h"].startswith("DIFF")
    assert cmp["min_age"] == "MATCH"
    assert cmp["units_per_dose_max"] == "not found"
