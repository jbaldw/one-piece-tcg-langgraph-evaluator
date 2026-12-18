import json
from datetime import UTC, date, datetime

import pytest
from conftest import LEGAL_ENTRIES, make_deck
from pydantic import ValidationError

from op_tcg_evaluator import meta
from op_tcg_evaluator.cards.connection import init_db
from op_tcg_evaluator.formats import Format

NOW = datetime(2026, 12, 18, tzinfo=UTC)
SINCE = date(2026, 11, 18)


def _listed(card_id: str, count: int | None = None) -> dict:
    set_code, number = card_id.split("-")
    card = {"name": "x", "set": set_code, "number": number}
    return card if count is None else card | {"count": count}


def _decklist(entries=LEGAL_ENTRIES, leader="OP01-001") -> dict:
    return {"leader": _listed(leader), "character": [_listed(c, n) for c, n in entries]}


def _tournament(n: int, day: str, players=40, fmt=None) -> dict:
    return {
        "id": f"{n:024x}",
        "game": "OP",
        "format": fmt,
        "name": f"Event {n}",
        "date": f"{day}T19:00:00.000Z",
        "players": players,
    }


def _standing(leader: str, placing: int, decklist=None, wins=3) -> dict:
    row = {
        "player": "someone",
        "name": "Someone",
        "placing": placing,
        "record": {"wins": wins, "losses": 1, "ties": 0},
        "deck": {"id": leader, "name": "x"},
    }
    return row if decklist is None else row | {"decklist": decklist}


class FakeApi:
    def __init__(self, responses: dict):
        self.responses = responses
        self.calls = []

    def get(self, path, params=None, cache=False):
        key = path if params is None else f"{path}?page={params['page']}"
        self.calls.append((key, cache))
        return self.responses.get(key, [])


def test_to_deck_combines_printings_and_reads_promo_ids():
    deck = meta.to_deck(
        {
            "leader": _listed("OP01-001"),
            "character": [_listed("OP01-002", 2), _listed("OP01-002", 2)],
            "event": [_listed("P-096", 1)],
        }
    )
    assert deck.leader_id == "OP01-001"
    assert deck.entries() == [("OP01-002", 4), ("P-096", 1)]


@pytest.mark.parametrize(
    "decklist",
    [
        _decklist() | {"don": [_listed("OP01-002", 10)]},
        {"leader": {"name": "x", "set": "OP01/../x", "number": "001"}},
        {"character": []},
    ],
)
def test_to_deck_rejects_lists_that_dont_fit(decklist):
    with pytest.raises(ValidationError):
        meta.to_deck(decklist)


def _api() -> FakeApi:
    event, extra, small, old = 1, 2, 3, 4
    return FakeApi(
        {
            "/tournaments?page=1": [
                {"id": "../../etc", "name": "bad", "date": "2026-12-10", "players": 50},
                _tournament(event, "2026-12-10"),
                _tournament(extra, "2026-12-09", fmt="EXTRA"),
                _tournament(small, "2026-12-08", players=8),
                _tournament(old, "2026-11-01"),
            ],
            f"/tournaments/{event:024x}/standings": [
                _standing("OP01-001", 1, _decklist(), wins=5),
                _standing("OP01-001", 2, _decklist()),
                _standing("OP02-001", 3),
                _standing("OP02-001", 4, {"leader": "not a card"}),
                _standing("OP01-001", 5) | {"deck": {}},
            ],
        }
    )


def test_collect_reads_recent_events_in_the_format():
    api = _api()
    report = meta.collect(api, Format.STANDARD, SINCE, NOW)
    assert report.tournaments == 1
    assert {k: v.entries for k, v in report.leaders.items()} == {"OP01-001": 2, "OP02-001": 2}
    assert report.leaders["OP01-001"].wins == 8
    assert [m.placing for m in report.decks] == [1, 2]
    assert report.malformed == 1
    # Only the matching event's standings are read (and cached, being over 2 days old), and
    # paging stops once a page reaches events older than `since`.
    assert api.calls == [
        ("/tournaments?page=1", False),
        (f"/tournaments/{1:024x}/standings", True),
    ]


def test_recent_standings_are_not_cached():
    api = _api()
    meta.collect(api, Format.STANDARD, SINCE, datetime(2026, 12, 11, tzinfo=UTC))
    assert (f"/tournaments/{1:024x}/standings", False) in api.calls


def test_legal_decks_rejects_illegal_lists(card_store, regulation):
    report = meta.collect(_api(), Format.STANDARD, SINCE, NOW)
    report.decks[1].deck = make_deck(*LEGAL_ENTRIES[:-1], ("OP01-030", 2))
    legal, problems = meta.legal_decks(report.decks, card_store, regulation)
    assert [m.placing for m in legal] == [1]
    assert problems[0].startswith("OP01-030 (Green Card) is Green")


def _meta_deck(placing, leader="OP01-001", players=40) -> meta.MetaDeck:
    return meta.MetaDeck(
        deck=make_deck(*LEGAL_ENTRIES, leader=leader),
        tournament_id="a" * 24,
        tournament_name="Event",
        tournament_date=date(2026, 12, 10),
        players=players,
        placing=placing,
        record=meta._Record(wins=3, losses=1, ties=0),
    )


def test_gauntlet_takes_most_played_leaders_and_skips_those_without_lists():
    leaders = {
        "OP02-001": meta.LeaderStats(entries=9),
        "OP01-001": meta.LeaderStats(entries=5),
    }
    decks = [_meta_deck(3), _meta_deck(1, players=10), _meta_deck(1, players=60)]
    gauntlet, notes = meta.choose_gauntlet(
        leaders, decks, {"OP01-001": "Monkey.D.Luffy"}, size=2, playable=None
    )
    assert notes == ["OP02-001: no public legal list, skipped"]
    assert [(g.rank, g.opponent.name) for g in gauntlet] == [(1, "OP01-001 Monkey D Luffy")]
    # Best placing first, then the bigger event.
    assert gauntlet[0].meta.players == 60


def test_gauntlet_falls_back_to_a_list_that_can_be_simulated():
    tried = []

    def playable(opponent):
        tried.append(opponent)
        return "OP99-001 is not in the simulator's card list" if len(tried) == 1 else None

    leaders = {"OP01-001": meta.LeaderStats(entries=5)}
    gauntlet, notes = meta.choose_gauntlet(
        leaders, [_meta_deck(1), _meta_deck(2)], {}, size=6, playable=playable
    )
    assert [g.meta.placing for g in gauntlet] == [2]
    assert notes == [
        "OP01-001: a list can't be simulated (OP99-001 is not in the simulator's card list)"
    ]


def test_saved_gauntlet_loads_per_format(tmp_path):
    db = tmp_path / "cards.db"
    init_db(db)
    report = meta.MetaReport(leaders={"OP01-001": meta.LeaderStats(entries=5)})
    decks = [_meta_deck(1), _meta_deck(2)]
    gauntlet, _ = meta.choose_gauntlet(report.leaders, decks, {}, size=6, playable=None)
    meta.save(db, Format.STANDARD, report, decks, gauntlet, date(2026, 12, 18))

    loaded = meta.load_gauntlet(db, Format.STANDARD)
    assert loaded.fetched_on == date(2026, 12, 18)
    assert [o.name for o in loaded.opponents] == ["OP01-001"]
    assert loaded.opponents[0].entries() == decks[0].deck.entries()
    assert meta.load_gauntlet(db, Format.EXTRA) is None

    # A second fetch replaces the first.
    meta.save(db, Format.STANDARD, report, decks[1:], [], date(2026, 12, 19))
    assert meta.load_gauntlet(db, Format.STANDARD) is None


def test_no_gauntlet_without_meta_tables(tmp_path):
    import sqlite3

    db = tmp_path / "old.db"
    sqlite3.connect(db).close()
    assert meta.load_gauntlet(db, Format.STANDARD) is None
    assert meta.load_gauntlet(tmp_path / "missing.db", Format.STANDARD) is None


def test_clean_text_drops_terminal_escapes():
    assert meta.clean_text("Cup\x1b[2J #1\r\n" + "x" * 200)[:8] == "Cup[2J #"
    assert len(meta.clean_text("x" * 200)) == 120


def test_api_serves_cached_replies_without_a_request(tmp_path):
    (tmp_path / "tournaments_abc_standings.json").write_text(json.dumps([1]), encoding="utf-8")
    api = meta.LimitlessApi(tmp_path, delay=0)
    assert api.get("/tournaments/abc/standings", cache=True) == [1]
