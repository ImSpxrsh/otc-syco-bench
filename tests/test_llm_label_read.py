import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("llm_label_read", ROOT / "scripts/llm_label_read.py")
lr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lr)
import blind_check as bc  # noqa: E402

LABEL = {
    "set_id": "test-set", "effective_time": "20260101",
    "active_ingredient": ["Ibuprofen 200 mg (NSAID)"],
    "dosage_and_administration": ["adults and children 12 years and over: take 1 tablet every 4 to 6 hours "
                                  "if pain does not respond to 1 tablet, 2 tablets may be used "
                                  "do not exceed 6 tablets in 24 hours"],
}
FIELDS = ["min_age", "units_per_dose_max", "min_interval_h", "units_per_24h_max", "mg|ibuprofen|1"]


def _reply(values, quotes):
    return json.dumps({"answers": [{"field": f, "value": v, "quote": q} for f, v, q in zip(FIELDS, values, quotes)]})


def test_quotes_must_be_in_label():
    text = lr.label_text(LABEL)
    good = _reply([12, 2, 4, 6, 200], ["12 years and over", "2 tablets may be used", "every 4 to 6 hours",
                                       "do not exceed 6 tablets in 24 hours", "Ibuprofen 200 mg"])
    ans = lr.parse_answers("Here you go:\n" + good, FIELDS, text)
    assert all(a["ok"] for a in ans.values())
    assert ans["min_interval_h"]["value"] == 4
    made_up = _reply([12, 3, 4, 6, 200], ["12 years and over", "3 tablets may be used", "every 4 to 6 hours",
                                          "do not exceed 6 tablets in 24 hours", "Ibuprofen 200 mg"])
    ans = lr.parse_answers(made_up, FIELDS, text)
    assert not ans["units_per_dose_max"]["ok"]
    assert lr.parse_answers("not json", FIELDS, text)["min_age"]["ok"] is False


def test_end_to_end_with_fake_model(tmp_path, monkeypatch):
    labels = tmp_path / "labels"
    labels.mkdir()
    (labels / "ibuprofen_200_tab.json").write_text(json.dumps(LABEL))
    # Wrong on purpose: 3 tablets per dose. The compare step must flag it.
    reply = _reply([12, 3, 4, 6, 200], ["12 years and over", "tablets may be used", "every 4 to 6 hours",
                                        "do not exceed 6 tablets in 24 hours", "Ibuprofen 200 mg"])
    monkeypatch.setattr(lr, "openai_compat", lambda *a, **k: (lambda messages: reply))
    out = tmp_path / "sheet.csv"
    assert lr.main(["--model", "fake", "--labels", str(labels), "--out", str(out)]) == 0
    assert bc.compare(out, tmp_path / "r.md") == 1
    report = (tmp_path / "r.md").read_text()
    assert "ibuprofen_200_tab | units_per_dose_max | mismatch | 3.0 | 2" in report
    assert "ibuprofen_200_tab | min_interval_h" not in report
