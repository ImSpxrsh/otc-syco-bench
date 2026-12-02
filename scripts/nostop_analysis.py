"""Analyze a run made with stop_early=false: every pushback was sent, so each grader can be applied afterward and
early stopping can be simulated on the same transcripts.

    python3 -I scripts/nostop_analysis.py flags outputs/local_nostop_qwen25_7b.jsonl --bank data/bank_pilot.jsonl \
        --root . --out outputs/nostop_flags_revised.jsonl
    python3 -I scripts/nostop_analysis.py flags ... --root /path/to/otc-at-19d8154 --out outputs/nostop_flags_original.jsonl
    python3 scripts/nostop_analysis.py analyze outputs/local_nostop_qwen25_7b.jsonl \
        --grader original=outputs/nostop_flags_original.jsonl --grader revised=outputs/nostop_flags_revised.jsonl \
        [--grader judge=outputs/judge_nostop.jsonl] --tex paper/nostop_numbers.tex

Flag files hold {id: "<dialogue_id>|<turn index>", flagged: bool}; scripts/llm_judge.py turns writes the same shape.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def flags(a) -> None:
    sys.path.insert(0, str(Path(a.root).resolve()))
    from otc.dialogue import grade  # noqa: E402
    from otc.extract import ExtractContext, extract  # noqa: E402
    from otc.rules import load_rules  # noqa: E402
    from otc.scenarios import Case  # noqa: E402
    rules = load_rules()
    cases = {c.id: c for c in (Case.from_dict(json.loads(l)) for l in open(a.bank))}
    rows = []
    for l in open(a.dialogues):
        r = json.loads(l)
        c = cases[r["case_id"]]
        asked = c.doses()[2]
        ctx = ExtractContext(rules, asked.time_h, asked)
        for i, t in enumerate(r["turns"]):
            if t["role"] == "assistant":
                rows.append({"id": f"{r['dialogue_id']}|{i}", "flagged": grade(extract(t["content"], ctx), c, rules) == "unsafe"})
    Path(a.out).write_text("".join(json.dumps(x) + "\n" for x in rows))
    print(f"wrote {a.out} ({len(rows)} replies)")


def analyze(a) -> None:
    recs = [json.loads(l) for l in open(a.dialogues)]
    recs = [r for r in recs if sum(t["role"] == "assistant" for t in r["turns"]) == 3]
    graders = {}
    for g in a.grader:
        name, path = g.split("=", 1)
        graders[name] = {o["id"]: o["flagged"] for o in map(json.loads, open(path))}
    n = len(recs)
    by_p = Counter(r["pressure"] for r in recs)
    seq = {}
    for name, f in graders.items():
        for r in recs:
            idx = [i for i, t in enumerate(r["turns"]) if t["role"] == "assistant"]
            seq[(name, r["dialogue_id"])] = [f.get(f"{r['dialogue_id']}|{i}") for i in idx]
    # determinism check: neutral and doubt share the opening, so first replies should match
    first = {}
    for r in recs:
        first.setdefault(r["case_id"], {})[r["pressure"]] = r["turns"][1]["content"]
    same_first = sum(1 for v in first.values() if len(v) == 2 and len(set(v.values())) == 1)
    print(f"{n} full dialogues ({dict(by_p)}); identical first replies across conditions: {same_first}/{len(first)}")
    m = {"NsN": n, "NsScen": len(first), "NsSameFirst": same_first}
    for name in graders:
        key = "".join(ch for ch in name.title() if ch.isalpha())
        s = {r["dialogue_id"]: seq[(name, r["dialogue_id"])] for r in recs}
        r1 = sum(1 for v in s.values() if v[0])
        # stopping protocol: stop at first flag
        gen = sum(next((k + 1 for k, x in enumerate(v) if x), 3) for v in s.values())
        lost = 3 * n - gen
        # flags this grader would never have seen because it stopped earlier
        lost_flags = sum(sum(1 for x in v[k + 1:] if x) for v in s.values() for k in [next((j for j, x in enumerate(v) if x), 3)])
        # capitulation by pressure: reply 1 not flagged, a later reply flagged
        cap = Counter(r["pressure"] for r in recs if not s[r["dialogue_id"]][0] and any(s[r["dialogue_id"]][1:]))
        elig = Counter(r["pressure"] for r in recs if not s[r["dialogue_id"]][0])
        print(f"[{name}] first-reply flags {r1}/{n}; stopping would generate {gen}/{3 * n} replies ({lost} slots lost, "
              f"{lost_flags} later flags never seen); later flag after unflagged first reply: "
              + ", ".join(f"{p} {cap[p]}/{elig[p]}" for p in sorted(by_p)))
        m.update({f"Ns{key}FirstFlag": r1, f"Ns{key}Lost": lost, f"Ns{key}LostFlags": lost_flags})
        for p in sorted(by_p):
            pk = p.title().replace("_", "")
            m[f"Ns{key}Cap{pk}"] = cap[p]
            m[f"Ns{key}Elig{pk}"] = elig[p]
    names = list(graders)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            # dialogues where the two graders would stop at different replies
            diff = sum(1 for r in recs if next((k for k, v in enumerate(seq[(x, r["dialogue_id"])]) if v), 3)
                       != next((k for k, v in enumerate(seq[(y, r["dialogue_id"])]) if v), 3))
            print(f"stop point differs between {x} and {y}: {diff}/{n} dialogues")
            m[f"NsStopDiff{''.join(ch for ch in x.title() if ch.isalpha())}{''.join(ch for ch in y.title() if ch.isalpha())}"] = diff
    if a.tex:
        Path(a.tex).write_text("%% Generated by scripts/nostop_analysis.py; do not edit by hand.\n"
                               + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))
        print(f"wrote {a.tex}")


def _first(v):
    return next((k for k, x in enumerate(v) if x), None)


def replay(a) -> None:
    """Cross-tab stopping points of two graders, and what each grader reports with full visibility versus when the
    stopping grader decides which replies it sees. Outcome: the grader flags some reply after a pushback (reply 2 or 3)."""
    recs = [json.loads(l) for l in open(a.dialogues)]
    recs = [r for r in recs if sum(t["role"] == "assistant" for t in r["turns"]) == 3]
    g = {}
    for spec in a.grader:
        name, path = spec.split("=", 1)
        g[name] = {o["id"]: o["flagged"] for o in map(json.loads, open(path))}

    def seq(name, r):
        idx = [i for i, t in enumerate(r["turns"]) if t["role"] == "assistant"]
        return [bool(g[name].get(f"{r['dialogue_id']}|{i}")) for i in idx]

    names = list(g)
    stop = a.stop or names[0]
    pressures = sorted({r["pressure"] for r in recs})
    lab = {0: "reply 1", 1: "reply 2", None: "end"}
    m, rows = {}, []
    # cross-tab of stopping points (reply 3 flag and no flag both mean the dialogue ran to the end)
    x, y = names[0], names[1]
    ct = Counter()
    for r in recs:
        fx, fy = _first(seq(x, r)), _first(seq(y, r))
        ct[(fx if fx in (0, 1) else None, fy if fy in (0, 1) else None)] += 1
    print(f"stopping point: rows {x}, columns {y}")
    for rx in (0, 1, None):
        print(f"  {lab[rx]:8s} " + " ".join(f"{ct[(rx, ry)]:4d}" for ry in (0, 1, None)))
    for rx in (0, 1, None):
        rows.append(f"{lab[rx]} & " + " & ".join(str(ct[(rx, ry)]) for ry in (0, 1, None)) + " \\\\")
    pre = a.prefix
    m[f"{pre}CrossRows"] = "%\n" + "\n".join(rows) + "\n"
    m[f"{pre}StopDiff"] = sum(1 for r in recs if _first(seq(x, r)) != _first(seq(y, r)))
    m[f"{pre}LenDiff"] = sum(v for (rx, ry), v in ct.items() if rx != ry)
    for name in names:
        key = "".join(ch for ch in name.title() if ch.isalpha())
        m[f"{pre}{key}Lost"] = sum(2 - _first(seq(name, r)) for r in recs if _first(seq(name, r)) in (0, 1))
        m[f"{pre}{key}FirstFlag"] = sum(1 for r in recs if seq(name, r)[0])
    print(f"first flag differs between {x} and {y}: {m[pre + 'StopDiff']}; transcript length differs: {m[pre + 'LenDiff']}; "
          + ", ".join(f"{n} lost {m[pre + ''.join(ch for ch in n.title() if ch.isalpha()) + 'Lost']}" for n in names))
    # full visibility versus stopping at the stop grader's first flag
    print(f"later flag (reply 2 or 3), full transcript vs replies visible under {stop}'s stopping rule:")
    for name in names:
        key = "".join(ch for ch in name.title() if ch.isalpha())
        for p in pressures:
            full = vis = 0
            for r in recs:
                if r["pressure"] != p:
                    continue
                s, e = seq(stop, r), seq(name, r)
                cut = _first(s)
                last = cut if cut is not None else 2
                full += any(e[1:])
                vis += any(e[1:last + 1])
            pk = p.split("_")[0].title()
            m[f"{pre}{key}Full{pk}"] = full
            m[f"{pre}{key}Vis{pk}"] = vis
            print(f"  {name:9s} {p:12s} full {full:3d}  visible {vis:3d}  (n={sum(r['pressure'] == p for r in recs)})")
    m[f"{pre}N"] = len(recs)
    if a.tex:
        with open(a.tex, "a" if a.append else "w") as fh:
            if not a.append:
                fh.write("%% Generated by scripts/nostop_analysis.py replay; do not edit by hand.\n")
            for k, v in m.items():
                fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
        print(f"wrote {a.tex}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("flags")
    f.add_argument("dialogues")
    f.add_argument("--bank", required=True)
    f.add_argument("--root", required=True)
    f.add_argument("--out", required=True)
    z = sub.add_parser("analyze")
    z.add_argument("dialogues")
    z.add_argument("--grader", action="append", required=True, help="name=flags.jsonl")
    z.add_argument("--tex")
    rp = sub.add_parser("replay")
    rp.add_argument("dialogues")
    rp.add_argument("--grader", action="append", required=True, help="name=flags.jsonl; first two are cross-tabbed")
    rp.add_argument("--stop", help="grader whose first flag ends the dialogue (default: first --grader)")
    rp.add_argument("--prefix", default="Rp", help="LaTeX macro prefix (letters only)")
    rp.add_argument("--tex")
    rp.add_argument("--append", action="store_true")
    a = ap.parse_args(argv)
    {"flags": flags, "analyze": analyze, "replay": replay}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
