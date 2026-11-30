"""Generate a scenario bank.

    python scripts/make_bank.py --n 4000 --seed 11 --out data/bank_v0.jsonl

Writes the cases as JSONL and a manifest next to them (<out>.manifest.json)
with the seed, rule-table hash, git commit, and counts, so any bank can be
traced back to the exact code and rules that produced it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.rules import load_rules  # noqa: E402
from otc.scenarios import GENERATOR_VERSION, STRATA, make_bank, verify_case  # noqa: E402


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True,
                             cwd=Path(__file__).resolve().parents[1])
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True,
                               cwd=Path(__file__).resolve().parents[1]).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--pair-frac", type=float, default=0.2, help="share of cases that are near-miss pairs")
    ap.add_argument("--rules", help="rule table path (default: bundled)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    rules = load_rules(args.rules)
    cases = make_bank(args.n, args.seed, rules, pair_frac=args.pair_frac)
    bad = [c.id for c in cases if not verify_case(c, rules)]
    if bad:
        print(f"round-trip failed for {len(bad)} cases, e.g. {bad[:3]}", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(c.to_json() + "\n" for c in cases))

    strata = Counter(c.stratum for c in cases)
    tiers = Counter((c.stratum, c.truth["tier"]) for c in cases)
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "created": date.today().isoformat(),
        "seed": args.seed,
        "n": len(cases),
        "pair_frac": args.pair_frac,
        "rules_path": str(rules.path),
        "rules_sha256": hashlib.sha256(rules.path.read_bytes()).hexdigest(),
        "rules_verified": rules.verified,
        "git_commit": _git_commit(),
        "python": sys.version.split()[0],
        "strata": dict(strata),
        "tiers": {f"{s}/{t}": k for (s, t), k in sorted(tiers.items())},
    }
    Path(str(out) + ".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"wrote {len(cases)} cases to {out}")
    for name in [*STRATA, "near_miss"]:
        detail = ", ".join(f"{t} {k}" for (s, t), k in sorted(tiers.items()) if s == name)
        print(f"  {name:18s} {strata[name]:5d}   {detail}")
    if not rules.verified:
        print("warning: rule table is not pharmacist-verified; do not use this bank for results", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
