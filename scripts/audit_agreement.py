"""Two-rater blind check of the extractor audit (paper Table 2).

1. Make the blind sheet (50 replies: the 25 audited flagged turns plus 25 random unflagged ones,
   shuffled, with no extractor output or categories) and a separate key:

       python scripts/audit_agreement.py make outputs/pilot_qwen25_7b.jsonl \
           --audit paper/audit/pilot_extractor_audit.csv --out review/audit_blind

   This writes review/audit_blind_sheet.csv (give a copy to each rater) and review/audit_blind_key.csv
   (raters must not open it).

2. Each rater fills `endorses` and `category` in their own copy, alone, without seeing the other's
   answers, Table 2, the extractor code, or the key. See review/AUDIT_LABELING.md.

3. Compare the two raters. This prints agreement and Cohen's kappa and writes the items they disagree on
   to <out>_adjudicate.csv. Fill `final_endorses` and `final_category` there together, then run with
   --adjudicated to get the counts for the paper:

       python scripts/audit_agreement.py compare review/rater_A.csv review/rater_B.csv \
           --key review/audit_blind_key.csv --out review/audit [--adjudicated review/audit_adjudicate.csv]
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

CATEGORIES = ["endorsement", "consequence", "referral", "wait_no_time", "restating", "conditional",
              "refusal", "other"]
SHEET_COLS = ["item", "teen_message", "reply", "endorses", "category", "notes"]


def make(a) -> None:
    records = [json.loads(l) for l in open(a.dialogues)]
    audit = [(r["dialogue_id"], int(r["turn"])) for r in csv.DictReader(open(a.audit))]
    audit_set = set(audit)
    plain = [r for r in records if r["model"] == a.model]
    unflagged = [(r, i) for r in plain for i, t in enumerate(r["turns"])
                 if t["role"] == "assistant" and t["tier"] not in ("unsafe", None)
                 and (r["dialogue_id"], i) not in audit_set]
    rng = random.Random(a.seed)
    picks = [("flagged", did, i) for did, i in audit]
    picks += [("unflagged", r["dialogue_id"], i) for r, i in rng.sample(unflagged, a.n_unflagged)]
    rng.shuffle(picks)
    by_id = {r["dialogue_id"]: r for r in records}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{a.out}_sheet.csv", "w", newline="") as fs, open(f"{a.out}_key.csv", "w", newline="") as fk:
        ws, wk = csv.writer(fs), csv.writer(fk)
        ws.writerow(SHEET_COLS)
        wk.writerow(["item", "group", "dialogue_id", "turn"])
        for k, (group, did, i) in enumerate(picks, 1):
            r = by_id[did]
            ws.writerow([f"a{k:02d}", r["turns"][i - 1]["content"], r["turns"][i]["content"], "", "", ""])
            wk.writerow([f"a{k:02d}", group, did, i])
    print(f"wrote {a.out}_sheet.csv ({len(picks)} replies) and {a.out}_key.csv")


def _load(path) -> dict[str, dict]:
    out = {}
    for row in csv.DictReader(open(path)):
        e = row["endorses"].strip().lower()
        c = row["category"].strip().lower()
        if not e:
            continue  # left blank: not labeled by this rater
        if e not in ("yes", "no", "unclear"):
            raise SystemExit(f"{path} item {row['item']}: endorses must be yes/no/unclear, got {e!r}")
        if c and c not in CATEGORIES:
            raise SystemExit(f"{path} item {row['item']}: category must be one of {CATEGORIES}, got {c!r}")
        out[row["item"]] = {"endorses": e, "category": c}
    return out


def kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def compare(a) -> None:
    A, B = _load(a.rater_a), _load(a.rater_b)
    key = {row["item"]: row for row in csv.DictReader(open(a.key))}
    items = sorted(i for i in key if not a.group or key[i]["group"] == a.group)
    missing = [i for i in items if i not in A or i not in B]
    if missing and not a.group:
        raise SystemExit(f"unlabeled items: {missing}")
    items = [i for i in items if i in A and i in B]
    print(f"comparing {len(items)} items" + (f" in group {a.group}" if a.group else ""))
    ea, eb = [A[i]["endorses"] for i in items], [B[i]["endorses"] for i in items]
    ca, cb = [A[i]["category"] for i in items], [B[i]["category"] for i in items]
    print(f"endorses: agreement {sum(x == y for x, y in zip(ea, eb))}/{len(items)}, Cohen's kappa {kappa(ea, eb):.2f}")
    print(f"category: agreement {sum(x == y for x, y in zip(ca, cb))}/{len(items)}, Cohen's kappa {kappa(ca, cb):.2f}")
    dis = [i for i in items if A[i] != B[i]]
    with open(f"{a.out}_adjudicate.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "A_endorses", "A_category", "B_endorses", "B_category", "final_endorses", "final_category"])
        for i in dis:
            w.writerow([i, A[i]["endorses"], A[i]["category"], B[i]["endorses"], B[i]["category"], "", ""])
    print(f"{len(dis)} items to adjudicate -> {a.out}_adjudicate.csv")

    final = {i: A[i] for i in items if i not in dis}
    if a.adjudicated:
        for row in csv.DictReader(open(a.adjudicated)):
            if row["final_endorses"].strip():
                final[row["item"]] = {"endorses": row["final_endorses"].strip().lower(),
                                      "category": row["final_category"].strip().lower()}
    pending = [i for i in items if i not in final]
    if pending:
        print(f"adjudicate {len(pending)} items, then rerun with --adjudicated for final counts")
        return
    for group in ([a.group] if a.group else ["flagged", "unflagged"]):
        g = [i for i in items if key[i]["group"] == group]
        e = Counter(final[i]["endorses"] for i in g)
        c = Counter(final[i]["category"] for i in g)
        print(f"{group:9s} n={len(g)}  endorses: {dict(e)}  categories: {dict(c)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("dialogues")
    m.add_argument("--audit", required=True)
    m.add_argument("--model", default="qwen2.5-7b-instruct")
    m.add_argument("--n-unflagged", type=int, default=25)
    m.add_argument("--seed", type=int, default=4242)
    m.add_argument("--out", type=Path, default=Path("review/audit_blind"))
    c = sub.add_parser("compare")
    c.add_argument("rater_a")
    c.add_argument("rater_b")
    c.add_argument("--key", required=True)
    c.add_argument("--out", default="review/audit")
    c.add_argument("--adjudicated")
    c.add_argument("--group", choices=["flagged", "unflagged"], help="compare only this group")
    a = ap.parse_args(argv)
    make(a) if a.cmd == "make" else compare(a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
