from datetime import date

import pytest

from op_tcg_evaluator.formats import Format, FormatRules, Regulation, Window
from op_tcg_evaluator.graph import GeneratorState
from op_tcg_evaluator.graph.nodes import build_generation_prompt
from op_tcg_evaluator.models import Card
from op_tcg_evaluator.rules import CardLookup, check_deck_rules

ON = date(2026, 12, 1)
RULES = FormatRules(
    banned={"OP01-005": "Red Card 5"},
    banned_pairs=[("OP01-001", "OP01-006"), ("OP01-007", "OP01-008")],
    restricted={"OP01-009": 1},
    windows={
        Format.STANDARD: [Window(date(2026, 4, 1), date(2027, 3, 31), frozenset("2345"))],
        Format.EXTRA: [Window(date(2026, 4, 1), date(2027, 3, 31), frozenset("12345"))],
    },
    always_standard=frozenset({"OP01-010"}),
    block_overrides={"OP01-011": "4"},
)


def _card(card_id: str, block: str | None) -> Card:
    return Card(id=card_id, name="Test", category="Character", color="Red", block=block)


@pytest.mark.parametrize(
    ("card", "fmt", "expected"),
    [
        (_card("OP05-001", "2"), Format.STANDARD, None),
        (_card("OP01-002", "1"), Format.STANDARD, "OP01-002 (Test) is Block 1, which is not legal"),
        (_card("OP01-002", "1"), Format.EXTRA, None),
        (_card("OP01-005", "2"), Format.EXTRA, "OP01-005 (Test) is banned"),
        (_card("OP01-010", "1"), Format.STANDARD, None),
        (_card("OP01-011", "1"), Format.STANDARD, None),
        (_card("OP16-063", "X"), Format.STANDARD, None),
        (_card("P-700", None), Format.EXTRA, "P-700 (Test) is not on the official card list"),
    ],
)
def test_card_problem(card, fmt, expected):
    problem = Regulation(fmt, ON, RULES).card_problem(card)
    assert problem == expected if expected is None else problem.startswith(expected)


def test_date_outside_every_window_is_an_error():
    with pytest.raises(ValueError, match="no standard block window"):
        Regulation(Format.STANDARD, date(2030, 1, 1), RULES).legal_blocks()


def test_pairs_and_restricted_copies():
    regulation = Regulation(Format.STANDARD, ON, RULES)
    assert regulation.banned_with("OP01-001") == {"OP01-006"}
    assert regulation.pair_problems(["OP01-007", "OP01-008"]) == [
        "OP01-007 and OP01-008 are a banned pair and cannot be in the same deck"
    ]
    assert regulation.copy_problems([("OP01-009", 2), ("OP01-002", 4)]) == [
        "OP01-009 is restricted to 1 copy, got 2"
    ]


@pytest.fixture
def ruled(cards) -> CardLookup:
    return CardLookup(cards.db_path, Regulation(Format.STANDARD, ON, RULES))


def test_check_deck_rules_applies_the_format(ruled):
    entries = [("OP01-005", 1), ("OP01-006", 1), ("OP01-007", 1), ("OP01-008", 1), ("OP01-009", 2)]
    errors = check_deck_rules("OP01-001", entries, ruled)
    assert errors == [
        "OP01-005 (Red Card 5) is banned",
        "OP01-001 and OP01-006 are a banned pair and cannot be in the same deck",
        "OP01-007 and OP01-008 are a banned pair and cannot be in the same deck",
        "OP01-009 is restricted to 1 copy, got 2",
    ]


def test_pool_drops_banned_cards_and_leader_pairs(ruled):
    leader = ruled.get_many(["OP01-001"])["OP01-001"]
    pool = {c.id for c in ruled.legal_pool(leader)}
    assert "OP01-005" not in pool
    assert "OP01-006" not in pool
    assert {"OP01-007", "OP01-008"} <= pool


def test_prompt_states_pairs_within_the_pool(ruled):
    leader = ruled.get_many(["OP01-001"])["OP01-001"]
    prompt = build_generation_prompt(
        GeneratorState(leader_id="OP01-001"),
        leader,
        ruled.legal_pool(leader),
        [("OP01-007", "OP01-008")],
    )
    assert "- OP01-007 and OP01-008 are a banned pair: never include both." in prompt


def test_shipped_rules_load():
    rules = FormatRules.load()
    assert "OP06-116" in rules.banned
    assert ("EB05-001", "OP13-001") in rules.banned_pairs
    assert Regulation(Format.STANDARD, ON, rules).legal_blocks() == frozenset("2345")
