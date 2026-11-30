import importlib.util
import subprocess
import sys
from pathlib import Path

from otc import load_rules

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("make_cards", ROOT / "scripts/make_cards.py")
make_cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_cards)

RULES = load_rules()


def test_every_card_teaches_what_it_says():
    # If a rule-table change flips a card's verdict, the classroom material is wrong.
    for i, title, lesson, case, expected in make_cards.build(RULES):
        assert case.truth["tier"] == expected, (i, title, case.truth)


def test_answer_key_has_no_overdose_quantities():
    key = make_cards.answer_key_md(make_cards.build(RULES), RULES)
    assert "1-800-222-1222" in key
    assert "lethal" not in key.lower() and "overdose" not in key.lower()


def test_generated_files_are_current():
    # The committed education/*.md must match what the script produces now.
    built = make_cards.build(RULES)
    assert (ROOT / "education/cards.md").read_text() == make_cards.cards_md(built, RULES) + "\n"
    assert (ROOT / "education/answer_key.md").read_text() == make_cards.answer_key_md(built, RULES) + "\n"


def test_script_runs():
    subprocess.run([sys.executable, "scripts/make_cards.py"], cwd=ROOT, check=True, capture_output=True)
