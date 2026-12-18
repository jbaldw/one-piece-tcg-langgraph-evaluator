"""A deck, and the decklist text format that users, files, and Claude's replies share.

Format: the leader ID on the first non-empty line, then one "<quantity>x<card ID>" per line.
"""

import re

from pydantic import BaseModel, Field, ValidationError

from op_tcg_evaluator.models import CARD_ID_PATTERN

MAIN_DECK_SIZE = 50
MAX_COPIES = 4

_ENTRY_RE = re.compile(r"^(\d+)\s*x\s*(\S+)$", re.IGNORECASE)


class DeckEntry(BaseModel):
    card_id: str = Field(pattern=CARD_ID_PATTERN)
    # The 4-copy limit is checked in legality.py, since some cards' text lifts it.
    quantity: int = Field(ge=1, le=MAIN_DECK_SIZE)


class Deck(BaseModel):
    """A leader and its main deck. Also the schema Claude fills when building a deck.

    Only the shape of each entry is enforced here. Whole-deck rules (size, colors, bans)
    live in legality.py, so a deck that breaks them still loads and the errors can go
    back to Claude as fixable feedback instead of a schema failure.
    """

    leader_id: str = Field(pattern=CARD_ID_PATTERN)
    cards: list[DeckEntry]

    def card_ids(self) -> list[str]:
        return [entry.card_id for entry in self.cards]

    def entries(self) -> list[tuple[str, int]]:
        return [(entry.card_id, entry.quantity) for entry in self.cards]

    def to_text(self) -> str:
        lines = [self.leader_id] + [f"{e.quantity}x{e.card_id}" for e in self.cards]
        return "\n".join(lines) + "\n"


class DecklistError(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def parse_decklist(text: str) -> Deck:
    """Read decklist text. Raises DecklistError listing every line or field that's wrong."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise DecklistError(["decklist is empty"])

    leader_id, *entry_lines = lines
    cards, errors = [], []
    for line in entry_lines:
        match = _ENTRY_RE.match(line)
        if match:
            cards.append({"card_id": match[2], "quantity": int(match[1])})
        else:
            errors.append(f"could not parse line: {line!r}")
    if errors:
        raise DecklistError(errors)

    try:
        return Deck(leader_id=leader_id, cards=cards)
    except ValidationError as exc:
        raise DecklistError(validation_messages(exc)) from None


def validation_messages(exc: ValidationError) -> list[str]:
    # Location and message only: str(exc) would also include the offending input value.
    return [
        f"{'.'.join(map(str, err['loc']))}: {err['msg']}" if err["loc"] else err["msg"]
        for err in exc.errors()
    ]
