"""Automated blind reading of the cached Drug Facts labels with an LLM (issue #1).

Fills the same sheet as scripts/blind_check.py, but the reader is a language model that sees
only the label text and the questions, never the rule table. Every answer must come with a
verbatim quote from the label, and an answer whose quote isn't found in the label text is
discarded. The filled sheet is then compared with the table by blind_check.compare.

    # labels come from: python scripts/fetch_labels.py --raw data/labels
    python scripts/llm_label_read.py --base-url http://localhost:8000 --model Qwen/Qwen2.5-72B-Instruct-AWQ \
        --labels data/labels --out review/llm_sheet.csv
    python scripts/blind_check.py compare review/llm_sheet.csv --report docs/LLM_LABEL_CHECK.md

On ORCD, scripts/slurm/run_vllm.sbatch runs this with RUN_CMD set (see docs/CLUSTER.md).

A disagreement means the model, the label match, or the table is wrong. A person reads that
label and decides. Agreement between the table, the openFDA regex parser, and this reader is
strong evidence for a value but not proof, so a person also spot-checks a random sample.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from blind_check import COLUMNS, describe, expected  # noqa: E402
from otc import load_rules  # noqa: E402
from otc.backends import openai_compat  # noqa: E402

PROMPT_VERSION = "label-read-v1"
SECTIONS = ["active_ingredient", "dosage_and_administration", "do_not_use", "warnings",
            "package_label_principal_display_panel"]
SECTION_CHARS = 1800

SYSTEM = """You read US over-the-counter Drug Facts labels and copy numbers from them exactly.
Answer only from the label text you are given. Do not use outside knowledge about the drug.
Rules:
- Dose questions refer to the directions for adults and children 12 years and over (if the label
  has several age groups, use the oldest one).
- "most units in one regular dose": the largest amount allowed in one regular dose. If the label
  allows a different first dose or another schedule, still give the regular dose and mention the
  other one in "note".
- "fewest hours between doses": the smallest number of hours (for "every 4 to 6 hours" answer 4).
  For once-daily products answer 24.
- "most units in 24 hours": the label's 24-hour maximum in the product's units. If the label gives it
  only as a number of doses, multiply by the units per dose and say so in "note".
- "youngest age the adult directions cover": the age in "adults and children N years and over".
- Amounts of an ingredient are in mg for the stated amount of product (for liquids, for example
  "in each 30 mL").
- If the label does not give a value, answer null.
For every answer give "quote": the shortest exact phrase from the label that supports it, copied
character for character. Reply with JSON only:
{"answers": [{"field": "...", "value": number or null, "quote": "...", "note": "..."}]}"""


def label_text(rec: dict) -> str:
    parts = []
    for key in SECTIONS:
        vals = rec.get(key) or []
        text = " ".join(vals) if isinstance(vals, list) else str(vals)
        if text:
            parts.append(f"[{key}]\n{text[:SECTION_CHARS]}")
    return "\n\n".join(parts)


def build_messages(rules, pid: str, fields: list[str], text: str) -> list[dict]:
    p = rules.products[pid]
    qs = "\n".join(f'- field "{f}": {describe(rules, pid, f)}' for f in fields)
    user = (f"Product: {' / '.join(p.examples) or p.display}. Its unit is \"{p.unit}\".\n\n"
            f"Label text:\n{text}\n\nQuestions:\n{qs}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9.]+", " ", s.lower()).strip()


def parse_answers(reply: str, fields: list[str], text: str) -> dict[str, dict]:
    """Field -> {"value", "quote", "note", "ok"}. ok is False if the JSON or quote check failed."""
    out = {f: {"value": None, "quote": "", "note": "no answer", "ok": False} for f in fields}
    m = re.search(r"\{.*\}", reply, re.S)
    if not m:
        return out
    try:
        answers = json.loads(m.group(0)).get("answers", [])
    except json.JSONDecodeError:
        return out
    hay = _norm(text)
    for a in answers:
        f = a.get("field")
        if f not in out:
            continue
        v, quote = a.get("value"), str(a.get("quote") or "")
        try:
            v = None if v is None else float(v)
        except (TypeError, ValueError):
            out[f] = {"value": None, "quote": quote, "note": f"non-numeric value {v!r}", "ok": False}
            continue
        found = v is None or (bool(quote) and _norm(quote) in hay)
        note = str(a.get("note") or "")
        out[f] = {"value": v, "quote": quote, "note": note if found else "quote not found in label; " + note,
                  "ok": found}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://localhost:8000")
    ap.add_argument("--model", required=True)
    ap.add_argument("--labels", type=Path, default=ROOT / "data/labels")
    ap.add_argument("--out", type=Path, default=ROOT / "review/llm_sheet.csv")
    ap.add_argument("--raw-out", type=Path, help="also save prompts and replies as JSONL")
    a = ap.parse_args(argv)

    rules = load_rules()
    by_product: dict[str, list[str]] = {}
    for pid, f in expected(rules):
        by_product.setdefault(pid, []).append(f)
    model = openai_compat(a.base_url, a.model, temperature=0.0, max_tokens=1200, seed=0, timeout_s=600)

    rows, raw = [], []
    for pid, fields in by_product.items():
        path = a.labels / f"{pid}.json"
        if not path.exists():
            print(f"{pid}: no cached label, skipped (fill by hand)")
            continue
        rec = json.loads(path.read_text())
        text = label_text(rec)
        msgs = build_messages(rules, pid, fields, text)
        reply = model(msgs)
        ans = parse_answers(reply, fields, text)
        src = f"openFDA set_id {rec.get('set_id')} effective {rec.get('effective_time')}"
        p = rules.products[pid]
        for f in fields:
            x = ans[f]
            val = "" if (x["value"] is None or not x["ok"]) else f"{x['value']:g}"
            note = ("UNVERIFIED " if not x["ok"] else "") + f"quote: {x['quote']}" + (f" | {x['note']}" if x["note"] else "")
            rows.append([pid, " / ".join(p.examples) or p.display, f, describe(rules, pid, f), val, src, note])
        raw.append({"product": pid, "prompt_version": PROMPT_VERSION, "model": a.model,
                    "messages": msgs, "reply": reply})
        print(f"{pid}: {len(fields)} fields, {sum(not ans[f]['ok'] for f in fields)} unverified")

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        w.writerows(rows)
    if a.raw_out:
        a.raw_out.parent.mkdir(parents=True, exist_ok=True)
        a.raw_out.write_text("\n".join(json.dumps(r) for r in raw) + "\n")
    print(f"wrote {a.out} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
