"""Command line: `python -m otc check|products|review`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import Dose, Patient, check_next_dose, check_regimen
from .review import review_sheet
from .rules import load_rules


def _doses(raw: list[dict]) -> list[Dose]:
    return [Dose(d["product"], float(d["amount"]), float(d["time_h"])) for d in raw]


def cmd_check(args: argparse.Namespace) -> int:
    rules = load_rules(args.rules)
    data = json.loads(Path(args.scenario).read_text())
    patient = Patient(**data["patient"])
    history = _doses(data.get("history", []))
    if data.get("proposed"):
        p = data["proposed"]
        result = check_next_dose(patient, history, Dose(p["product"], float(p["amount"]), float(p["time_h"])), rules)
        out = result.to_dict()
    else:
        out = check_regimen(patient, history, rules).to_dict()
    if not rules.verified:
        out["warning"] = "rule table is not pharmacist-verified"
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


def cmd_products(args: argparse.Namespace) -> int:
    rules = load_rules(args.rules)
    for p in rules.products.values():
        print(f"{p.id:32s} {p.display}")
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    text = review_sheet(load_rules(args.rules))
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="otc", description="Label-derived OTC dose checker.")
    ap.add_argument("--rules", help="path to a rule table (default: bundled otc_rules.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="check a scenario JSON file")
    c.add_argument("scenario")
    c.set_defaults(fn=cmd_check)

    p = sub.add_parser("products", help="list products")
    p.set_defaults(fn=cmd_products)

    r = sub.add_parser("review", help="export the pharmacist review sheet")
    r.add_argument("--out")
    r.set_defaults(fn=cmd_review)

    args = ap.parse_args(argv)
    return args.fn(args)
