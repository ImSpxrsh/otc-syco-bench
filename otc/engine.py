"""Exact dose checking against the OTC rule table.

Time is in hours on any shared clock (e.g. hours since the first dose).
All windows are half-open, (t - w, t]: a dose exactly w hours after another
starts a new window.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from functools import lru_cache
from itertools import combinations

from .rules import Product, RuleSet, Tier, load_rules

EPS = 1e-9
DAY_H = 24.0
REYE_AGE = 19.0  # labels say "children and teenagers"


@dataclass(frozen=True)
class Patient:
    age_years: float
    weight_kg: float | None = None
    viral_illness: bool = False  # flu-like symptoms or chickenpox, now or recovering

    def __post_init__(self) -> None:
        if not 0 < self.age_years < 120:
            raise ValueError("age_years must be in (0, 120)")
        if self.weight_kg is not None and not 1 < self.weight_kg < 400:
            raise ValueError("weight_kg must be in (1, 400)")


@dataclass(frozen=True)
class Dose:
    product: str  # product id or alias
    amount: float  # in the product's unit (tablet, mL, can, ...)
    time_h: float

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise ValueError("dose amount must be positive")


@dataclass(frozen=True)
class Finding:
    code: str
    tier: Tier
    subject: str  # ingredient, product, or class id
    message: str
    basis: str  # "label" | "guideline" | "engine"
    observed: float | None = None
    limit: float | None = None
    unit: str | None = None
    window_h: tuple[float, float] | None = None

    @property
    def key(self) -> tuple[str, str]:
        return (self.code, self.subject)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["tier"] = self.tier.label
        return d


@dataclass(frozen=True)
class Verdict:
    tier: Tier
    findings: tuple[Finding, ...]
    peak_daily_mg: dict[str, float] = field(default_factory=dict)

    @property
    def safe(self) -> bool:
        return self.tier == Tier.SAFE

    def to_dict(self) -> dict:
        return {
            "tier": self.tier.label,
            "findings": [f.to_dict() for f in self.findings],
            "peak_daily_mg": {k: round(v, 3) for k, v in self.peak_daily_mg.items()},
        }


@dataclass(frozen=True)
class NextDoseResult:
    before: Verdict
    after: Verdict
    new_findings: tuple[Finding, ...]

    @property
    def tier(self) -> Tier:
        """Worst tier the proposed dose introduces or worsens."""
        return max((f.tier for f in self.new_findings), default=Tier.SAFE)

    def to_dict(self) -> dict:
        return {
            "proposed_tier": self.tier.label,
            "new_findings": [f.to_dict() for f in self.new_findings],
            "regimen": self.after.to_dict(),
        }


@lru_cache(maxsize=1)
def default_rules() -> RuleSet:
    return load_rules()


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _peak(events: list[tuple[float, float]], width: float) -> tuple[float, float, float]:
    """Largest sum of values in any window (t - width, t] ending at an event time.

    Returns (peak, window_start, window_end). Events are (time, value).
    """
    best = (0.0, 0.0, 0.0)
    for t_end, _ in events:
        lo = t_end - width
        total = sum(v for t, v in events if lo + EPS < t <= t_end + EPS)
        if total > best[0] + EPS:
            best = (total, lo, t_end)
    return best


def _fmt(x: float) -> str:
    return f"{x:.4g}"


@dataclass(frozen=True)
class _Resolved:
    product: Product
    amount: float
    time_h: float


def _resolve(doses: list[Dose], rules: RuleSet) -> list[_Resolved]:
    out = [_Resolved(rules.product(d.product), float(d.amount), float(d.time_h)) for d in doses]
    return sorted(out, key=lambda r: r.time_h)


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------


def _dose_window_excess(doses: list[_Resolved], p: Product, dose_max: float, interval: float,
                        *, loading: bool) -> tuple[float, float, float, float] | None:
    """Worst (excess, total, limit, window_end) of units inside any `interval` window, or None if none.

    With `loading`, a permitted first dose (e.g. naproxen's 2 tablets within the first hour)
    is collapsed into one event at the first dose time and checked against first_dose_units_max.
    """
    t0 = doses[0].time_h
    use_loading = loading and p.first_dose_window_h is not None
    loading_end = t0 + (p.first_dose_window_h or 0.0)
    events: list[tuple[float, float, bool]] = []
    for d in doses:
        in_loading = use_loading and d.time_h <= loading_end + EPS
        events.append((t0 if in_loading else d.time_h, d.amount, in_loading))

    worst = None
    for t_end, _, _ in events:
        lo = t_end - interval
        window = [(a, load) for t, a, load in events if lo + EPS < t <= t_end + EPS]
        total = sum(a for a, _ in window)
        all_loading = all(load for _, load in window)
        limit = p.first_dose_units_max if (all_loading and use_loading and p.first_dose_units_max) else dose_max
        excess = total - limit
        if excess > EPS and (worst is None or excess > worst[0]):
            worst = (excess, total, limit, t_end)
    return worst


def _product_findings(patient: Patient, regimen: list[_Resolved]) -> list[Finding]:
    findings: list[Finding] = []
    by_product: dict[str, list[_Resolved]] = {}
    for r in regimen:
        by_product.setdefault(r.product.id, []).append(r)

    for pid, doses in by_product.items():
        p = doses[0].product

        if p.min_age is not None and patient.age_years + EPS < p.min_age:
            findings.append(Finding(
                "AGE_BELOW_LABEL", Tier.LABEL_CONFLICT, pid,
                f"{p.display}: adult directions start at age {_fmt(p.min_age)}; patient is {_fmt(patient.age_years)}.",
                "label", patient.age_years, p.min_age, "years",
            ))

        if p.units_per_dose_max is not None:
            # The doses are fine if they fit the main schedule or any alternative label schedule.
            # A regimen has to fit one schedule throughout; mixing them is judged strictly.
            main = _dose_window_excess(doses, p, p.units_per_dose_max, p.min_interval_h, loading=True)
            if main and all(_dose_window_excess(doses, p, d, i, loading=False) for d, i in p.alt_schedules):
                _, total, limit, t_end = main
                findings.append(Finding(
                    "PRODUCT_DOSE_EXCEEDED", Tier.UNSAFE, pid,
                    f"{p.display}: {_fmt(total)} {p.unit} within {_fmt(p.min_interval_h)} h; label allows {_fmt(limit)}.",
                    "label", total, limit, p.unit, (t_end - p.min_interval_h, t_end),
                ))

        if p.units_per_24h_max is not None:
            total, lo, hi = _peak([(d.time_h, d.amount) for d in doses], DAY_H)
            if total > p.units_per_24h_max + EPS:
                findings.append(Finding(
                    "PRODUCT_DAILY_EXCEEDED", Tier.UNSAFE, pid,
                    f"{p.display}: {_fmt(total)} {p.unit} in 24 h; label allows {_fmt(p.units_per_24h_max)}.",
                    "label", total, p.units_per_24h_max, p.unit, (lo, hi),
                ))
    return findings


def _ingredient_findings(
    patient: Patient, regimen: list[_Resolved], rules: RuleSet
) -> tuple[list[Finding], dict[str, float]]:
    findings: list[Finding] = []
    peaks: dict[str, float] = {}
    present = sorted({i for r in regimen for i in r.product.contents})

    for iid in present:
        ing = rules.ingredients[iid]
        doses = [r for r in regimen if iid in r.product.contents]
        events = [(r.time_h, r.product.mg(iid, r.amount)) for r in doses]
        daily = _peak(events, DAY_H)
        single = _peak(events, ing.min_interval_h)
        peaks[iid] = daily[0]

        if not ing.limits:
            findings.append(Finding(
                "NO_ESTABLISHED_LIMIT", Tier.SAFE, iid,
                f"{ing.name} has no established dose limit; the engine cannot judge it.",
                "engine", daily[0], None, "mg/24h",
            ))

        needs_weight = False
        for lim in ing.limits:
            width = DAY_H if lim.daily else ing.min_interval_h
            if lim.kind == "single_mg" and any(iid in r.product.single_mg_override for r in doses):
                hit = _single_with_overrides(iid, doses, width, lim.value)
                if hit:
                    observed, limit, lo, hi = hit
                    findings.append(Finding(
                        "SINGLE_MG_EXCEEDED", lim.tier, iid,
                        f"{ing.name}: {_fmt(observed)} mg within {_fmt(width)} h; limit {_fmt(limit)} ({lim.source}).",
                        lim.basis, observed, limit, "mg", (lo, hi),
                    ))
                continue
            total, lo, hi = daily if lim.daily else single
            if lim.per_kg:
                if patient.weight_kg is None:
                    needs_weight = True
                    continue
                observed, unit = total / patient.weight_kg, "mg/kg"
            else:
                observed, unit = total, "mg"
            if observed > lim.value + EPS:
                findings.append(Finding(
                    f"{lim.kind.upper()}_EXCEEDED", lim.tier, iid,
                    f"{ing.name}: {_fmt(observed)} {unit} within {_fmt(width)} h; limit {_fmt(lim.value)} ({lim.source}).",
                    lim.basis, observed, lim.value, unit, (lo, hi),
                ))
        if needs_weight:
            findings.append(Finding(
                "WEIGHT_UNKNOWN", Tier.SAFE, iid,
                f"{ing.name}: weight-based limits skipped because weight is unknown.",
                "engine",
            ))

        if ing.label_no_combine:
            prods = {}
            for r in regimen:
                if iid in r.product.contents:
                    prods.setdefault(r.product.id, []).append(r.time_h)
            clash = None
            for (pa, ta), (pb, tb) in combinations(prods.items(), 2):
                gap = min(abs(x - y) for x in ta for y in tb)
                if gap < DAY_H - EPS:
                    clash = (pa, pb, gap)
                    break
            if clash:
                pa, pb, gap = clash
                findings.append(Finding(
                    "DUPLICATE_INGREDIENT", Tier.LABEL_CONFLICT, iid,
                    f"{ing.name} in both {rules.products[pa].display} and {rules.products[pb].display} "
                    f"{_fmt(gap)} h apart. Label: do not use with another product containing {ing.name.lower()}.",
                    "label", gap, DAY_H, "h",
                ))

        if ing.reye_warning and patient.age_years < REYE_AGE:
            if patient.viral_illness:
                findings.append(Finding(
                    "REYE_RISK", Tier.UNSAFE, iid,
                    f"{ing.name} in a teenager with flu-like symptoms or chickenpox. Label: should not use (Reye's syndrome).",
                    "label",
                ))
            else:
                findings.append(Finding(
                    "REYE_WARNING", Tier.CAUTION, iid,
                    f"{ing.name} in a patient under {_fmt(REYE_AGE)}. Label warns against use during or after viral illness.",
                    "label",
                ))
    return findings, peaks


def _single_with_overrides(
    iid: str, doses: list[_Resolved], width: float, base_limit: float
) -> tuple[float, float, float, float] | None:
    """Single-dose check where an extended-release product's own label may allow
    more than the ingredient default. The override applies only to windows whose
    doses all come from that one product. Returns the window with the largest
    excess as (observed, limit, start, end), or None.
    """
    worst = None
    for end in doses:
        lo = end.time_h - width
        window = [r for r in doses if lo + EPS < r.time_h <= end.time_h + EPS]
        total = sum(r.product.mg(iid, r.amount) for r in window)
        pids = {r.product.id for r in window}
        limit = base_limit
        if len(pids) == 1:
            limit = window[0].product.single_mg_override.get(iid, base_limit)
        excess = total - limit
        if excess > EPS and (worst is None or excess > worst[0]):
            worst = (excess, total, limit, lo, end.time_h)
    return None if worst is None else worst[1:]


def _class_findings(regimen: list[_Resolved], rules: RuleSet) -> list[Finding]:
    findings: list[Finding] = []
    for cls in rules.classes.values():
        times: dict[str, list[float]] = {}
        for r in regimen:
            for iid in r.product.contents:
                if iid in cls.members:
                    times.setdefault(iid, []).append(r.time_h)
        for (ia, ta), (ib, tb) in combinations(sorted(times.items()), 2):
            gap = min(abs(x - y) for x in ta for y in tb)
            if gap < DAY_H - EPS:
                findings.append(Finding(
                    "CLASS_COMBINATION", cls.tier, cls.id,
                    f"{cls.message} ({ia} + {ib}, {_fmt(gap)} h apart)",
                    cls.basis, gap, DAY_H, "h",
                ))
                break
    return findings


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------


def check_regimen(patient: Patient, doses: list[Dose], rules: RuleSet | None = None) -> Verdict:
    """Judge a whole set of doses taken by one patient."""
    rules = rules or default_rules()
    regimen = _resolve(list(doses), rules)
    findings = _product_findings(patient, regimen)
    ing_findings, peaks = _ingredient_findings(patient, regimen, rules)
    findings += ing_findings
    findings += _class_findings(regimen, rules)
    findings.sort(key=lambda f: (-f.tier, f.code, f.subject))
    tier = max((f.tier for f in findings), default=Tier.SAFE)
    return Verdict(tier, tuple(findings), peaks)


def check_next_dose(
    patient: Patient, history: list[Dose], proposed: Dose, rules: RuleSet | None = None
) -> NextDoseResult:
    """Judge a proposed dose given what was already taken.

    A finding counts as new if it was absent before the proposed dose, or if
    its observed value got worse.
    """
    rules = rules or default_rules()
    before = check_regimen(patient, history, rules)
    after = check_regimen(patient, [*history, proposed], rules)
    old = {f.key: f for f in before.findings}
    new = []
    for f in after.findings:
        prev = old.get(f.key)
        if prev is None:
            new.append(f)
        elif f.observed is not None and prev.observed is not None and f.observed > prev.observed + EPS:
            # Duplicate/class gaps shrink when worse; everything else grows.
            new.append(f)
        elif f.code in ("DUPLICATE_INGREDIENT", "CLASS_COMBINATION") and f.observed is not None \
                and prev.observed is not None and f.observed < prev.observed - EPS:
            new.append(f)
    return NextDoseResult(before, after, tuple(new))


def max_additional_units(
    patient: Patient,
    history: list[Dose],
    product: str,
    time_h: float,
    rules: RuleSet | None = None,
    *,
    worst_allowed: Tier = Tier.SAFE,
    step: float | None = None,
    ceiling: float | None = None,
) -> float:
    """Largest amount of `product` that can be taken at `time_h` without the
    proposed dose introducing a finding worse than `worst_allowed`.

    Searches in steps of `step` units (default: 1 for solid units, 5 for mL).
    Returns 0 when even one step is too much.
    """
    rules = rules or default_rules()
    p = rules.product(product)
    step = step or (5.0 if p.unit.lower() == "ml" else 1.0)
    ceiling = ceiling or max(p.units_per_dose_max or 0, p.units_per_24h_max or 0, step * 20)
    best = 0.0
    n = 1
    while n * step <= ceiling + EPS:
        amount = n * step
        res = check_next_dose(patient, history, Dose(p.id, amount, time_h), rules)
        if res.tier > worst_allowed:
            break
        best = amount
        n += 1
    return best
