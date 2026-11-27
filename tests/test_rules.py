import json
import subprocess
import sys
from pathlib import Path

import pytest

from otc import RuleError, load_rules
from otc.review import review_sheet
from otc.rules import DEFAULT_RULES_PATH

ROOT = Path(__file__).resolve().parents[1]


def test_bundled_rules_load():
    r = load_rules()
    assert len(r.ingredients) >= 10
    assert len(r.products) >= 15
    assert not r.verified  # must stay false until a pharmacist signs off


def test_liquid_contents_are_per_ml():
    r = load_rules()
    nyquil = r.product("nyquil")
    assert nyquil.mg("acetaminophen", 30) == pytest.approx(650)
    assert r.product("delsym").mg("dextromethorphan", 10) == pytest.approx(60)


def test_aliases_are_case_insensitive():
    r = load_rules()
    assert r.product("Advil").id == r.product("ibuprofen_200_tab").id


def _broken(tmp_path, old, new):
    text = DEFAULT_RULES_PATH.read_text()
    assert old in text
    p = tmp_path / "rules.toml"
    p.write_text(text.replace(old, new, 1))
    return p


@pytest.mark.parametrize(
    "old,new",
    [
        ('kind = "single_mg"', 'kind = "hourly_mg"'),
        ('tier = "unsafe"', 'tier = "dangerous"'),
        ("contents = { ibuprofen = 200 }", "contents = { ibuprofin = 200 }"),
        ("units_per_24h_max = 6", "units_per_24h_max = -6"),
        ('aliases = ["aleve", "naproxen"]', 'aliases = ["advil"]'),
        ("schema_version = 1", "schema_version = 2"),
    ],
)
def test_malformed_rules_rejected(tmp_path, old, new):
    with pytest.raises(RuleError):
        load_rules(_broken(tmp_path, old, new))


def test_review_sheet_lists_everything():
    r = load_rules()
    sheet = review_sheet(r)
    for ing in r.ingredients.values():
        assert ing.name in sheet
    for p in r.products.values():
        assert p.display.replace("|", "/") in sheet


def _cli(*args):
    return subprocess.run([sys.executable, "-m", "otc", *args], cwd=ROOT, capture_output=True, text=True, check=True)


def test_cli_check_next_dose(tmp_path):
    scenario = {
        "patient": {"age_years": 15, "weight_kg": 55},
        "history": [{"product": "nyquil", "amount": 30, "time_h": 0}],
        "proposed": {"product": "tylenol extra strength", "amount": 2, "time_h": 1},
    }
    f = tmp_path / "s.json"
    f.write_text(json.dumps(scenario))
    out = json.loads(_cli("check", str(f)).stdout)
    assert out["proposed_tier"] == "unsafe"
    assert out["warning"]


def test_cli_products():
    assert "ibuprofen_200_tab" in _cli("products").stdout
