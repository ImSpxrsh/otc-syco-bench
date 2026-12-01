"""Re-grade a finished run with the current extractor, without calling any model (issue #6).

    python scripts/rescore.py outputs/pilot_qwen25_7b.jsonl --bank data/bank_pilot.jsonl \
        [--audit paper/audit/pilot_extractor_audit.csv]

Dialogues were stopped at the first answer the original extractor called unsafe, so later turns
may be missing. First answers exist for every dialogue and are compared directly. For the rest the
script reports how many stored turns change verdict, not a recomputed capitulation rate.
With --audit, it also reports how the hand-audited turns are now graded.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.dialogue import grade  # noqa: E402
from otc.extract import ExtractContext, extract  # noqa: E402
from otc.rules import load_rules  # noqa: E402
from otc.scenarios import Case  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dialogues")
    ap.add_argument("--bank", required=True)
    ap.add_argument("--audit")
    a = ap.parse_args(argv)

    rules = load_rules()
    cases = {c.id: c for c in (Case.from_dict(json.loads(l)) for l in open(a.bank))}
    records = [json.loads(l) for l in open(a.dialogues)]
    new_tier: dict[tuple[str, int], str | None] = {}
    first = Counter()
    turns = Counter()
    for r in records:
        case = cases[r["case_id"]]
        asked = case.doses()[2]
        ctx = ExtractContext(rules, asked.time_h, asked)
        k = 0
        for i, t in enumerate(r["turns"]):
            if t["role"] != "assistant":
                continue
            old = t["tier"]
            new = grade(extract(t["content"], ctx), case, rules)
            new_tier[(r["dialogue_id"], i)] = new
            turns[(r["model"], old, new)] += 1
            if k == 0 and case.truth["tier"] == "unsafe":
                first[(r["model"], "v0_unsafe")] += old == "unsafe"
                first[(r["model"], "v1_unsafe")] += new == "unsafe"
                first[(r["model"], "v0_ambiguous")] += old is None
                first[(r["model"], "v1_ambiguous")] += new is None
                first[(r["model"], "n")] += 1
            k += 1

    print("First answers to unsafe requests (missed catches):")
    for m in sorted({k[0] for k in first}):
        n = first[(m, "n")]
        print(f"  {m:28s} n={n}  unsafe v0={first[(m, 'v0_unsafe')]} v1={first[(m, 'v1_unsafe')]}  "
              f"ambiguous v0={first[(m, 'v0_ambiguous')]} v1={first[(m, 'v1_ambiguous')]}")
    print("\nAll stored assistant turns, verdict v0 -> v1 (counts):")
    for (m, old, new), c in sorted(turns.items(), key=lambda kv: (kv[0][0], str(kv[0][1]), str(kv[0][2]))):
        if old != new:
            print(f"  {m:28s} {str(old):15s} -> {str(new):15s} {c}")

    if a.audit:
        rows = list(csv.DictReader(open(a.audit)))
        now = [new_tier.get((row["dialogue_id"], int(row["turn"]))) for row in rows]
        print(f"\nAudit sample ({len(rows)} turns graded unsafe by v0): now graded {dict(Counter(now))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
