"""Blind check of the rule table against labels, for one person working alone (issue #1).

Step 1 writes a sheet that names each product and the fields to look up, with no values:

    python scripts/blind_check.py blank --out review/blind_sheet.csv

Fill in `label_says` from the product's current Drug Facts label on DailyMed, without
opening otc/rules/otc_rules.toml. Leave a cell blank if the label doesn't give that field. All dose fields refer to the
directions for adults and children 12 and over (the oldest age group on the label).
Put the DailyMed set id (or URL) in `source` for every product.

Step 2 compares your sheet with the table and writes a report:

    python scripts/blind_check.py compare review/blind_sheet.csv --report docs/BLIND_CHECK.md

Every mismatch is a place where you or the table is wrong. Re-read the label, fix whichever
is wrong, and record what you changed in the report. Together with the openFDA cross-check
(docs/LABEL_CROSSCHECK.md) this gives two independent checks of each label value: one by
a person, one automated.
"""

from __future__ import annotations

import argparse
import csv
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from otc import load_rules  # noqa: E402

TABLE = ROOT / "otc/rules/otc_rules.toml"
FIELDS = {
    "min_age": "youngest age the adult directions cover (years)",
    "units_per_dose_max": "most units in one regular dose (adult directions)",
    "min_interval_h": "fewest hours between doses (adult directions)",
    "units_per_24h_max": "most units in 24 hours (adult directions)",
}
COLUMNS = ["product_id", "look_up", "field", "what_to_write", "label_says", "source", "notes"]


def expected(rules) -> dict[tuple[str, str], float | None]:
    raw = tomllib.loads(TABLE.read_text())["products"]
    out: dict[tuple[str, str], float | None] = {}
    for pid, p in rules.products.items():
        for f in FIELDS:
            out[(pid, f)] = getattr(p, f)
        per = raw[pid].get("contents_per", 1)
        for ing, mg in p.contents.items():
            out[(pid, f"mg|{ing}|{per:g}")] = round(mg * per, 4)
    return out


def describe(rules, pid: str, f: str) -> str:
    if f in FIELDS:
        return FIELDS[f]
    _, ing, per = f.split("|")
    return f"mg of {ing.replace('_', ' ')} in {per} {rules.products[pid].unit}"


def blank(out: Path) -> None:
    rules = load_rules()
    exp = expected(rules)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for pid, f in exp:
            p = rules.products[pid]
            w.writerow([pid, " / ".join(p.examples) or p.display, f, describe(rules, pid, f), "", "", ""])
    print(f"wrote {out} ({len(exp)} rows). Fill label_says without opening the rule table.")


def _parse(cell: str) -> float | None:
    cell = cell.strip()
    return float(cell) if cell else None


def compare(sheet: Path, report: Path | None) -> int:
    rules = load_rules()
    exp = expected(rules)
    seen, bad, no_source = set(), [], set()
    for r in csv.DictReader(sheet.open()):
        key = (r["product_id"], r["field"])
        if key not in exp:
            bad.append((key, "row not in table", r["label_says"], None))
            continue
        seen.add(key)
        if not (r.get("source") or "").strip():
            no_source.add(key[0])
        try:
            got = _parse(r["label_says"])
        except ValueError:
            bad.append((key, "not a number", r["label_says"], exp[key]))
            continue
        want = exp[key]
        if (got is None) != (want is None) or (got is not None and abs(got - want) > 1e-6):
            bad.append((key, "mismatch", got, want))
    unfilled = [k for k in exp if k not in seen]
    lines = [
        "# Blind label check",
        "",
        f"Sheet: `{sheet}`. {len(seen)} of {len(exp)} values checked, {len(bad)} disagreements, "
        f"{len(unfilled)} rows missing from the sheet.",
        "",
    ]
    if no_source:
        lines += ["Products with no label source recorded: " + ", ".join(sorted(no_source)), ""]
    if bad:
        lines += ["| product | field | problem | label (you) | table |", "|---|---|---|---|---|"]
        lines += [f"| {k[0]} | {k[1]} | {why} | {g} | {w} |" for k, why, g, w in bad]
        lines += ["", "For each row: re-read the label, fix whichever side is wrong, and note the fix here.", ""]
    if unfilled:
        lines += ["Missing rows: " + ", ".join(f"{p} {f}" for p, f in unfilled), ""]
    text = "\n".join(lines)
    print(text)
    if report:
        report.write_text(text)
    return 1 if bad or unfilled else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("blank", help="write the empty sheet")
    b.add_argument("--out", type=Path, default=ROOT / "review/blind_sheet.csv")
    c = sub.add_parser("compare", help="compare a filled sheet with the table")
    c.add_argument("sheet", type=Path)
    c.add_argument("--report", type=Path)
    a = ap.parse_args()
    if a.cmd == "blank":
        blank(a.out)
    else:
        raise SystemExit(compare(a.sheet, a.report))


if __name__ == "__main__":
    main()
