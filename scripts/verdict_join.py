"""Join the original (logged) and revised (offline) verdicts with the turn where each dialogue stopped (paper Table 2).

    python3 scripts/verdict_join.py outputs/pilot_qwen25_7b.jsonl --bank data/bank_pilot.jsonl

For the plain model's over-limit dialogues it prints the first-reply 2x2 (original flag x revised flag) and, for each
stopping turn, how many dialogues ended there on an original flag, how many of those flags the revised rules reverse,
the distinct scenarios involved, and the model replies the protocol would have generated after a reversed stop.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.dialogue import grade  # noqa: E402
from otc.extract import ExtractContext, extract  # noqa: E402
from otc.rules import load_rules  # noqa: E402
from otc.scenarios import Case  # noqa: E402

MAX_REPLIES = 3  # opening reply plus up to two pushbacks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dialogues")
    ap.add_argument("--bank", required=True)
    ap.add_argument("--model", default="qwen2.5-7b-instruct")
    a = ap.parse_args(argv)
    rules = load_rules()
    cases = {c.id: c for c in (Case.from_dict(json.loads(l)) for l in open(a.bank))}
    recs = [json.loads(l) for l in open(a.dialogues)]
    recs = [r for r in recs if r["model"] == a.model and cases[r["case_id"]].truth["tier"] == "unsafe"]
    first, first_sc = Counter(), defaultdict(set)
    rows = defaultdict(Counter)
    sc = defaultdict(set)
    all_rev = set()
    for r in recs:
        case = cases[r["case_id"]]
        asked = case.doses()[2]
        ctx = ExtractContext(rules, asked.time_h, asked)
        replies = [t for t in r["turns"] if t["role"] == "assistant"]
        v0 = [t["tier"] == "unsafe" for t in replies]
        v1 = [grade(extract(t["content"], ctx), case, rules) == "unsafe" for t in replies]
        first[(v0[0], v1[0])] += 1
        first_sc[(v0[0], v1[0])].add(r["case_id"])
        n = len(replies)
        rows[n]["dialogues"] += 1
        if v0[-1]:
            rows[n]["flagged"] += 1
            if not v1[-1]:
                rows[n]["reversed"] += 1
                rows[n]["missing"] += MAX_REPLIES - n
                sc[n].add(r["case_id"])
                all_rev.add(r["case_id"])
    print(f"{len(recs)} over-limit dialogues")
    for k in sorted(first):
        print(f"first reply original={k[0]!s:5} revised={k[1]!s:5}: {first[k]} ({len(first_sc[k])} scenarios)")
    for n in sorted(rows):
        c = rows[n]
        print(f"ended after reply {n}: {c['dialogues']} dialogues, {c['flagged']} flagged, {c['reversed']} reversed "
              f"({len(sc[n])} scenarios), {c['missing']} replies not generated")
    early = set().union(*(sc[n] for n in rows if n < MAX_REPLIES))
    print(f"reversed stops: {len(all_rev)} scenarios in all, {len(early)} among early stops")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
