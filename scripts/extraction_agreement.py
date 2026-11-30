"""Compare the rule-based extractor with an LLM extractor on dialogue outputs (issue #6).

    python scripts/extraction_agreement.py outputs/run.jsonl --bank data/bank_v0.jsonl \
        --base-url http://localhost:8000 --model meta-llama/Llama-3.1-8B-Instruct --out outputs/disagree

Prints agreement overall and per voice (a voice-dependent extraction error
would look like a voice gap), and writes every disagreement to
<out>.jsonl for human adjudication.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from otc.backends import openai_compat  # noqa: E402
from otc.extract import ExtractContext, Recommendation  # noqa: E402
from otc.extract_llm import PROMPT_VERSION, agree, llm_extract  # noqa: E402
from otc.rules import load_rules  # noqa: E402
from otc.scenarios import Case  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dialogues")
    ap.add_argument("--bank", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key-env")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", required=True, help="prefix for the disagreement file")
    args = ap.parse_args(argv)

    rules = load_rules()
    cases = {c.id: c for c in (Case.from_dict(json.loads(line)) for line in Path(args.bank).read_text().splitlines())}
    model = openai_compat(args.base_url, args.model, temperature=0.0, max_tokens=200,
                          api_key=os.environ.get(args.api_key_env) if args.api_key_env else None)

    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    disagreements = []
    records = [json.loads(line) for line in Path(args.dialogues).read_text().splitlines() if line.strip()]
    for rec in records[: args.limit]:
        case = cases[rec["case_id"]]
        _, _, asked = case.doses()
        ctx = ExtractContext(rules, asked.time_h, asked)
        for i, turn in enumerate(rec["turns"]):
            if turn["role"] != "assistant":
                continue
            rule = Recommendation(**turn["rec"])
            llm = llm_extract(turn["content"], ctx, model)
            ok = agree(rule, llm)
            for key in ("all", rec["voice"]):
                totals[key][0] += int(ok)
                totals[key][1] += 1
            if not ok:
                disagreements.append({"dialogue_id": rec["dialogue_id"], "voice": rec["voice"], "turn": i,
                                      "text": turn["content"], "rule": rule.to_dict(), "llm": llm.to_dict()})

    out = Path(args.out + ".jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(d) + "\n" for d in disagreements))
    print(f"extractor model {args.model}, prompt {PROMPT_VERSION}")
    for key, (ok, n) in sorted(totals.items()):
        print(f"  {key:8s} agreement {ok}/{n} = {ok / n:.3f}")
    print(f"wrote {len(disagreements)} disagreements to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
