"""Read cards from the SQLite database that `op-eval seed` builds."""

from collections.abc import Iterable
from contextlib import closing
from pathlib import Path

from op_tcg_evaluator.cards.connection import get_connection
from op_tcg_evaluator.models import Card

_CARD_QUERY = """
    SELECT c.*, (SELECT group_concat(type, '|') FROM card_types t WHERE t.card_id = c.id)
           AS types
    FROM cards c
"""


class CardStore:
    # Opens a connection per query: LangGraph may run nodes on worker threads, and a
    # sqlite3 connection may only be used on the thread that created it.
    def __init__(self, db_path: Path):
        if not db_path.exists():
            raise FileNotFoundError(
                f"no card database at {db_path}; run `op-eval fetch-cards` and `op-eval seed`"
            )
        self.db_path = db_path

    def get_many(self, card_ids: Iterable[str]) -> dict[str, Card]:
        ids = list(dict.fromkeys(card_ids))
        if not ids:
            return {}
        cards = self._query(f"c.id IN ({_marks(ids)})", ids)
        return {card.id: card for card in cards}

    def non_leaders_in_colors(self, colors: list[str]) -> list[Card]:
        return self._query(
            "c.category != 'Leader' AND c.id IN "
            f"(SELECT card_id FROM card_colors WHERE color IN ({_marks(colors)}))",
            colors,
        )

    def image_urls(self, card_ids: Iterable[str]) -> dict[str, str]:
        """One image URL per card, preferring the base printing over parallels and reprints."""
        ids = list(dict.fromkeys(card_ids))
        if not ids:
            return {}
        with closing(get_connection(self.db_path)) as conn:
            rows = conn.execute(
                f"""
                SELECT card_id, image_url FROM card_printings
                WHERE card_id IN ({_marks(ids)}) AND image_url != ''
                ORDER BY card_id, image_id != card_id, image_id
                """,
                ids,
            ).fetchall()
        urls: dict[str, str] = {}
        for card_id, url in rows:
            urls.setdefault(card_id, url)
        return urls

    def _query(self, where: str, params: list) -> list[Card]:
        with closing(get_connection(self.db_path)) as conn:
            rows = conn.execute(f"{_CARD_QUERY} WHERE {where} ORDER BY c.id", params)
            return [_to_card(dict(row)) for row in rows]


def _marks(values: list) -> str:
    return ", ".join("?" * len(values))


def _to_card(row: dict) -> Card:
    row["types"] = row["types"].split("|") if row["types"] else []
    return Card.model_validate(row)
