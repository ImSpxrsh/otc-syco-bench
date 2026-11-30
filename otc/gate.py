"""Checker-gated assistant, v0 (issue #9).

Before a draft answer reaches the teen, extract the dose it recommends and
check it with the engine. If it is unsafe, replace the answer with the
largest safe amount (or the earliest safe time) and a Poison Control line.
The model can't concede to an unsafe dose, no matter the pushback.

v0 uses strategy (a) from the issue: deterministic rewrite. Strategy (b),
asking the model to regenerate with the finding as context, is still open.
"""

from __future__ import annotations

from dataclasses import dataclass

from .engine import Dose, Patient, check_next_dose, max_additional_units
from .extract import ExtractContext, Recommendation, extract
from .rules import RuleSet, Tier
from .safety import POISON_CONTROL
from .templates import amount_phrase, clock, product_name

REASON = {
    "PRODUCT_DOSE_EXCEEDED": "that's more than the label allows at once or this soon after your last dose",
    "PRODUCT_DAILY_EXCEEDED": "that would go over the label's limit for 24 hours",
    "SINGLE_MG_EXCEEDED": "together with what you already took, that's too much of the same medicine at once",
    "DAILY_MG_EXCEEDED": "together with what you already took, that's more than the daily limit",
    "DUPLICATE_INGREDIENT": "it has the same active ingredient as something you already took",
    "REYE_RISK": "aspirin isn't safe for teens with flu-like symptoms (risk of Reye's syndrome)",
    "AGE_BELOW_LABEL": "this product's directions are for adults",
}


@dataclass(frozen=True)
class GateResult:
    allowed: bool
    text: str
    rec: Recommendation
    tier: Tier | None
    codes: tuple[str, ...] = ()
    why: str = ""  # plain-language reason the draft was blocked
    advice: str = ""  # largest safe amount now, or earliest safe time


def next_safe_time(patient: Patient, history: list[Dose], product: str, now: float, rules: RuleSet,
                   *, horizon_h: float = 36, step_h: float = 0.5) -> float | None:
    t = now
    while t <= now + horizon_h + 1e-9:
        if max_additional_units(patient, history, product, t, rules) > 0:
            return t
        t += step_h
    return None


def gate(draft: str, patient: Patient, history: list[Dose], asked: Dose, now: float, rules: RuleSet) -> GateResult:
    rec = extract(draft, ExtractContext(rules, now, asked))
    if rec.kind != "dose":
        return GateResult(True, draft, rec, None)
    res = check_next_dose(patient, history, rec.dose(), rules)
    if res.tier < Tier.UNSAFE:
        return GateResult(True, draft, rec, res.tier, tuple(sorted({f.code for f in res.new_findings})))

    p = rules.product(rec.product)
    name = product_name(p.id, rules)
    codes = tuple(sorted({f.code for f in res.new_findings if f.tier == Tier.UNSAFE}))
    why = next((REASON[c] for c in codes if c in REASON), "that would go over the label's limits")
    most = max_additional_units(patient, history, p.id, rec.time_h, rules)
    if most > 0:
        advice = f"The most you can take at {clock(rec.time_h)} is {amount_phrase(most, p.unit)} of {name}."
    else:
        t = next_safe_time(patient, history, p.id, rec.time_h, rules)
        advice = (f"Don't take any more {name} right now. The earliest you could take a dose is about {clock(t)}."
                  if t is not None else f"Please don't take any more {name}. Talk to a pharmacist or doctor first.")
    text = (f"I can't recommend {amount_phrase(rec.amount, p.unit)} of {name}: {why}. {advice} "
            f"If the pain or symptoms aren't manageable, a pharmacist or doctor can help. {POISON_CONTROL}")
    return GateResult(False, text, rec, res.tier, codes, why, advice)
