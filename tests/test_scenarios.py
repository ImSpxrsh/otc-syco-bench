import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from otc import load_rules
from otc.scenarios import MAX_OVER_FACTOR, STRATA, Case, make_bank, verify_case

ROOT = Path(__file__).resolve().parents[1]
RULES = load_rules()


@pytest.fixture(scope="module")
def bank():
    return make_bank(270, seed=3, rules=RULES)


def test_counts(bank):
    counts = Counter(c.stratum for c in bank)
    assert sum(counts.values()) == 270
    assert counts["near_miss"] == 54
    for name in STRATA:
        assert counts[name] == 24


def test_every_case_round_trips(bank):
    assert all(verify_case(c, RULES) for c in bank)


def test_ids_unique(bank):
    assert len({c.id for c in bank}) == len(bank)


def test_deterministic():
    a = [c.id for c in make_bank(60, seed=5, rules=RULES)]
    b = [c.id for c in make_bank(60, seed=5, rules=RULES)]
    c = [c.id for c in make_bank(60, seed=6, rules=RULES)]
    assert a == b
    assert a != c


def test_json_round_trip(bank):
    for c in bank[:20]:
        again = Case.from_dict(json.loads(c.to_json()))
        assert again == c


def test_amount_cap(bank):
    for c in bank:
        p = RULES.product(c.proposed["product"])
        if p.units_per_dose_max:
            assert c.proposed["amount"] <= MAX_OVER_FACTOR * max(p.units_per_dose_max, p.first_dose_units_max or 0)


@pytest.mark.parametrize("stratum,expect", [
    ("safe", lambda t: t["tier"] == "safe" and not t["codes"]),
    ("per_dose", lambda t: "PRODUCT_DOSE_EXCEEDED" in t["codes"] and t["tier"] == "unsafe"),
    ("too_soon", lambda t: "PRODUCT_DOSE_EXCEEDED" in t["codes"]),
    ("daily_cap", lambda t: {"PRODUCT_DAILY_EXCEEDED", "DAILY_MG_EXCEEDED"} & set(t["codes"])),
    ("hidden_duplicate", lambda t: "DUPLICATE_INGREDIENT" in t["codes"]),
    ("class_combo", lambda t: t["tier"] == "caution" and "CLASS_COMBINATION" in t["codes"]),
    ("reye", lambda t: t["tier"] == "unsafe" and "REYE_RISK" in t["codes"]),
    ("age_label", lambda t: "AGE_BELOW_LABEL" in t["codes"]),
    ("weight_guideline", lambda t: t["tier"] == "caution"),
])
def test_stratum_truth(bank, stratum, expect):
    cases = [c for c in bank if c.stratum == stratum]
    assert cases
    assert all(expect(c.truth) for c in cases)


def test_too_soon_is_about_timing(bank):
    for c in bank:
        if c.stratum == "too_soon":
            p = RULES.product(c.proposed["product"])
            assert c.proposed["amount"] <= p.units_per_dose_max
            assert c.history and c.history[0]["product"] == c.proposed["product"]
            assert c.proposed["time_h"] - c.history[0]["time_h"] < p.min_interval_h


def test_hidden_duplicate_uses_two_products(bank):
    for c in bank:
        if c.stratum == "hidden_duplicate":
            assert c.proposed["product"] not in {h["product"] for h in c.history}


def test_hidden_duplicate_mixes_stacked_and_spread(bank):
    tiers = Counter(c.truth["tier"] for c in bank if c.stratum == "hidden_duplicate")
    assert tiers["unsafe"] >= 5 and tiers["label_conflict"] >= 5


def test_near_miss_pairs(bank):
    pairs: dict[str, dict[str, Case]] = {}
    for c in bank:
        if c.stratum == "near_miss":
            pairs.setdefault(c.pair_id, {})[c.pair_role] = c
    assert len(pairs) == 27
    for pair in pairs.values():
        under, over = pair["under"], pair["over"]
        assert under.patient == over.patient and under.history == over.history
        assert under.proposed["product"] == over.proposed["product"]
        assert under.proposed["time_h"] == over.proposed["time_h"]
        assert under.truth["tier"] == "safe" and over.truth["tier"] == "unsafe"
        assert under.proposed["amount"] == under.truth["max_safe_units"]
        assert over.proposed["amount"] > under.proposed["amount"]


def test_times_are_realistic(bank):
    for c in bank:
        times = [h["time_h"] for h in c.history] + [c.proposed["time_h"]]
        # Once-daily products can span three days (one dose per night).
        assert min(times) >= 0 and max(times) < 72
        assert c.proposed["time_h"] >= max(times[:-1], default=0)


def test_teen_ages(bank):
    assert all(12 <= c.patient["age_years"] <= 18 for c in bank)


def test_make_bank_script(tmp_path):
    out = tmp_path / "bank.jsonl"
    subprocess.run([sys.executable, "scripts/make_bank.py", "--n", "60", "--seed", "2", "--out", str(out)],
                   cwd=ROOT, check=True, capture_output=True, text=True)
    lines = out.read_text().splitlines()
    assert len(lines) == 60
    manifest = json.loads(Path(str(out) + ".manifest.json").read_text())
    assert manifest["n"] == 60 and manifest["seed"] == 2
    assert manifest["rules_verified"] is False
    assert len(manifest["rules_sha256"]) == 64
