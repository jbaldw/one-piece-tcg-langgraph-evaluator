from contextlib import closing
from datetime import date

import pytest

from op_tcg_evaluator.cards.connection import get_connection, init_db
from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.deck import Deck
from op_tcg_evaluator.formats import Format, Regulation

IMAGE_BASE = "https://optcgapi.com/media/static/Card_Images/"
LEADER = "OP01-001"

# Red leader OP01-001 with legal Red characters OP01-002..OP01-020, plus an off-color
# character and a second (Green) leader to trip the rules.
_CARDS = [
    (LEADER, "Roronoa Zoro", "Leader", "Red", None, 5000, None, 5),
    *[
        (f"OP01-{i:03d}", f"Red Card {i}", "Character", "Red", 2, 3000, 1000, None)
        for i in range(2, 21)
    ],
    ("OP01-030", "Green Card", "Character", "Green", 3, 4000, 1000, None),
    ("OP02-001", "Green Leader", "Leader", "Green", None, 5000, None, 4),
]


@pytest.fixture(scope="session")
def card_store(tmp_path_factory) -> CardStore:
    db = tmp_path_factory.mktemp("cards") / "cards.db"
    init_db(db)
    with closing(get_connection(db)) as conn, conn:
        # Every card gets a Standard-legal block, so format rules only fail where a test
        # sets them up to.
        conn.executemany(
            "INSERT INTO cards (id, name, category, color, cost, power, counter, life, block) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, '2')",
            _CARDS,
        )
        conn.executemany(
            "INSERT INTO card_colors (card_id, color) VALUES (?, ?)",
            [(c[0], c[3]) for c in _CARDS],
        )
        conn.execute("INSERT INTO card_types (card_id, type) VALUES ('OP01-001', 'Straw Hat Crew')")
        # Wording from OP18-093 Sleeptids, which lifts the 4-copy limit.
        conn.execute(
            "UPDATE cards SET card_text = 'Under the rules of this game, you may have any "
            "number of this card in your deck.' WHERE id = 'OP01-020'"
        )
        # OP01-002 has a parallel listed before its base printing; OP01-003 has only a parallel.
        conn.executemany(
            "INSERT INTO card_printings (image_id, card_id, source, image_url) VALUES (?, ?, ?, ?)",
            [
                ("OP01-001", "OP01-001", "set", f"{IMAGE_BASE}OP01-001.jpg"),
                ("OP01-002_p1", "OP01-002", "set", f"{IMAGE_BASE}OP01-002_p1.jpg"),
                ("OP01-002", "OP01-002", "set", f"{IMAGE_BASE}OP01-002.jpg"),
                ("OP01-003_p1", "OP01-003", "set", f"{IMAGE_BASE}OP01-003_p1.jpg"),
            ],
        )
    return CardStore(db)


@pytest.fixture(scope="session")
def regulation() -> Regulation:
    return Regulation(Format.STANDARD, date(2026, 12, 1))


def make_deck(*entries: tuple[str, int], leader: str = LEADER) -> Deck:
    return Deck(leader_id=leader, cards=[{"card_id": c, "quantity": q} for c, q in entries])


# 12 x 4 + 2 = 50 legal Red cards.
LEGAL_ENTRIES = [(f"OP01-{i:03d}", 4) for i in range(2, 14)] + [("OP01-014", 2)]
LEGAL_DECK = make_deck(*LEGAL_ENTRIES)
