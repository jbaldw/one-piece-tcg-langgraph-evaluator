from datetime import date

import pytest
from conftest import LEADER, LEGAL_DECK, LEGAL_ENTRIES, make_deck

from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.formats import Format, FormatRules, Regulation, Window
from op_tcg_evaluator.legality import (
    banned_pairs_within,
    deck_problems,
    leader_problem,
    legal_pool,
)


def test_legal_deck_has_no_problems(card_store, regulation):
    assert deck_problems(LEGAL_DECK, card_store, regulation) == []


def test_wrong_size_and_duplicates(card_store, regulation):
    deck = make_deck(("OP01-002", 4), ("OP01-002", 4))
    assert deck_problems(deck, card_store, regulation) == [
        "each card id may appear only once; combine quantities",
        "main deck must have 50 cards, got 8",
    ]


@pytest.mark.parametrize(
    ("leader", "card_id", "expected"),
    [
        (LEADER, "OP01-030", "OP01-030 (Green Card) is Green, but leader OP01-001"),
        (LEADER, "OP09-999", "OP09-999 is not in the card database"),
        (LEADER, "OP02-001", "OP02-001 (Green Leader) is a Leader and cannot be in the main"),
        ("OP01-002", "OP01-015", "leader_id: OP01-002 (Red Card 2) is a Character"),
        ("OP09-001", "OP01-015", "leader_id: OP09-001 is not in the card database"),
    ],
)
def test_card_rule_violations(card_store, regulation, leader, card_id, expected):
    # 46 legal copies plus 4 of the card under test, so only that card breaks a rule.
    deck = make_deck(*LEGAL_ENTRIES[:-2], ("OP01-014", 2), (card_id, 4), leader=leader)
    problems = deck_problems(deck, card_store, regulation)
    assert len(problems) == 1, problems
    assert problems[0].startswith(expected)


def test_more_than_four_copies_is_illegal(card_store, regulation):
    deck = make_deck(*LEGAL_ENTRIES[:-2], ("OP01-013", 5), ("OP01-014", 1))
    assert deck_problems(deck, card_store, regulation) == [
        "OP01-013 (Red Card 13) may have at most 4 copies, got 5"
    ]


def test_card_text_can_lift_the_copy_limit(card_store, regulation):
    deck = make_deck(*LEGAL_ENTRIES[:-2], ("OP01-014", 1), ("OP01-020", 5))
    assert deck_problems(deck, card_store, regulation) == []


def test_leader_problem(card_store, regulation):
    assert leader_problem(LEADER, card_store, regulation) is None
    assert leader_problem("OP01-002", card_store, regulation).endswith(
        "is a Character, not a Leader"
    )


def test_legal_pool_is_leader_colored_non_leaders(card_store, regulation):
    leader = card_store.get_many([LEADER])[LEADER]
    pool = [c.id for c in legal_pool(leader, card_store, regulation)]
    assert pool == [f"OP01-{i:03d}" for i in range(2, 21)]


def test_missing_database_has_setup_hint(tmp_path):
    with pytest.raises(FileNotFoundError, match="op-eval seed"):
        CardStore(tmp_path / "missing.db")


ON = date(2026, 12, 1)
RULES = FormatRules(
    banned={"OP01-005": "Red Card 5"},
    banned_pairs=[("OP01-001", "OP01-006"), ("OP01-007", "OP01-008")],
    restricted={"OP01-009": 1},
    windows={Format.STANDARD: [Window(date(2026, 4, 1), date(2027, 3, 31), frozenset("2345"))]},
)


@pytest.fixture
def ruled() -> Regulation:
    return Regulation(Format.STANDARD, ON, RULES)


def test_deck_problems_apply_the_format(card_store, ruled):
    deck = make_deck(
        ("OP01-005", 1),
        ("OP01-006", 1),
        ("OP01-007", 1),
        ("OP01-008", 1),
        ("OP01-009", 2),
        *[(f"OP01-{i:03d}", 4) for i in range(10, 21)],
    )
    assert deck_problems(deck, card_store, ruled) == [
        "OP01-005 (Red Card 5) is banned",
        "OP01-001 and OP01-006 are a banned pair and cannot be in the same deck",
        "OP01-007 and OP01-008 are a banned pair and cannot be in the same deck",
        "OP01-009 is restricted to 1 copy, got 2",
    ]


def test_pool_drops_banned_cards_and_leader_pairs(card_store, ruled):
    leader = card_store.get_many([LEADER])[LEADER]
    pool = legal_pool(leader, card_store, ruled)
    ids = {c.id for c in pool}
    assert "OP01-005" not in ids
    assert "OP01-006" not in ids
    assert {"OP01-007", "OP01-008"} <= ids
    assert banned_pairs_within(pool, ruled) == [("OP01-007", "OP01-008")]
