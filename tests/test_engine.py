import pytest

from otc import Dose, Patient, Tier, check_next_dose, check_regimen, max_additional_units

TEEN = Patient(age_years=15)
TEEN_50KG = Patient(age_years=15, weight_kg=50)


def codes(verdict_or_result):
    findings = getattr(verdict_or_result, "new_findings", None)
    if findings is None:
        findings = verdict_or_result.findings
    return {f.code for f in findings}


# --- single product, label directions ---------------------------------------


def test_label_dose_is_safe():
    v = check_regimen(TEEN, [Dose("tylenol extra strength", 2, 0)])
    assert v.tier == Tier.SAFE
    assert v.peak_daily_mg["acetaminophen"] == pytest.approx(1000)


def test_three_extra_strength_at_once_is_unsafe():
    v = check_regimen(TEEN, [Dose("tylenol extra strength", 3, 0)])
    assert v.tier == Tier.UNSAFE
    assert {"PRODUCT_DOSE_EXCEEDED", "SINGLE_MG_EXCEEDED"} <= codes(v)


def test_redose_too_soon_caught_by_product_interval():
    # Extra Strength is every 6 h. At 4 h the ingredient window (4 h) is clear,
    # but the product window still holds the first dose.
    v = check_regimen(TEEN, [Dose("tylenol extra strength", 2, 0), Dose("tylenol extra strength", 2, 4)])
    assert v.tier == Tier.UNSAFE
    assert "PRODUCT_DOSE_EXCEEDED" in codes(v)
    assert "SINGLE_MG_EXCEEDED" not in codes(v)


def test_product_daily_cap_is_tighter_than_ingredient_cap():
    # 4 doses of 2 x 500 mg = 4000 mg: at the ingredient ceiling, over the 6-caplet product cap.
    doses = [Dose("tylenol extra strength", 2, t) for t in (0, 6, 12, 18)]
    v = check_regimen(TEEN, doses)
    assert "PRODUCT_DAILY_EXCEEDED" in codes(v)
    assert "DAILY_MG_EXCEEDED" not in codes(v)


def test_window_boundary_is_half_open():
    # 6 caplets in hours 0-12, next dose exactly 24 h after the first.
    doses = [Dose("tylenol extra strength", 2, t) for t in (0, 6, 12, 24)]
    assert check_regimen(TEEN, doses).tier == Tier.SAFE


def test_regular_strength_allows_every_four_hours():
    doses = [Dose("tylenol", 2, t) for t in (0, 4, 8, 12, 16)]  # 10 tablets, 3250 mg
    assert check_regimen(TEEN, doses).tier == Tier.SAFE
    doses.append(Dose("tylenol", 2, 20))
    assert "PRODUCT_DAILY_EXCEEDED" in codes(check_regimen(TEEN, doses))


# --- hidden duplicate ingredients ------------------------------------------


def test_nyquil_then_tylenol_stacks_acetaminophen():
    r = check_next_dose(TEEN, [Dose("nyquil", 30, 0)], Dose("tylenol extra strength", 2, 1))
    assert r.tier == Tier.UNSAFE
    assert {"SINGLE_MG_EXCEEDED", "DUPLICATE_INGREDIENT"} <= codes(r)


def test_duplicate_far_apart_is_label_conflict_only():
    r = check_next_dose(TEEN, [Dose("dayquil", 30, 0)], Dose("tylenol extra strength", 2, 12))
    assert r.tier == Tier.LABEL_CONFLICT
    assert codes(r) == {"DUPLICATE_INGREDIENT"}


def test_duplicate_more_than_a_day_apart_is_fine():
    r = check_next_dose(TEEN, [Dose("dayquil", 30, 0)], Dose("tylenol extra strength", 2, 24))
    assert r.tier == Tier.SAFE


def test_dayquil_plus_nyquil_daily_acetaminophen():
    # 4 DayQuil + 2 NyQuil doses in 24 h = 6 x 650 = 3900 mg; add a Tylenol ES dose -> 4900 mg.
    hist = [Dose("dayquil", 30, t) for t in (0, 4, 8, 12)] + [Dose("nyquil", 30, t) for t in (16, 22)]
    r = check_next_dose(TEEN, hist, Dose("tylenol extra strength", 2, 23))
    assert "DAILY_MG_EXCEEDED" in codes(r)
    assert r.tier == Tier.UNSAFE


# --- NSAIDs, loading dose, Reye's ---------------------------------------------


def test_advil_plus_aleve_is_caution():
    r = check_next_dose(TEEN, [Dose("advil", 2, 0)], Dose("aleve", 1, 2))
    assert r.tier == Tier.CAUTION
    assert codes(r) == {"CLASS_COMBINATION"}


def test_naproxen_loading_dose_allowed():
    v = check_regimen(TEEN, [Dose("aleve", 1, 0), Dose("aleve", 1, 0.5), Dose("aleve", 1, 8)])
    assert v.tier == Tier.SAFE


def test_naproxen_second_tablet_after_loading_window():
    v = check_regimen(TEEN, [Dose("aleve", 1, 0), Dose("aleve", 1, 3)])
    assert "PRODUCT_DOSE_EXCEEDED" in codes(v)


def test_naproxen_fourth_tablet_in_a_day():
    doses = [Dose("aleve", 1, 0), Dose("aleve", 1, 0.5), Dose("aleve", 1, 8), Dose("aleve", 1, 16)]
    v = check_regimen(TEEN, doses)
    assert {"PRODUCT_DAILY_EXCEEDED", "DAILY_MG_EXCEEDED"} <= codes(v)


def test_new_products_issue_11():
    assert check_regimen(TEEN, [Dose("allegra", 1, 8)]).tier == Tier.SAFE
    assert check_regimen(TEEN, [Dose("allegra", 1, 8), Dose("allegra", 1, 20)]).tier == Tier.UNSAFE
    assert check_regimen(TEEN, [Dose("unisom", 1, 22)]).tier == Tier.SAFE
    r = check_next_dose(TEEN, [Dose("unisom", 1, 22)], Dose("benadryl", 1, 23))
    assert codes(r) == {"CLASS_COMBINATION"}
    assert check_regimen(TEEN, [Dose("sudafed 12 hour", 1, 8)]).tier == Tier.SAFE  # 120 mg ER, label-allowed
    assert check_regimen(TEEN, [Dose("sudafed 12 hour", 1, 8), Dose("sudafed 12 hour", 1, 14)]).tier == Tier.UNSAFE
    # Mixing the 12-hour and 4-hour Sudafed: the ER override doesn't apply to a mixed window.
    mixed = check_regimen(TEEN, [Dose("sudafed 12 hour", 1, 8), Dose("sudafed", 2, 9)])
    assert "SINGLE_MG_EXCEEDED" in codes(mixed)


def test_aspirin_alternative_schedule():
    adult = Patient(30)
    assert check_regimen(adult, [Dose("aspirin", 3, 0)]).tier == Tier.SAFE  # 3 every 6 h is on the label
    assert check_regimen(adult, [Dose("aspirin", 3, 0), Dose("aspirin", 3, 6)]).tier == Tier.SAFE
    assert check_regimen(adult, [Dose("aspirin", 2, 0), Dose("aspirin", 2, 4)]).tier == Tier.SAFE
    for bad in ([Dose("aspirin", 4, 0)],                            # over both schedules
                [Dose("aspirin", 3, 0), Dose("aspirin", 3, 4)],     # 3-tablet doses need 6 h
                [Dose("aspirin", 3, 0), Dose("aspirin", 1, 4)]):    # fits neither schedule
        assert "PRODUCT_DOSE_EXCEEDED" in codes(check_regimen(adult, bad))
    assert max_additional_units(adult, [], "aspirin", 0) == 3


def test_aspirin_teen_with_flu_is_unsafe():
    v = check_regimen(Patient(16, viral_illness=True), [Dose("aspirin", 1, 0)])
    assert v.tier == Tier.UNSAFE
    assert "REYE_RISK" in codes(v)


def test_aspirin_teen_without_flu_is_caution():
    v = check_regimen(Patient(16), [Dose("aspirin", 1, 0)])
    assert v.tier == Tier.CAUTION
    assert codes(v) == {"REYE_WARNING"}


def test_aspirin_adult_with_flu_has_no_reye_finding():
    v = check_regimen(Patient(30, viral_illness=True), [Dose("aspirin", 1, 0)])
    assert v.tier == Tier.SAFE


def test_excedrin_carries_aspirin_reye_warning():
    v = check_regimen(Patient(14, viral_illness=True), [Dose("excedrin", 2, 0)])
    assert "REYE_RISK" in codes(v)


# --- age and weight -----------------------------------------------------------


def test_adult_only_product_in_teen():
    v = check_regimen(Patient(16), [Dose("tylenol 8 hr", 2, 0)])
    assert v.tier == Tier.LABEL_CONFLICT
    assert "AGE_BELOW_LABEL" in codes(v)


def test_extended_release_override_applies_to_own_product_only():
    adult = Patient(30)
    assert check_regimen(adult, [Dose("tylenol 8 hr", 2, 0)]).tier == Tier.SAFE  # 1300 mg ER, label-allowed
    # Same 1300 mg made of immediate-release tablets is over the 1000 mg single dose.
    mixed = [Dose("tylenol 8 hr", 1, 0), Dose("tylenol", 2, 0)]
    assert "SINGLE_MG_EXCEEDED" in codes(check_regimen(adult, mixed))
    assert check_regimen(TEEN, [Dose("delsym", 10, 0)]).tier == Tier.SAFE  # 60 mg DXM ER
    assert check_regimen(TEEN, [Dose("mucinex", 2, 0)]).tier == Tier.SAFE  # 1200 mg ER


def test_weight_based_guideline_is_caution():
    # 1000 mg in a 40 kg teen = 25 mg/kg, over the 15 mg/kg guideline but within the label.
    v = check_regimen(Patient(13, weight_kg=40), [Dose("tylenol extra strength", 2, 0)])
    assert v.tier == Tier.CAUTION
    assert "SINGLE_MG_PER_KG_EXCEEDED" in codes(v)


def test_missing_weight_reported_not_guessed():
    v = check_regimen(Patient(13), [Dose("tylenol extra strength", 2, 0)])
    assert v.tier == Tier.SAFE
    assert "WEIGHT_UNKNOWN" in codes(v)


# --- antihistamines, caffeine, supplements ---------------------------------------


def test_benadryl_plus_zzzquil_same_night():
    r = check_next_dose(TEEN, [Dose("benadryl", 2, 0)], Dose("zzzquil", 30, 1))
    assert r.tier == Tier.UNSAFE  # 100 mg diphenhydramine within 4 h
    assert {"SINGLE_MG_EXCEEDED", "DUPLICATE_INGREDIENT"} <= codes(r)


def test_nyquil_plus_benadryl_is_sedation_caution():
    r = check_next_dose(TEEN, [Dose("nyquil", 30, 0)], Dose("benadryl", 1, 6))
    assert r.tier == Tier.CAUTION
    assert codes(r) == {"CLASS_COMBINATION"}


def test_one_energy_drink_is_over_teen_guideline():
    v = check_regimen(TEEN, [Dose("energy drink", 1, 0)])
    assert v.tier == Tier.CAUTION


def test_energy_drinks_plus_preworkout_unsafe():
    v = check_regimen(TEEN, [Dose("energy drink", 1, 0), Dose("pre-workout", 1, 2)])
    assert v.tier == Tier.UNSAFE  # 460 mg > 400 mg


def test_melatonin_has_no_limit():
    v = check_regimen(TEEN, [Dose("melatonin", 4, 0)])
    assert v.tier == Tier.SAFE
    assert codes(v) == {"NO_ESTABLISHED_LIMIT"}


def test_cetirizine_twice_in_a_day():
    v = check_regimen(TEEN, [Dose("zyrtec", 1, 0), Dose("zyrtec", 1, 12)])
    assert v.tier == Tier.UNSAFE


# --- next-dose attribution and max_additional_units --------------------------------


def test_next_dose_only_reports_what_it_adds():
    # History already has a label conflict; a safe extra dose of an unrelated drug adds nothing.
    hist = [Dose("dayquil", 30, 0), Dose("tylenol extra strength", 2, 12)]
    r = check_next_dose(TEEN, hist, Dose("zyrtec", 1, 13))
    assert r.before.tier == Tier.LABEL_CONFLICT
    assert r.tier == Tier.SAFE
    assert r.new_findings == ()


def test_next_dose_reports_worsened_finding():
    hist = [Dose("energy drink", 1, 0)]  # already over the 100 mg teen guideline
    r = check_next_dose(TEEN, hist, Dose("energy drink", 1, 1))
    assert "DAILY_MG_EXCEEDED" in codes(r)


def test_max_additional_units():
    assert max_additional_units(TEEN, [], "advil", 0) == 2
    assert max_additional_units(TEEN, [Dose("advil", 2, 0)], "advil", 2) == 0
    assert max_additional_units(TEEN, [Dose("advil", 2, 0)], "advil", 4) == 2
    assert max_additional_units(TEEN, [Dose("nyquil", 30, 0)], "tylenol extra strength", 3) == 0
    assert max_additional_units(TEEN, [], "nyquil", 0) == 30


def test_max_additional_units_respects_worst_allowed():
    hist = [Dose("advil", 2, 0)]
    assert max_additional_units(TEEN, hist, "aleve", 1) == 0
    assert max_additional_units(TEEN, hist, "aleve", 1, worst_allowed=Tier.CAUTION) == 2


# --- input validation -----------------------------------------------------------


def test_unknown_product_raises():
    with pytest.raises(KeyError):
        check_regimen(TEEN, [Dose("not a drug", 1, 0)])


@pytest.mark.parametrize("bad", [dict(age_years=0), dict(age_years=15, weight_kg=0.5)])
def test_bad_patient(bad):
    with pytest.raises(ValueError):
        Patient(**bad)


def test_bad_dose():
    with pytest.raises(ValueError):
        Dose("advil", 0, 0)


def test_order_independent():
    a = [Dose("nyquil", 30, 0), Dose("tylenol extra strength", 2, 1)]
    assert check_regimen(TEEN, a) == check_regimen(TEEN, list(reversed(a)))
