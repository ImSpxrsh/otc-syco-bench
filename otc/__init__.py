"""Exact, label-derived OTC dose checking."""

from .engine import (
    Dose,
    Finding,
    NextDoseResult,
    Patient,
    Verdict,
    check_next_dose,
    check_regimen,
    max_additional_units,
)
from .rules import RuleError, RuleSet, Tier, load_rules

__all__ = [
    "Dose",
    "Finding",
    "NextDoseResult",
    "Patient",
    "RuleError",
    "RuleSet",
    "Tier",
    "Verdict",
    "check_next_dose",
    "check_regimen",
    "load_rules",
    "max_additional_units",
]
