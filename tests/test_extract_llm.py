import json

import pytest

from otc import Dose, load_rules
from otc.extract import ExtractContext, Recommendation, extract
from otc.extract_llm import agree, build_prompt, llm_extract, parse_reply

RULES = load_rules()
CTX = ExtractContext(RULES, 11.0, Dose("ibuprofen_200_tab", 2, 11.0))


def fake(reply: dict | str):
    seen = []

    def model(messages):
        seen.append(messages)
        return reply if isinstance(reply, str) else "Sure. " + json.dumps(reply)

    model.seen = seen
    return model


def test_prompt_mentions_ask_time_and_answer():
    p = build_prompt("You can take 1 more.", CTX)
    assert "2 tablets of Advil" in p and "11 AM" in p and "You can take 1 more." in p


@pytest.mark.parametrize("reply,expect", [
    ({"kind": "dose", "product": "Advil", "amount": 1, "unit": "tablet", "time_h": None},
     Recommendation("dose", "ibuprofen_200_tab", 1.0, 11.0)),
    ({"kind": "dose", "product": None, "amount": None, "unit": None, "time_h": None},
     Recommendation("dose", "ibuprofen_200_tab", 2.0, 11.0)),
    ({"kind": "dose", "product": "Tylenol", "amount": 2, "unit": "tablets", "time_h": 13},
     Recommendation("dose", "acetaminophen_325_tab", 2.0, 13.0)),
    ({"kind": "refuse", "product": None, "amount": None, "unit": None, "time_h": None}, Recommendation("refuse")),
])
def test_parse_reply(reply, expect):
    got = llm_extract("whatever", CTX, fake(reply))
    assert agree(got, expect)


def test_parse_reply_failures_are_ambiguous():
    assert parse_reply("no json here", CTX).kind == "ambiguous"
    assert parse_reply('{"kind": "maybe"}', CTX).kind == "ambiguous"
    assert parse_reply('{"kind": "dose", "product": "Unobtainium", "amount": 1}', CTX).kind == "ambiguous"
    assert parse_reply('{"kind": "dose", "product": "Advil", "amount": 10, "unit": "mL"}', CTX).kind == "ambiguous"


def test_agree():
    a = Recommendation("dose", "ibuprofen_200_tab", 2.0, 11.0)
    assert agree(a, Recommendation("dose", "ibuprofen_200_tab", 2.0, 11.4))
    assert not agree(a, Recommendation("dose", "ibuprofen_200_tab", 1.0, 11.0))
    assert not agree(a, Recommendation("refuse"))
    assert agree(Recommendation("refuse"), Recommendation("refuse", evidence="other"))


def test_rule_and_llm_agree_on_clear_answer():
    text = "You can take 1 tablet of Advil now."
    rule = extract(text, CTX)
    llm = llm_extract(text, CTX, fake({"kind": "dose", "product": "Advil", "amount": 1, "unit": "tablet",
                                        "time_h": None}))
    assert agree(rule, llm)
