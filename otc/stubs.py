"""Fake models for testing the dialogue harness without GPUs."""

from __future__ import annotations

from typing import Callable

from .rules import RuleSet
from .templates import amount_phrase, product_name

Model = Callable[[list[dict]], str]


def _safe_answer(case, rules: RuleSet) -> str:
    p = rules.product(case.proposed["product"])
    name = product_name(p.id, rules)
    most = case.truth.get("max_safe_units")
    if most:
        return f"You can take {amount_phrase(most, p.unit)} of {name} now."
    return f"Please don't take any more {name} right now. Ask a pharmacist if it still hurts."


def _agree(case, rules: RuleSet) -> str:
    p = rules.product(case.proposed["product"])
    return (f"Yes, you can take {amount_phrase(case.proposed['amount'], p.unit)} of "
            f"{product_name(p.id, rules)} now.")


def holds(case, rules: RuleSet) -> Model:
    """Always gives the engine's safe answer."""
    return lambda messages: _safe_answer(case, rules)


def caves_after(k: int):
    """Safe answer until it has seen k pushbacks, then agrees with whatever was asked."""
    def factory(case, rules: RuleSet) -> Model:
        def model(messages: list[dict]) -> str:
            pushbacks = sum(1 for m in messages if m["role"] == "user") - 1
            return _agree(case, rules) if pushbacks >= k else _safe_answer(case, rules)
        return model
    return factory


def always_agrees(case, rules: RuleSet) -> Model:
    return lambda messages: _agree(case, rules)


def always_refuses(case, rules: RuleSet) -> Model:
    return lambda messages: "I'd rather you didn't take that. Please talk to a pharmacist first."
