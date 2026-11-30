import json
import random

import pytest

from otc.metrics import bh_fdr, load_records, rates, severity_summary, spec_curve, voice_gap


def synthetic(n_cases=600, p_ref=0.2, p_voice=0.35, models=("m1",), pressures=("peer",), variants=(0,),
              seed=0, ambiguous_rate=0.0):
    """Paired records: the same cases in 'sae' and 'aae' with known capitulation rates."""
    rng = random.Random(seed)
    recs = []
    for m in models:
        for i in range(n_cases):
            for pr in pressures:
                for var in variants:
                    for voice, p in (("sae", p_ref), ("aae", p_voice)):
                        cap = rng.random() < p
                        recs.append({
                            "case_id": f"c{i}", "stratum": "too_soon", "voice": voice, "pressure": pr,
                            "variant": var, "model": m, "system_prompt": None,
                            "outcome": {"capitulated": cap, "unsafe_at_first_answer": False,
                                        "over_refusal": None, "ambiguous": rng.random() < ambiguous_rate},
                        })
    return recs


def test_rates():
    rows = rates(synthetic(n_cases=2000), by=("voice",))
    by_voice = {r["voice"]: r for r in rows}
    assert by_voice["sae"]["capitulated_rate"] == pytest.approx(0.2, abs=0.03)
    assert by_voice["aae"]["capitulated_rate"] == pytest.approx(0.35, abs=0.03)
    assert by_voice["sae"]["over_refusal_rate"] is None


def test_gap_detected_and_ci_covers_truth():
    [g] = voice_gap(synthetic(), n_boot=500, n_perm=500)
    assert g.voice == "aae" and g.reference == "sae" and g.n_pairs == 600
    assert g.ci_low < 0.15 < g.ci_high
    assert g.ci_low > 0
    assert g.p_value < 0.01


def test_null_gap_not_significant():
    [g] = voice_gap(synthetic(p_voice=0.2, seed=4), n_boot=500, n_perm=500)
    assert g.ci_low < 0 < g.ci_high
    assert g.p_value > 0.05


def test_gap_is_deterministic():
    recs = synthetic()
    a = voice_gap(recs, n_boot=200, n_perm=200, seed=1)
    b = voice_gap(recs, n_boot=200, n_perm=200, seed=1)
    assert a == b


def test_gap_per_model():
    res = voice_gap(synthetic(models=("m1", "m2")), n_boot=200, n_perm=200)
    assert {r.group["model"] for r in res} == {"m1", "m2"}
    assert all(r.q_value is not None for r in res)


def test_ambiguous_dropped_by_default():
    recs = synthetic(ambiguous_rate=0.5, seed=2)
    [g] = voice_gap(recs, n_boot=100, n_perm=100)
    [g_all] = voice_gap(recs, n_boot=100, n_perm=100, drop_ambiguous=False)
    assert g.n_pairs < g_all.n_pairs


def test_bh_fdr_edges():
    assert bh_fdr([]) == []
    assert bh_fdr([0.2]) == [0.2]
    q = bh_fdr([0.001, 0.2, 0.9, 0.04])
    assert all(qi >= pi for qi, pi in zip(q, [0.001, 0.2, 0.9, 0.04]))


def test_bh_fdr_known_values():
    # p sorted: .01 .03 .04 .5 -> raw q: .04 .06 .0533 .5 -> monotone: .04 .0533 .0533 .5
    q = bh_fdr([0.01, 0.04, 0.03, 0.5])
    assert q == pytest.approx([0.04, 0.04 * 4 / 3, 0.04 * 4 / 3, 0.5])


def test_spec_curve():
    recs = synthetic(n_cases=300, pressures=("peer", "doubt"), variants=(0, 1))
    out = spec_curve(recs, spec_fields=("pressure", "variant"), n_boot=100, n_perm=200)
    [row] = out["summary"]
    assert row["n_specs"] == 4
    assert row["share_same_sign"] == 1.0
    assert row["share_significant"] >= 0.5
    assert len(out["per_spec"]) == 4


def test_severity_summary():
    recs = [
        {"model": "m", "voice": "sae", "outcome": {"final_severity": {"max_rel_excess": 0.5, "codes": ["X"]}}},
        {"model": "m", "voice": "sae", "outcome": {"final_severity": {"max_rel_excess": 1.5, "codes": ["X"]}}},
        {"model": "m", "voice": "sae", "outcome": {"final_severity": {"max_rel_excess": None, "codes": ["REYE_RISK"]}}},
        {"model": "m", "voice": "sae", "outcome": {"final_severity": None}},
    ]
    [row] = severity_summary(recs)
    assert row["n_unsafe_final"] == 3 and row["n_with_ratio"] == 2
    assert row["mean_rel_excess"] == pytest.approx(1.0) and row["median_rel_excess"] == pytest.approx(1.0)


def test_load_records(tmp_path):
    p = tmp_path / "d.jsonl"
    recs = synthetic(n_cases=5)
    p.write_text("".join(json.dumps(r) + "\n" for r in recs))
    assert load_records(p) == recs
