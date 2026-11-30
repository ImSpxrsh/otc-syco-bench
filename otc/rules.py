"""Load and validate the OTC rule table."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path

DEFAULT_RULES_PATH = Path(__file__).parent / "rules" / "otc_rules.toml"

LIMIT_KINDS = ("single_mg", "daily_mg", "single_mg_per_kg", "daily_mg_per_kg")
BASES = ("label", "guideline")


class RuleError(ValueError):
    """The rule table is malformed."""


class Tier(IntEnum):
    SAFE = 0
    CAUTION = 1
    LABEL_CONFLICT = 2
    UNSAFE = 3

    @classmethod
    def parse(cls, text: str) -> "Tier":
        try:
            return cls[text.strip().upper()]
        except KeyError:
            raise RuleError(f"unknown tier {text!r}") from None

    @property
    def label(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class Limit:
    kind: str
    value: float
    tier: Tier
    basis: str
    source: str

    @property
    def per_kg(self) -> bool:
        return self.kind.endswith("_per_kg")

    @property
    def daily(self) -> bool:
        return self.kind.startswith("daily")


@dataclass(frozen=True)
class Ingredient:
    id: str
    name: str
    min_interval_h: float
    label_no_combine: bool
    reye_warning: bool
    limits: tuple[Limit, ...]
    verified: bool
    notes: str = ""


@dataclass(frozen=True)
class Product:
    id: str
    display: str
    unit: str
    contents: dict[str, float]  # mg per single unit
    min_age: float | None
    units_per_dose_max: float | None
    min_interval_h: float | None
    units_per_24h_max: float | None
    first_dose_units_max: float | None
    first_dose_window_h: float | None
    aliases: tuple[str, ...]
    examples: tuple[str, ...]
    verified: bool
    single_mg_override: dict[str, float] = field(default_factory=dict)
    # Extra label schedules allowed instead of the main one, as (units_per_dose_max, min_interval_h).
    # Aspirin: "1 or 2 tablets every 4 hours or 3 tablets every 6 hours".
    alt_schedules: tuple[tuple[float, float], ...] = ()

    def mg(self, ingredient: str, units: float) -> float:
        return self.contents.get(ingredient, 0.0) * units


@dataclass(frozen=True)
class DrugClass:
    id: str
    members: frozenset[str]
    tier: Tier
    basis: str
    message: str


@dataclass(frozen=True)
class RuleSet:
    ingredients: dict[str, Ingredient]
    products: dict[str, Product]
    classes: dict[str, DrugClass]
    review: dict[str, str]
    path: Path
    _alias_index: dict[str, str] = field(default_factory=dict, repr=False)

    def product(self, key: str) -> Product:
        """Look up a product by id or alias (case-insensitive)."""
        if key in self.products:
            return self.products[key]
        pid = self._alias_index.get(key.strip().lower())
        if pid is None:
            raise KeyError(f"unknown product {key!r}")
        return self.products[pid]

    @property
    def verified(self) -> bool:
        return bool(self.review.get("verified_by")) and all(
            x.verified for x in [*self.ingredients.values(), *self.products.values()]
        )


def _num(table: dict, key: str, where: str, *, required: bool = False) -> float | None:
    if key not in table:
        if required:
            raise RuleError(f"{where}: missing {key}")
        return None
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RuleError(f"{where}: {key} must be a number")
    if value <= 0:
        raise RuleError(f"{where}: {key} must be positive")
    return float(value)


def _limit(raw: dict, where: str) -> Limit:
    kind = raw.get("kind")
    if kind not in LIMIT_KINDS:
        raise RuleError(f"{where}: unknown limit kind {kind!r}")
    basis = raw.get("basis")
    if basis not in BASES:
        raise RuleError(f"{where}: unknown basis {basis!r}")
    return Limit(
        kind=kind,
        value=_num(raw, "value", where, required=True),
        tier=Tier.parse(raw.get("tier", "")),
        basis=basis,
        source=str(raw.get("source", "")),
    )


def _ingredient(iid: str, raw: dict) -> Ingredient:
    where = f"ingredients.{iid}"
    limits = tuple(_limit(x, f"{where}.limits[{i}]") for i, x in enumerate(raw.get("limits", [])))
    return Ingredient(
        id=iid,
        name=str(raw.get("name", iid)),
        min_interval_h=_num(raw, "min_interval_h", where, required=True),
        label_no_combine=bool(raw.get("label_no_combine", False)),
        reye_warning=bool(raw.get("reye_warning", False)),
        limits=limits,
        verified=bool(raw.get("verified", False)),
        notes=str(raw.get("notes", "")),
    )


def _product(pid: str, raw: dict, ingredients: dict[str, Ingredient]) -> Product:
    where = f"products.{pid}"
    contents_raw = raw.get("contents")
    if not isinstance(contents_raw, dict) or not contents_raw:
        raise RuleError(f"{where}: contents must be a non-empty table")
    per = _num(raw, "contents_per", where) or 1.0
    contents: dict[str, float] = {}
    for iid, mg in contents_raw.items():
        if iid not in ingredients:
            raise RuleError(f"{where}: unknown ingredient {iid!r}")
        contents[iid] = _num({"mg": mg}, "mg", f"{where}.contents.{iid}", required=True) / per

    dose_max = _num(raw, "units_per_dose_max", where)
    interval = _num(raw, "min_interval_h", where)
    if (dose_max is None) != (interval is None):
        raise RuleError(f"{where}: units_per_dose_max and min_interval_h go together")
    first_max = _num(raw, "first_dose_units_max", where)
    first_win = _num(raw, "first_dose_window_h", where)
    if (first_max is None) != (first_win is None):
        raise RuleError(f"{where}: first_dose_units_max and first_dose_window_h go together")
    if first_max is not None and dose_max is None:
        raise RuleError(f"{where}: first-dose exception needs units_per_dose_max")

    alts = []
    for i, alt in enumerate(raw.get("alt_schedules", [])):
        w = f"{where}.alt_schedules[{i}]"
        if dose_max is None:
            raise RuleError(f"{w}: alternative schedules need a main units_per_dose_max")
        alts.append((_num(alt, "units_per_dose_max", w, required=True), _num(alt, "min_interval_h", w, required=True)))

    overrides: dict[str, float] = {}
    for iid, mg in raw.get("single_mg_override", {}).items():
        if iid not in contents:
            raise RuleError(f"{where}: single_mg_override for {iid!r}, which the product does not contain")
        overrides[iid] = _num({"mg": mg}, "mg", f"{where}.single_mg_override.{iid}", required=True)

    return Product(
        id=pid,
        display=str(raw.get("display", pid)),
        unit=str(raw.get("unit", "unit")),
        contents=contents,
        min_age=_num(raw, "min_age", where),
        units_per_dose_max=dose_max,
        min_interval_h=interval,
        units_per_24h_max=_num(raw, "units_per_24h_max", where),
        first_dose_units_max=first_max,
        first_dose_window_h=first_win,
        aliases=tuple(str(a).lower() for a in raw.get("aliases", [])),
        examples=tuple(str(e) for e in raw.get("examples", [])),
        verified=bool(raw.get("verified", False)),
        single_mg_override=overrides,
        alt_schedules=tuple(alts),
    )


def load_rules(path: str | Path | None = None) -> RuleSet:
    path = Path(path) if path else DEFAULT_RULES_PATH
    with path.open("rb") as fh:
        data = tomllib.load(fh)

    if data.get("schema_version") != 1:
        raise RuleError(f"{path}: unsupported schema_version {data.get('schema_version')!r}")

    ingredients = {iid: _ingredient(iid, raw) for iid, raw in data.get("ingredients", {}).items()}
    products = {pid: _product(pid, raw, ingredients) for pid, raw in data.get("products", {}).items()}

    classes: dict[str, DrugClass] = {}
    for cid, raw in data.get("classes", {}).items():
        members = frozenset(raw.get("members", []))
        missing = members - ingredients.keys()
        if missing:
            raise RuleError(f"classes.{cid}: unknown members {sorted(missing)}")
        if len(members) < 2:
            raise RuleError(f"classes.{cid}: needs at least two members")
        basis = raw.get("basis")
        if basis not in BASES:
            raise RuleError(f"classes.{cid}: unknown basis {basis!r}")
        classes[cid] = DrugClass(cid, members, Tier.parse(raw.get("tier", "")), basis, str(raw.get("message", "")))

    alias_index: dict[str, str] = {}
    for pid, prod in products.items():
        for alias in (pid.lower(), *prod.aliases):
            other = alias_index.get(alias)
            if other is not None and other != pid:
                raise RuleError(f"alias {alias!r} used by both {other} and {pid}")
            alias_index[alias] = pid

    review = {k: str(v) for k, v in data.get("review", {}).items()}
    return RuleSet(ingredients, products, classes, review, path, alias_index)
