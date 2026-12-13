"""Tournament legality: bans, banned pairs, restricted cards, and block rotation.

The rules come from format_rules.json, maintained by hand from the official pages it
cites. A card's block comes from the database (see cards/card_blocks.json).
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from functools import cache
from importlib.resources import files

from op_tcg_evaluator.models import Card

# Only Super Parallel printings, which the official site keeps legal in Standard.
SUPER_PARALLEL_BLOCK = "X"


class Format(StrEnum):
    STANDARD = "standard"
    EXTRA = "extra"


@dataclass(frozen=True)
class Window:
    start: date
    end: date
    blocks: frozenset[str]


@dataclass(frozen=True)
class FormatRules:
    banned: dict[str, str] = field(default_factory=dict)
    banned_pairs: list[tuple[str, str]] = field(default_factory=list)
    restricted: dict[str, int] = field(default_factory=dict)
    windows: dict[Format, list[Window]] = field(default_factory=dict)
    always_standard: frozenset[str] = frozenset()
    block_overrides: dict[str, str] = field(default_factory=dict)

    @classmethod
    @cache
    def load(cls) -> "FormatRules":
        data = json.loads(
            files("op_tcg_evaluator").joinpath("format_rules.json").read_text(encoding="utf-8")
        )
        return cls(
            banned=data["banned"],
            banned_pairs=[(a, b) for a, b in data["banned_pairs"]],
            restricted=data["restricted"],
            windows={
                Format(name): [
                    Window(
                        date.fromisoformat(w["from"]),
                        date.fromisoformat(w["to"]),
                        frozenset(w["blocks"]),
                    )
                    for w in windows
                ]
                for name, windows in data["formats"].items()
            },
            always_standard=frozenset(data["always_standard"]),
            block_overrides={k: v for k, v in data["block_overrides"].items() if k[0] != "_"},
        )


@dataclass(frozen=True)
class Regulation:
    """A format's rules as they stand on one date."""

    format: Format = Format.STANDARD
    on: date = field(default_factory=date.today)
    rules: FormatRules = field(default_factory=FormatRules.load)

    def legal_blocks(self) -> frozenset[str]:
        for window in self.rules.windows.get(self.format, []):
            if window.start <= self.on <= window.end:
                return window.blocks
        raise ValueError(
            f"format_rules.json has no {self.format} block window for {self.on}; "
            "add the current one from the official site"
        )

    def card_problem(self, card: Card) -> str | None:
        """Why this card can't be played in this format, or None if it can."""
        label = f"{card.id} ({card.name})"
        if card.id in self.rules.banned:
            return f"{label} is banned"
        if self.format == Format.STANDARD and card.id in self.rules.always_standard:
            return None
        block = self.rules.block_overrides.get(card.id, card.block)
        if block == SUPER_PARALLEL_BLOCK:
            return None
        if block is None:
            return f"{label} is not on the official card list, so it is not legal in {self.format}"
        if block not in self.legal_blocks():
            return f"{label} is Block {block}, which is not legal in {self.format} on {self.on}"
        return None

    def banned_with(self, card_id: str) -> set[str]:
        return {b if a == card_id else a for a, b in self.rules.banned_pairs if card_id in (a, b)}

    def pair_problems(self, card_ids: Iterable[str]) -> list[str]:
        ids = set(card_ids)
        return [
            f"{a} and {b} are a banned pair and cannot be in the same deck"
            for a, b in self.rules.banned_pairs
            if a in ids and b in ids
        ]

    def copy_problems(self, entries: Iterable[tuple[str, int]]) -> list[str]:
        return [
            f"{card_id} is restricted to {self.rules.restricted[card_id]} "
            f"{'copy' if self.rules.restricted[card_id] == 1 else 'copies'}, got {quantity}"
            for card_id, quantity in entries
            if card_id in self.rules.restricted and quantity > self.rules.restricted[card_id]
        ]
