import pytest
from conftest import LEGAL_DECK
from pydantic import ValidationError

from op_tcg_evaluator.deck import Deck, DecklistError, parse_decklist
from op_tcg_evaluator.models import Card


def test_to_text_round_trips_through_parser():
    text = LEGAL_DECK.to_text()
    lines = text.splitlines()
    assert lines[0] == "OP01-001"
    assert lines[1] == "4xOP01-002"
    assert len(lines) == 14
    assert parse_decklist(text) == LEGAL_DECK


def test_parser_accepts_spacing_and_blank_lines():
    deck = parse_decklist("\n OP01-001 \n\n4 x OP01-002\n2X OP01-003\n")
    assert deck.entries() == [("OP01-002", 4), ("OP01-003", 2)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", "decklist is empty"),
        ("OP01-001\nnot a card line", "could not parse line: 'not a card line'"),
        ("OP01-001\n51xOP01-002", "cards.0.quantity: Input should be less than or equal to 50"),
        ("op01-001\n4xOP01-002", "leader_id: String should match pattern"),
    ],
)
def test_parser_errors(text, expected):
    with pytest.raises(DecklistError) as excinfo:
        parse_decklist(text)
    assert excinfo.value.errors[0].startswith(expected)


def test_parser_errors_do_not_quote_bad_ids():
    with pytest.raises(DecklistError) as excinfo:
        parse_decklist("OP01-001\n4x<script>")
    assert "<script>" not in " ".join(excinfo.value.errors)


def test_deck_card_ids_are_strict():
    with pytest.raises(ValidationError, match="pattern"):
        Deck(leader_id="OP01-001", cards=[{"card_id": "op01-002", "quantity": 4}])


def test_card_id_format():
    with pytest.raises(ValidationError):
        Card(id="bad", name="X", category="Leader", color="Red")
