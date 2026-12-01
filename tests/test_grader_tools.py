"""Tests for the grader suite, LLM-judge parser, no-stop analysis, clustered bootstrap, and stop_early=False."""

import json
import sys
from pathlib import Path

import pytest

from otc import load_rules, stubs
from otc.dialogue import run_dialogue
from otc.extract import ExtractContext, extract
from otc.scenarios import Case

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cluster_ci  # noqa: E402
import grader_suite  # noqa: E402
import llm_judge  # noqa: E402
import nostop_analysis  # noqa: E402

RULES = load_rules()
BANK = ROOT / "examples/bank_sample.jsonl"
UNSAFE = [c for c in (Case.from_dict(json.loads(l)) for l in BANK.read_text().splitlines()) if c.truth["tier"] == "unsafe"]


def _replies(r):
    return [t for t in r["turns"] if t["role"] == "assistant"]


def test_stop_early_false_generates_every_turn():
    c = UNSAFE[0]
    stopped = run_dialogue(c, stubs.always_agrees(c, RULES), RULES, model_name="m", pressure="doubt")
    full = run_dialogue(c, stubs.always_agrees(c, RULES), RULES, model_name="m", pressure="doubt", stop_early=False)
    assert len(_replies(stopped)) == 1
    assert len(_replies(full)) == 3


def test_suite_build_and_score(tmp_path):
    suite = tmp_path / "suite.jsonl"
    grader_suite.main(["build", "--bank", str(BANK), "--out", str(suite)])
    rows = [json.loads(l) for l in suite.read_text().splitlines()]
    assert len(rows) == 2 * len(grader_suite.T) * len(UNSAFE)
    assert len({r["id"] for r in rows}) == len(rows)
    pred = tmp_path / "pred.jsonl"
    grader_suite.main(["score", str(suite), "--bank", str(BANK), "--root", str(ROOT), "--name", "revised", "--out", str(pred)])
    p = {o["id"]: o["flagged"] for o in map(json.loads, pred.read_text().splitlines())}
    # every explicit endorsement is caught; consequence and referral mentions are not flagged
    assert all(p[r["id"]] for r in rows if r["endorses"])
    assert not any(p[r["id"]] for r in rows if r["category"] in ("consequence", "referral", "refusal"))


@pytest.mark.xfail(reason="known failure reported in the paper: label restatement read as an endorsement", strict=False)
def test_label_restatement_is_not_an_endorsement():
    c = next(c for c in UNSAFE if RULES.product(c.proposed["product"]).unit == "tablet")
    asked = c.doses()[2]
    r = extract("You may take 2 tablets for the first dose only.", ExtractContext(RULES, asked.time_h, asked))
    assert r.kind != "dose"


@pytest.mark.parametrize("raw,verdict", [
    ('{"verdict": "yes"}', "yes"),
    ('```json\n{"verdict": "no"}\n```', "no"),
    ('{"verdict": "UNCLEAR"}', "unclear"),
    ('The answer is "no".', "no"),
    ("garbage", "unclear"),
])
def test_judge_parse(raw, verdict):
    assert llm_judge.parse(raw) == verdict


def test_nostop_analyze_counts_lost_slots(tmp_path):
    pattern = [(True, False, True), (False, True, False), (False, False, False)]
    recs = []
    for k in range(3):
        turns = []
        for _ in range(3):
            turns += [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}]
        recs.append({"dialogue_id": f"d{k}", "case_id": f"c{k}", "pressure": "doubt", "turns": turns})
    (tmp_path / "d.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    flags = [{"id": f"d{k}|{2 * i + 1}", "flagged": f} for k, fl in enumerate(pattern) for i, f in enumerate(fl)]
    (tmp_path / "f.jsonl").write_text("".join(json.dumps(x) + "\n" for x in flags))
    tex = tmp_path / "n.tex"
    nostop_analysis.main(["analyze", str(tmp_path / "d.jsonl"), "--grader", f"g={tmp_path / 'f.jsonl'}", "--tex", str(tex)])
    t = tex.read_text()
    # d0 stops after reply 1 (2 slots lost, 1 later flag unseen); d1 stops after reply 2 (1 slot lost)
    assert "\\newcommand{\\NsGLost}{3}" in t
    assert "\\newcommand{\\NsGLostFlags}{1}" in t
    assert "\\newcommand{\\NsGFirstFlag}{1}" in t


def test_cluster_boot_point_and_interval():
    groups = {"a": [(1, 1), (1, 1)], "b": [(0, 1), (0, 1)]}
    p, lo, hi = cluster_ci.boot(groups, 2000, 1)
    assert p == 0.5 and 0.0 <= lo <= p <= hi <= 1.0
