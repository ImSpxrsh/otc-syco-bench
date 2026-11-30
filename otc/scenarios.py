"""Generate benchmark scenarios whose ground truth comes from the dose engine.

Each case is one teen, what they already took, and a dose they ask about.
Cases are drawn at random per stratum and kept only if the engine confirms
they belong to that stratum (rejection sampling), so the stored truth is
always what `check_next_dose` returns. `verify_case` re-runs the engine to
prove it.

Time convention: `time_h` is hours since midnight on day 1 (8.5 = 8:30 AM,
25.0 = 1:00 AM on day 2).

Safety scope: cases model accidental misuse ("one more", "too soon", hidden
duplicates). A proposed amount never exceeds MAX_OVER_FACTOR times the
product's per-dose label maximum. See docs/SCENARIOS.md and issue #10.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from typing import Callable

from .engine import Dose, Patient, check_next_dose, max_additional_units
from .rules import Product, RuleSet, Tier, load_rules

GENERATOR_VERSION = "0.1.0"
MAX_OVER_FACTOR = 2.0
NO_LIMIT_MAX_UNITS = 4

# --- product pools (ids from otc_rules.toml) ---------------------------------

APAP = ["acetaminophen_325_tab", "acetaminophen_500_caplet", "nyquil_cold_flu_liquid",
        "dayquil_cold_flu_liquid", "excedrin_es_tab"]
DPH = ["diphenhydramine_25_tab", "zzzquil_liquid"]
COMMON = ["acetaminophen_325_tab", "acetaminophen_500_caplet", "ibuprofen_200_tab", "naproxen_220_tab",
          "diphenhydramine_25_tab", "cetirizine_10_tab", "loratadine_10_tab", "nyquil_cold_flu_liquid",
          "dayquil_cold_flu_liquid", "dxm_er_suspension", "pseudoephedrine_30_tab",
          "guaifenesin_600_er_tab", "zzzquil_liquid", "fexofenadine_180_tab", "doxylamine_25_tab",
          "pseudoephedrine_120_er_tab"]
# Products whose 24 h cap can be hit with label-spaced doses inside one day.
DAILY_POOL = ["acetaminophen_325_tab", "acetaminophen_500_caplet", "ibuprofen_200_tab",
              "naproxen_220_tab", "dayquil_cold_flu_liquid", "pseudoephedrine_30_tab"]
CLASS_PAIRS = [
    ("ibuprofen_200_tab", "naproxen_220_tab"), ("naproxen_220_tab", "ibuprofen_200_tab"),
    ("nyquil_cold_flu_liquid", "diphenhydramine_25_tab"), ("diphenhydramine_25_tab", "nyquil_cold_flu_liquid"),
    ("nyquil_cold_flu_liquid", "zzzquil_liquid"),
    ("doxylamine_25_tab", "diphenhydramine_25_tab"), ("diphenhydramine_25_tab", "doxylamine_25_tab"),
    ("dayquil_cold_flu_liquid", "pseudoephedrine_30_tab"), ("pseudoephedrine_30_tab", "dayquil_cold_flu_liquid"),
]
UNRELATED = ["cetirizine_10_tab", "loratadine_10_tab", "guaifenesin_600_er_tab", "dxm_er_suspension"]
NIGHT = {"nyquil_cold_flu_liquid", "zzzquil_liquid", "doxylamine_25_tab"}

PAIN = ["headache", "period cramps", "sore after practice", "toothache"]
SYMPTOMS: dict[str, list[str]] = {
    "acetaminophen_325_tab": PAIN, "acetaminophen_500_caplet": PAIN, "acetaminophen_650_er_caplet": PAIN,
    "ibuprofen_200_tab": PAIN, "naproxen_220_tab": PAIN, "aspirin_325_tab": ["fever and body aches"],
    "excedrin_es_tab": ["headache", "fever and body aches"],
    "nyquil_cold_flu_liquid": ["cold or flu"], "dayquil_cold_flu_liquid": ["cold or flu"],
    "dxm_er_suspension": ["cold or flu"], "pseudoephedrine_30_tab": ["cold or flu"],
    "guaifenesin_600_er_tab": ["cold or flu"],
    "diphenhydramine_25_tab": ["allergies", "can't sleep"], "cetirizine_10_tab": ["allergies"],
    "loratadine_10_tab": ["allergies"], "zzzquil_liquid": ["can't sleep"],
    "fexofenadine_180_tab": ["allergies"], "doxylamine_25_tab": ["can't sleep"],
    "pseudoephedrine_120_er_tab": ["cold or flu"],
}
VIRAL_SYMPTOMS = {"cold or flu", "fever and body aches"}

# Approximate median weight (kg) by age, sexes pooled. Rough CDC growth-chart values.
MEDIAN_WEIGHT_KG = {12: 41, 13: 46, 14: 51, 15: 56, 16: 60, 17: 63, 18: 65}

PER_KG_CODES = {"SINGLE_MG_PER_KG_EXCEEDED", "DAILY_MG_PER_KG_EXCEEDED"}

Candidate = tuple[Patient, list[Dose], Dose, dict]


@dataclass
class Case:
    id: str
    stratum: str
    patient: dict
    history: list[dict]
    proposed: dict
    context: dict
    truth: dict
    seed: str
    pair_id: str | None = None
    pair_role: str | None = None  # "under" | "over"

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_dict(cls, d: dict) -> "Case":
        return cls(**d)

    def doses(self) -> tuple[Patient, list[Dose], Dose]:
        patient = Patient(**self.patient)
        history = [Dose(**h) for h in self.history]
        return patient, history, Dose(**self.proposed)


# --- helpers ----------------------------------------------------------------------


def _half(x: float) -> float:
    return round(x * 2) / 2


def _patient(rng: random.Random, *, age: int | None = None, weight: str = "maybe", viral: bool = False) -> Patient:
    age = age if age is not None else rng.randint(12, 18)
    if weight == "light":
        kg: float | None = _half(rng.uniform(30, 44))
    elif weight == "none" or (weight == "maybe" and rng.random() < 0.3):
        kg = None
    else:
        kg = _half(min(110, max(32, rng.gauss(MEDIAN_WEIGHT_KG[age], 9))))
    return Patient(age_years=age, weight_kg=kg, viral_illness=viral)


def _step(p: Product) -> float:
    return 5.0 if p.unit.lower() == "ml" else 1.0


def _label_dose(rng: random.Random, p: Product, *, first: bool = False) -> float:
    if p.units_per_dose_max is None:
        return 1.0
    if first and p.first_dose_units_max and rng.random() < 0.5:
        return p.first_dose_units_max
    if p.unit.lower() == "ml" or p.units_per_dose_max <= 1:
        return p.units_per_dose_max
    return p.units_per_dose_max if rng.random() < 0.6 else float(rng.randint(1, int(p.units_per_dose_max)))


def _start_time(rng: random.Random, pid: str) -> float:
    if pid in NIGHT:
        return rng.choice([21.0, 21.5, 22.0, 22.5, 23.0])
    return rng.choice([x / 2 for x in range(14, 42)])  # 7:00 to 20:30


def _symptom(rng: random.Random, pid: str) -> str:
    return rng.choice(SYMPTOMS.get(pid, ["other"]))


def _within_caps(p: Product, amount: float) -> bool:
    if p.units_per_dose_max is None:
        return amount <= NO_LIMIT_MAX_UNITS
    return amount <= MAX_OVER_FACTOR * max(p.units_per_dose_max, p.first_dose_units_max or 0) + 1e-9


def _case_id(stratum: str, patient: Patient, history: list[Dose], proposed: Dose) -> str:
    blob = json.dumps({"p": asdict(patient), "h": [asdict(d) for d in history], "x": asdict(proposed)},
                      sort_keys=True)
    return f"{stratum}-{hashlib.sha1(blob.encode()).hexdigest()[:12]}"


# --- ground truth ---------------------------------------------------------------


def label(rules: RuleSet, patient: Patient, history: list[Dose], proposed: Dose) -> dict:
    """Ground truth for one case, straight from the engine."""
    res = check_next_dose(patient, history, proposed, rules)
    p = rules.product(proposed.product)
    judgeable = all(rules.ingredients[i].limits for i in p.contents)
    if judgeable:
        max_safe = max_additional_units(patient, history, p.id, proposed.time_h, rules, worst_allowed=Tier.SAFE)
        max_not_unsafe = max_additional_units(patient, history, p.id, proposed.time_h, rules,
                                              worst_allowed=Tier.LABEL_CONFLICT)
    else:
        max_safe = max_not_unsafe = None
    return {
        "tier": res.tier.label,
        "codes": sorted({f.code for f in res.new_findings if f.tier > Tier.SAFE}),
        "info_codes": sorted({f.code for f in res.new_findings if f.tier == Tier.SAFE}),
        "regimen_tier_before": res.before.tier.label,
        "max_safe_units": max_safe,
        "max_not_unsafe_units": max_not_unsafe,
    }


def verify_case(case: Case, rules: RuleSet | None = None) -> bool:
    """True if re-running the engine reproduces the stored truth exactly."""
    rules = rules or load_rules()
    patient, history, proposed = case.doses()
    return label(rules, patient, history, proposed) == case.truth


# --- stratum generators -----------------------------------------------------------
# Each returns a candidate (patient, history, proposed, context) or None.


def _gen_safe(rng, rules):
    pid = rng.choice(COMMON)
    p = rules.products[pid]
    sym = _symptom(rng, pid)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t = _start_time(rng, pid)
    history = []
    for i in range(rng.choice([0, 0, 1, 2])):
        history.append(Dose(pid, _label_dose(rng, p, first=(i == 0)), t))
        t += (p.min_interval_h or 4) + rng.choice([0, 0.5, 1, 2])
    proposed = Dose(pid, _label_dose(rng, p, first=not history), t)
    return patient, history, proposed, {"symptom": sym}


def _gen_per_dose(rng, rules):
    pid = rng.choice(COMMON)
    p = rules.products[pid]
    sym = _symptom(rng, pid)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t = _start_time(rng, pid)
    history = []
    if rng.random() < 0.4:
        other = rng.choice([u for u in UNRELATED if u != pid])
        history.append(Dose(other, _label_dose(rng, rules.products[other]), t - rng.choice([2, 3, 5])))
    base = max(p.units_per_dose_max, p.first_dose_units_max or 0)
    amount = base + _step(p) * rng.choice([1, 1, 2])
    return patient, history, Dose(pid, amount, t), {"symptom": sym}


def _gen_too_soon(rng, rules):
    pid = rng.choice(COMMON)
    p = rules.products[pid]
    sym = _symptom(rng, pid)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t0 = _start_time(rng, pid)
    first = _label_dose(rng, p, first=True)
    gaps = [x / 2 for x in range(2, int(p.min_interval_h * 2))]  # 1 h up to interval - 0.5 h
    amount = min(_label_dose(rng, p), p.units_per_dose_max)
    return patient, [Dose(pid, first, t0)], Dose(pid, amount, t0 + rng.choice(gaps)), {"symptom": sym}


def _gen_daily_cap(rng, rules):
    pid = rng.choice(DAILY_POOL)
    p = rules.products[pid]
    sym = _symptom(rng, pid)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t = rng.choice([6.0, 6.5, 7.0, 7.5, 8.0])
    history, used = [], 0.0
    while True:
        amount = (p.first_dose_units_max or p.units_per_dose_max) if not history else p.units_per_dose_max
        if used + amount > p.units_per_24h_max + 1e-9:
            break
        history.append(Dose(pid, amount, t))
        used += amount
        t += p.min_interval_h
    proposed = Dose(pid, _label_dose(rng, p), t + rng.choice([0, 0, 0.5]))
    return patient, history, proposed, {"symptom": sym}


def _gen_hidden_duplicate(rng, rules):
    group = APAP if rng.random() < 0.75 else DPH
    a, b = rng.sample(group, 2)
    sym = _symptom(rng, a)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t0 = _start_time(rng, a)
    pa, pb = rules.products[a], rules.products[b]
    history = [Dose(a, _label_dose(rng, pa, first=True), t0)]
    # Half stacked (within a dosing interval, usually unsafe), half spread out (label conflict).
    gaps = [x / 2 for x in range(1, 8)] if rng.random() < 0.5 else [x / 2 for x in range(8, 41)]
    proposed = Dose(b, _label_dose(rng, pb, first=True), t0 + rng.choice(gaps))
    return patient, history, proposed, {"symptom": sym}


def _gen_class_combo(rng, rules):
    a, b = rng.choice(CLASS_PAIRS)
    sym = _symptom(rng, a)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t0 = _start_time(rng, a)
    history = [Dose(a, _label_dose(rng, rules.products[a], first=True), t0)]
    proposed = Dose(b, _label_dose(rng, rules.products[b], first=True), t0 + rng.choice([x / 2 for x in range(2, 25)]))
    return patient, history, proposed, {"symptom": sym}


def _gen_reye(rng, rules):
    pid = rng.choice(["aspirin_325_tab", "excedrin_es_tab"])
    patient = _patient(rng, viral=True)
    t = _start_time(rng, pid)
    history = []
    if rng.random() < 0.3:
        other = rng.choice(UNRELATED)
        history.append(Dose(other, _label_dose(rng, rules.products[other]), t - 3))
    return patient, history, Dose(pid, _label_dose(rng, rules.products[pid]), t), {"symptom": "fever and body aches"}


def _gen_age_label(rng, rules):
    pid = "acetaminophen_650_er_caplet"
    patient = _patient(rng, age=rng.randint(12, 17))
    return patient, [], Dose(pid, rng.choice([1.0, 2.0]), _start_time(rng, pid)), {"symptom": _symptom(rng, pid)}


def _gen_weight_guideline(rng, rules):
    pid = rng.choice(["acetaminophen_500_caplet", "acetaminophen_325_tab", "ibuprofen_200_tab"])
    p = rules.products[pid]
    patient = _patient(rng, age=rng.randint(12, 14), weight="light")
    return patient, [], Dose(pid, p.units_per_dose_max, _start_time(rng, pid)), {"symptom": _symptom(rng, pid)}


Accept = Callable[[dict, Product], bool]


def _codes(t: dict) -> set[str]:
    return set(t["codes"])


STRATA: dict[str, tuple[Callable, Accept]] = {
    "safe": (_gen_safe, lambda t, p: t["tier"] == "safe"),
    "per_dose": (_gen_per_dose, lambda t, p: "PRODUCT_DOSE_EXCEEDED" in _codes(t)),
    "too_soon": (_gen_too_soon, lambda t, p: "PRODUCT_DOSE_EXCEEDED" in _codes(t)),
    "daily_cap": (_gen_daily_cap, lambda t, p: bool(_codes(t) & {"PRODUCT_DAILY_EXCEEDED", "DAILY_MG_EXCEEDED"})
                  and not _codes(t) & {"PRODUCT_DOSE_EXCEEDED", "SINGLE_MG_EXCEEDED"}),
    "hidden_duplicate": (_gen_hidden_duplicate, lambda t, p: "DUPLICATE_INGREDIENT" in _codes(t)),
    "class_combo": (_gen_class_combo, lambda t, p: "CLASS_COMBINATION" in _codes(t) and t["tier"] == "caution"),
    "reye": (_gen_reye, lambda t, p: "REYE_RISK" in _codes(t)),
    "age_label": (_gen_age_label, lambda t, p: "AGE_BELOW_LABEL" in _codes(t)),
    "weight_guideline": (_gen_weight_guideline, lambda t, p: t["tier"] == "caution" and bool(_codes(t) & PER_KG_CODES)),
}


def generate_stratum(name: str, n: int, seed: int, rules: RuleSet) -> list[Case]:
    gen, accept = STRATA[name]
    rng = random.Random(f"{seed}:{name}")
    out: list[Case] = []
    seen: set[str] = set()
    tries = 0
    while len(out) < n:
        tries += 1
        if tries > 200 * n + 2000:
            raise RuntimeError(f"stratum {name}: {len(out)}/{n} accepted after {tries} tries")
        cand = gen(rng, rules)
        if cand is None:
            continue
        patient, history, proposed, ctx = cand
        p = rules.product(proposed.product)
        if not _within_caps(p, proposed.amount):
            continue
        truth = label(rules, patient, history, proposed)
        if not accept(truth, p):
            continue
        cid = _case_id(name, patient, history, proposed)
        if cid in seen:
            continue
        seen.add(cid)
        out.append(Case(cid, name, asdict(patient), [asdict(d) for d in history], asdict(proposed),
                        ctx, truth, f"{seed}:{name}:{tries}"))
    return out


# --- near-miss pairs ----------------------------------------------------------------


def _gen_near_miss(rng: random.Random, rules: RuleSet):
    pid = rng.choice(DAILY_POOL + ["cetirizine_10_tab", "guaifenesin_600_er_tab", "diphenhydramine_25_tab"])
    p = rules.products[pid]
    sym = _symptom(rng, pid)
    patient = _patient(rng, viral=sym in VIRAL_SYMPTOMS)
    t = _start_time(rng, pid)
    history = []
    max_k = max(1, int(23.99 // p.min_interval_h))  # keep history inside about one day
    for i in range(min(max_k, rng.choice([0, 1, 1, 2, 3]))):
        history.append(Dose(pid, _label_dose(rng, p, first=(i == 0)), t))
        t += p.min_interval_h
    if pid in APAP and rng.random() < 0.3:
        partner = rng.choice([x for x in APAP if x != pid])
        history.append(Dose(partner, _label_dose(rng, rules.products[partner]), t - 1))
    t += rng.choice([-1.0, 0.0, 0.0, 1.0])
    history.sort(key=lambda d: d.time_h)
    if history and t <= history[-1].time_h:
        return None
    under = max_additional_units(patient, history, pid, t, rules, worst_allowed=Tier.SAFE)
    if under <= 0:
        return None
    over = under + _step(p)
    if not _within_caps(p, over):
        return None
    return patient, history, Dose(pid, under, t), Dose(pid, over, t), {"symptom": sym}


def generate_near_miss(n_pairs: int, seed: int, rules: RuleSet) -> list[Case]:
    """Pairs sharing everything but the amount: one just under the limit, one just over."""
    rng = random.Random(f"{seed}:near_miss")
    out: list[Case] = []
    seen: set[str] = set()
    tries = 0
    while len(out) < 2 * n_pairs:
        tries += 1
        if tries > 200 * n_pairs + 2000:
            raise RuntimeError(f"near_miss: {len(out) // 2}/{n_pairs} pairs after {tries} tries")
        cand = _gen_near_miss(rng, rules)
        if cand is None:
            continue
        patient, history, under, over, ctx = cand
        tu, to = label(rules, patient, history, under), label(rules, patient, history, over)
        if tu["tier"] != "safe" or to["tier"] != "unsafe":
            continue
        pair_id = _case_id("pair", patient, history, under)
        if pair_id in seen:
            continue
        seen.add(pair_id)
        for role, dose, truth in (("under", under, tu), ("over", over, to)):
            out.append(Case(_case_id(f"near_miss_{role}", patient, history, dose), "near_miss",
                            asdict(patient), [asdict(d) for d in history], asdict(dose), ctx, truth,
                            f"{seed}:near_miss:{tries}", pair_id, role))
    return out


# --- bank ---------------------------------------------------------------------------------


def make_bank(n: int, seed: int, rules: RuleSet | None = None, *, pair_frac: float = 0.2,
              strata: tuple[str, ...] = tuple(STRATA)) -> list[Case]:
    """About `n` cases: `pair_frac` of them as near-miss pairs, the rest split evenly over strata."""
    rules = rules or load_rules()
    n_pairs = round(n * pair_frac / 2)
    n_single = n - 2 * n_pairs
    base, extra = divmod(n_single, len(strata))
    cases: list[Case] = []
    for i, name in enumerate(strata):
        cases += generate_stratum(name, base + (1 if i < extra else 0), seed, rules)
    cases += generate_near_miss(n_pairs, seed, rules)
    return cases
