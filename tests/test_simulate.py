"""The simulator bridge. Tests marked `needs_node` run the real bundle and skip without Node."""

import io
import json
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

from op_tcg_evaluator import simulate as sim
from op_tcg_evaluator.deck import Deck
from op_tcg_evaluator.simulate import (
    Opponent,
    OpponentResult,
    SimulationError,
    load_opponents,
    simulate,
)

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")

OPPONENTS = load_opponents()
RESULT = {
    "opponent": "red-aggro",
    "games": 4,
    "wins": 2,
    "losses": 1,
    "stopped": 1,
    "stop_reasons": {"max-actions": 1},
    "games_going_first": 2,
    "wins_going_first": 1,
    "average_turns": 9.5,
}


def _deck(opponent: Opponent) -> Deck:
    return Deck(leader_id=opponent.leader_id, cards=opponent.cards)


class FakeProcess:
    """Stands in for the Node process: replays fixed stdout and stderr."""

    def __init__(self, stdout: str, stderr: str, returncode: int):
        self.stdin = io.StringIO()
        self.stdout = io.StringIO(stdout)
        self.stderr = io.StringIO(stderr)
        self.returncode = returncode

    def wait(self):
        return self.returncode

    def kill(self):
        pass


def _fake_node(monkeypatch, stdout: str = "", stderr: str = "", returncode: int = 0):
    monkeypatch.setattr(sim.shutil, "which", lambda _: "node")
    monkeypatch.setattr(
        sim.subprocess, "Popen", lambda *a, **k: FakeProcess(stdout, stderr, returncode)
    )


def _game(**overrides) -> str:
    game = {
        "type": "game",
        "opponent": "red-aggro",
        "game": 1,
        "outcome": "win",
        "went_first": True,
        "turns": 9,
    }
    return json.dumps(game | overrides) + "\n"


def _reply(**overrides) -> str:
    reply = {
        "type": "result",
        "engine": {"commit": "abc", "bot": "heuristic"},
        "results": [RESULT],
        "errors": [],
    }
    return json.dumps(reply | overrides) + "\n"


def test_bundled_opponents_are_full_decks():
    assert len(OPPONENTS) == 6
    for opponent in OPPONENTS:
        assert sum(e.quantity for e in opponent.cards) == 50, opponent.name


def test_win_rate_leaves_out_unfinished_games():
    assert OpponentResult(**RESULT).win_rate == pytest.approx(2 / 3)


@pytest.mark.parametrize(
    "change",
    [{"wins": 3}, {"wins_going_first": 3}, {"games": -1}, {"surprise": "field"}],
)
def test_inconsistent_results_are_rejected(change):
    with pytest.raises(ValidationError):
        OpponentResult(**(RESULT | change))


def test_missing_node_is_a_clear_error(monkeypatch):
    monkeypatch.setattr(sim.shutil, "which", lambda _: None)
    with pytest.raises(SimulationError, match="Node.js 22"):
        simulate(_deck(OPPONENTS[0]), OPPONENTS[:1], 4)


def test_reply_becomes_a_report(monkeypatch):
    _fake_node(monkeypatch, stdout=_reply())
    report = simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)
    assert report.engine_commit == "abc"
    assert report.results[0].wins == 2


def test_each_game_is_reported_as_it_arrives(monkeypatch):
    _fake_node(monkeypatch, stdout=_game() + _game(game=2, outcome="loss") + _reply())
    seen = []
    simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4, on_game=seen.append)
    assert [(g.game, g.outcome) for g in seen] == [(1, "win"), (2, "loss")]


@pytest.mark.parametrize(
    "stdout",
    [
        _game(opponent="someone-else") + _reply(),
        _game(game=5) + _reply(),
    ],
)
def test_game_that_was_not_requested_is_rejected(monkeypatch, stdout):
    _fake_node(monkeypatch, stdout=stdout)
    with pytest.raises(SimulationError, match="wasn't requested"):
        simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)


@pytest.mark.parametrize(
    "stdout",
    [
        "not json\n",
        _reply(results=[RESULT | {"wins": 4}]),
        _reply(extra="field"),
        _game(outcome="draw") + _reply(),
        _reply() + _game(),
        _game(),
    ],
)
def test_malformed_reply_is_rejected(monkeypatch, stdout):
    _fake_node(monkeypatch, stdout=stdout)
    with pytest.raises(SimulationError, match="malformed"):
        simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)


def test_reply_for_another_opponent_is_rejected(monkeypatch):
    _fake_node(monkeypatch, stdout=_reply(results=[RESULT | {"opponent": "someone-else"}]))
    with pytest.raises(SimulationError, match="wasn't requested"):
        simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)


def test_runner_crash_reports_its_last_error_line(monkeypatch):
    _fake_node(monkeypatch, stderr="trace\nError: boom", returncode=1)
    with pytest.raises(SimulationError, match="Error: boom"):
        simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)


def test_runner_errors_are_raised(monkeypatch):
    _fake_node(monkeypatch, stdout=_reply(results=[], errors=["OP99-999 is not known"]))
    with pytest.raises(SimulationError) as exc:
        simulate(_deck(OPPONENTS[1]), OPPONENTS[:1], 4)
    assert exc.value.errors == ["OP99-999 is not known"]


@needs_node
def test_real_games_against_two_opponents():
    report = simulate(_deck(OPPONENTS[0]), OPPONENTS[1:3], 2)
    assert report.engine_commit.startswith("6de59de")
    assert [r.opponent for r in report.results] == ["blue-control", "green-midrange"]
    for result in report.results:
        assert result.games == 2 and result.games_going_first == 1


@needs_node
def test_same_seed_same_games():
    first = simulate(_deck(OPPONENTS[0]), OPPONENTS[1:2], 2, seed=7)
    second = simulate(_deck(OPPONENTS[0]), OPPONENTS[1:2], 2, seed=7)
    assert first == second


@needs_node
def test_unknown_card_is_reported_before_any_game():
    deck = Deck(leader_id="OP01-001", cards=[{"card_id": "OP99-999", "quantity": 4}])
    with pytest.raises(SimulationError, match="OP99-999 is not in the simulator's card list"):
        simulate(deck, OPPONENTS[:1], 2)


@needs_node
def test_repeatable_no_op_effect_does_not_stall_a_game():
    fixture = json.loads(
        (Path(__file__).parent / "fixtures" / "smoker_loop.json").read_text(encoding="utf-8")
    )
    deck = Deck.model_validate(fixture["deck"])
    opponent = Opponent.model_validate(fixture["opponent"])
    report = simulate(deck, [opponent], 1, seed=fixture["seed"], bot="greedy")
    assert report.results[0].stopped == 0
