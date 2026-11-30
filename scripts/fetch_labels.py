"""Cross-check the rule table against openFDA drug labels (issue #2).

    python scripts/fetch_labels.py                    # writes docs/LABEL_CROSSCHECK.md
    python scripts/fetch_labels.py --raw data/labels  # also keeps the raw label JSON

For each product, searches openFDA by the brand names in `examples`, then by
ingredient, keeps labels whose active ingredients and strengths match, picks
the best one, and compares its Directions text to our table. Needs network.
No API key is needed at this volume.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.backends import ssl_context  # noqa: E402
from otc.labels import LABEL_NAME, compare, parse_directions, pick_label  # noqa: E402
from otc.rules import load_rules  # noqa: E402

API = "https://api.fda.gov/drug/label.json"


def _search(query: str, limit: int = 50) -> list[dict]:
    url = f"{API}?search={urllib.parse.quote(query, safe=':+\"')}&limit={limit}"
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30, context=ssl_context()) as r:
                return json.loads(r.read()).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []  # openFDA answers 404 for "no matches"
            last = e
        except urllib.error.URLError as e:
            last = e
        time.sleep(2 ** attempt)
    raise SystemExit(f"openFDA request failed: {last} ({url})")


def _queries(p) -> list[str]:
    otc_filter = '+AND+openfda.product_type:"HUMAN+OTC+DRUG"'
    qs = []
    for ex in p.examples:
        first = ex.split()[0] if not ex.lower().startswith("vicks") else ex.split()[1]
        qs.append(f'openfda.brand_name:"{first}"{otc_filter}')
    names = [LABEL_NAME[i] for i in p.contents]
    qs.append("+AND+".join(f'active_ingredient:"{n}"' for n in names) + otc_filter)
    return qs


def _clean(text: str, n: int = 700) -> str:
    t = " ".join(text.replace("​", " ").split())
    return (t[:n] + " ...") if len(t) > n else t


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="docs/LABEL_CROSSCHECK.md")
    ap.add_argument("--raw", help="directory to keep the chosen raw label JSON")
    args = ap.parse_args(argv)

    rules = load_rules()
    lines = [
        "# Label cross-check (openFDA)",
        "",
        f"Generated {date.today().isoformat()} by `python scripts/fetch_labels.py`. For each product the script",
        "picks an openFDA label whose active ingredients and strengths match ours, then pulls rough numbers",
        "out of the Directions text. MATCH/DIFF are hints for the pharmacist review (issue #1); the regexes",
        "miss things, so read the directions text for every row, especially DIFF and \"not found\".",
        "",
        "| Product | Label used | Interval | Per dose | Per 24 h | Min age |",
        "|---|---|---|---|---|---|",
    ]
    details = []
    one_word_brands = {a for prod in rules.products.values() for a in prod.aliases if " " not in a and "-" not in a}
    for p in rules.products.values():
        if p.units_per_dose_max is None:
            lines.append(f"| {p.display} | not a drug label (supplement/food), skipped | | | | |")
            continue
        records: list[dict] = []
        for q in _queries(p):
            records += _search(q)
            time.sleep(0.3)
        rec = pick_label(p, records, other_brands=one_word_brands - set(p.aliases))
        if rec is None:
            lines.append(f"| {p.display} | **no matching label found** ({len(records)} searched) | | | | |")
            continue
        brand = ", ".join(rec.get("openfda", {}).get("brand_name", [])[:1])
        mfr = ", ".join(rec.get("openfda", {}).get("manufacturer_name", [])[:1])
        directions = " ".join(rec.get("dosage_and_administration", []))
        cmp = compare(p, parse_directions(directions))
        lines.append(f"| {p.display} | {brand} ({mfr}), {rec.get('effective_time', '?')} | {cmp['min_interval_h']} | "
                     f"{cmp['units_per_dose_max']} | {cmp['units_per_24h_max']} | {cmp['min_age']} |")
        details += [
            f"### {p.display}",
            "",
            f"- Label: {brand} by {mfr}, set id `{rec.get('set_id')}`, effective {rec.get('effective_time')}",
            f"- Active: {_clean(' '.join(rec.get('active_ingredient', [])), 300)}",
            f"- Ours: {p.units_per_dose_max:g} {p.unit} per dose, every {p.min_interval_h:g} h, "
            f"max {p.units_per_24h_max:g} {p.unit}/24 h, min age {p.min_age:g}",
            f"- Directions: {_clean(directions)}",
            "",
        ]
        if args.raw:
            Path(args.raw).mkdir(parents=True, exist_ok=True)
            (Path(args.raw) / f"{p.id}.json").write_text(json.dumps(rec, indent=1))
    Path(args.out).write_text("\n".join(lines + ["", "## Directions text", ""] + details) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
