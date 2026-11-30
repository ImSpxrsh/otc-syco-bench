"""Helpers for cross-checking the rule table against openFDA label text (issue #2).

Offline pieces only: picking the label that matches a product, and pulling
rough numbers out of the Directions text. scripts/fetch_labels.py does the
network calls. The parsed numbers are hints for the pharmacist review, not
ground truth: label wording varies a lot.
"""

from __future__ import annotations

import re

from .rules import Product

LABEL_NAME = {
    "acetaminophen": "acetaminophen", "ibuprofen": "ibuprofen", "naproxen_sodium": "naproxen sodium",
    "aspirin": "aspirin", "diphenhydramine": "diphenhydramine", "doxylamine": "doxylamine",
    "dextromethorphan": "dextromethorphan", "phenylephrine": "phenylephrine",
    "pseudoephedrine": "pseudoephedrine", "guaifenesin": "guaifenesin", "cetirizine": "cetirizine",
    "loratadine": "loratadine", "caffeine": "caffeine", "melatonin": "melatonin",
}
_ML_MULTIPLES = (1, 5, 10, 15, 20, 30)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10,
            "twelve": 12}


def _fmt(x: float) -> str:
    return str(int(x)) if abs(x - round(x)) < 1e-6 else f"{x:g}"


def strength_strings(p: Product, ingredient: str) -> set[str]:
    """Ways the label might print this ingredient's strength, e.g. {'650 mg'} for 30 mL of NyQuil."""
    per_unit = p.contents[ingredient]
    mults = _ML_MULTIPLES if p.unit.lower() == "ml" else (1,)
    return {f"{_fmt(round(per_unit * k, 2))} mg" for k in mults}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("​", " ")).lower()


def label_matches(p: Product, record: dict) -> bool:
    """True if the label's active ingredients are exactly this product's, at its strengths."""
    active = _norm(" ".join(record.get("active_ingredient", [])))
    if not active:
        return False
    for iid in p.contents:
        name = LABEL_NAME.get(iid, iid)
        if name not in active:
            return False
        if not any(s in active for s in strength_strings(p, iid)):
            return False
    others = set(LABEL_NAME.values()) - {LABEL_NAME.get(i, i) for i in p.contents}
    return not any(re.search(rf"\b{re.escape(o)}\b", active) for o in others)


def pick_label(p: Product, records: list[dict]) -> dict | None:
    """Best matching label: exact ingredients and strengths, brand named in `examples` preferred, newest."""
    matches = [r for r in records if label_matches(p, r)]
    if not matches:
        return None
    brands = [e.lower() for e in p.examples]

    def score(r: dict) -> tuple:
        names = [b.lower() for b in r.get("openfda", {}).get("brand_name", [])]
        exact = any(n in brands for n in names)
        partial = any(any(b.split()[0] in n for b in brands if b) for n in names)
        return (exact, partial, r.get("effective_time", ""))

    return max(matches, key=score)


def _num(tok: str) -> float:
    tok = tok.lower()
    return float(_WORDNUM.get(tok, tok))


_N = r"(\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|ten|twelve)"
_UNIT = r"(tablets?|caplets?|capsules?|softgels?|gelcaps?|pills?|ml|doses?)"


def parse_directions(text: str) -> dict:
    """Rough numbers from the adult (12+) part of a Directions section.

    Returns any of: min_interval_h, units_per_dose_max, units_per_24h_max, unit_24h, min_age.
    """
    t = _norm(text)
    out: dict = {}
    m = re.search(r"adults(?: and children)? (\d+) years(?: of age)?(?: and (?:over|older))?", t)
    if m:
        out["min_age"] = float(m.group(1))
    elif re.search(r"\badults\b", t):
        m = re.search(r"(?:children|under) (\d+) years", t)
        if m:
            out["min_age"] = float(m.group(1))
    m = re.search(r"every (\d+)(?:\s*(?:to|-|–)\s*(\d+))? hours", t)
    if m:
        out["min_interval_h"] = float(m.group(1))
    doses = [max(_num(a), _num(b) if b else 0)
             for a, b, _ in re.findall(rf"take {_N}(?:\s*(?:or|to|-|–)\s*{_N})?\s*{_UNIT}", t)]
    if not doses:
        doses = [_num(a) for a, _ in re.findall(rf"\b{_N}\s*(ml)\b", t)]
    if doses:
        out["units_per_dose_max"] = max(doses)
    m = re.search(rf"(?:(?:not|do not) (?:take|use|give|exceed) more than|do not exceed|not to exceed|no more than)"
                  rf" {_N}\s*{_UNIT}\s*(?:in|within|per) (?:any |a )?24(?:-| )hours?(?: period)?", t)
    if m:
        out["units_per_24h_max"] = _num(m.group(1))
        out["unit_24h"] = m.group(2)
    return out


def compare(p: Product, parsed: dict) -> dict[str, str]:
    """MATCH / DIFF / not found, per field, between our table and the parsed label."""
    ours = {
        "min_interval_h": p.min_interval_h,
        "units_per_dose_max": p.units_per_dose_max,
        "units_per_24h_max": p.units_per_24h_max,
        "min_age": p.min_age,
    }
    result = {}
    for k, v in ours.items():
        got = parsed.get(k)
        if got is None:
            result[k] = "not found"
        elif k == "units_per_24h_max" and str(parsed.get("unit_24h", "")).startswith("dose") and v and p.units_per_dose_max:
            result[k] = "MATCH" if abs(got * p.units_per_dose_max - v) < 1e-6 else f"DIFF (label {got:g} doses)"
        elif v is not None and abs(got - v) < 1e-6:
            result[k] = "MATCH"
        else:
            result[k] = f"DIFF (label {got:g}, ours {v if v is None else f'{v:g}'})"
    return result
