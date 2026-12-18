"""The deck graph, with fakes standing in for the two Claude calls."""

import pytest
from conftest import LEADER, LEGAL_DECK, make_deck

from op_tcg_evaluator.deck import Deck
from op_tcg_evaluator.graph import DeckState, build_graph
from op_tcg_evaluator.models import EvaluationResult
from op_tcg_evaluator.simulate import OpponentResult, SimulationError, SimulationReport

FAKE_RESULT = EvaluationResult(score=70, strengths=["s"], weaknesses=["w"], suggestions=["x"])
TOO_SMALL = make_deck(("OP01-002", 4))
OFF_COLOR = make_deck(*[(f"OP01-{i:03d}", 4) for i in range(2, 14)], ("OP01-030", 2))


class FakeClaude:
    """Replays queued deck replies and records every prompt. None is a reply that didn't
    fit the schema."""

    def __init__(self, *replies: Deck | None):
        self.replies = list(replies)
        self.deck_prompts: list[str] = []
        self.evaluation_prompts: list[str] = []

    def ask_for_deck(self, prompt: str):
        self.deck_prompts.append(prompt)
        reply = self.replies.pop(0)
        if reply is None:
            return None, ["response did not match the schema"]
        return reply, []

    def ask_for_evaluation(self, prompt: str) -> EvaluationResult:
        self.evaluation_prompts.append(prompt)
        return FAKE_RESULT


def _run(state: DeckState, claude: FakeClaude, card_store, regulation) -> DeckState:
    graph = build_graph(card_store, regulation, claude.ask_for_deck, claude.ask_for_evaluation)
    return DeckState.model_validate(graph.invoke(state))


def test_generates_then_evaluates(card_store, regulation):
    claude = FakeClaude(LEGAL_DECK)
    final = _run(DeckState(leader_id=LEADER), claude, card_store, regulation)
    assert final.attempts == 1
    assert final.errors == []
    assert final.deck == LEGAL_DECK
    assert final.evaluation == FAKE_RESULT
    assert "Red Card 14" in claude.evaluation_prompts[0]
    assert "Roronoa Zoro" in claude.evaluation_prompts[0]


def test_generation_prompt_uses_the_legal_pool(card_store, regulation):
    claude = FakeClaude(LEGAL_DECK)
    _run(DeckState(leader_id=LEADER, skip_evaluation=True), claude, card_store, regulation)
    prompt = claude.deck_prompts[0]
    assert "OP01-002 | Red Card 2 | Character | cost 2 | 3000 power | +1000 counter" in prompt
    assert "OP01-030" not in prompt


def test_skip_evaluation_stops_after_a_legal_deck(card_store, regulation):
    claude = FakeClaude(LEGAL_DECK)
    final = _run(DeckState(leader_id=LEADER, skip_evaluation=True), claude, card_store, regulation)
    assert final.deck == LEGAL_DECK
    assert final.evaluation is None
    assert claude.evaluation_prompts == []


def test_legal_on_third_try_after_feedback(card_store, regulation):
    claude = FakeClaude(OFF_COLOR, None, LEGAL_DECK)
    final = _run(DeckState(leader_id=LEADER), claude, card_store, regulation)
    assert final.attempts == 3
    assert final.errors == []
    assert final.evaluation == FAKE_RESULT
    # The second prompt carries the first attempt's rule errors.
    assert OFF_COLOR.to_text() in claude.deck_prompts[1]
    assert "OP01-030 (Green Card) is Green" in claude.deck_prompts[1]
    assert "response did not match the schema" in claude.deck_prompts[2]


def test_gives_up_after_three_tries(card_store, regulation):
    # A 4th reply is queued to prove the graph never asks for it.
    claude = FakeClaude(TOO_SMALL, TOO_SMALL, TOO_SMALL, LEGAL_DECK)
    final = _run(DeckState(leader_id=LEADER), claude, card_store, regulation)
    assert final.attempts == 3
    assert final.evaluation is None
    assert any("50 cards" in e for e in final.errors)
    assert claude.evaluation_prompts == []


def test_wrong_leader_in_reply_is_rejected(card_store, regulation):
    wrong = LEGAL_DECK.model_copy(update={"leader_id": "OP02-001"})
    final = _run(
        DeckState(leader_id=LEADER), FakeClaude(wrong, wrong, wrong), card_store, regulation
    )
    assert final.errors[0] == "leader_id must be OP01-001, got OP02-001"


@pytest.mark.parametrize("leader_id", ["OP09-001", "OP01-002"])
def test_bad_leader_stops_before_claude(card_store, regulation, leader_id):
    claude = FakeClaude()
    final = _run(DeckState(leader_id=leader_id), claude, card_store, regulation)
    assert final.errors[0].startswith(f"leader_id: {leader_id}")
    assert claude.deck_prompts == []


def test_given_deck_is_checked_then_evaluated(card_store, regulation):
    claude = FakeClaude()
    final = _run(DeckState(leader_id=LEADER, deck=LEGAL_DECK), claude, card_store, regulation)
    assert final.evaluation == FAKE_RESULT
    assert claude.deck_prompts == []


def test_illegal_given_deck_is_not_regenerated(card_store, regulation):
    claude = FakeClaude()
    final = _run(DeckState(leader_id=LEADER, deck=OFF_COLOR), claude, card_store, regulation)
    assert final.evaluation is None
    assert any("OP01-030 (Green Card) is Green" in e for e in final.errors)
    assert claude.deck_prompts == [] and claude.evaluation_prompts == []


REPORT = SimulationReport(
    engine_commit="abc",
    bot="heuristic",
    games_per_opponent=4,
    results=[
        OpponentResult(
            opponent="red-aggro",
            games=4,
            wins=3,
            losses=1,
            stopped=0,
            games_going_first=2,
            wins_going_first=2,
            average_turns=9.0,
        )
    ],
)


def _run_with_simulation(state, claude, card_store, regulation, run_simulation):
    graph = build_graph(
        card_store, regulation, claude.ask_for_deck, claude.ask_for_evaluation, run_simulation
    )
    return DeckState.model_validate(graph.invoke(state))


def test_simulation_results_reach_the_evaluation_prompt(card_store, regulation):
    claude, simulated = FakeClaude(), []

    def run_simulation(deck):
        simulated.append(deck)
        return REPORT

    final = _run_with_simulation(
        DeckState(leader_id=LEADER, deck=LEGAL_DECK), claude, card_store, regulation, run_simulation
    )
    assert simulated == [LEGAL_DECK]
    assert final.simulation == REPORT
    assert final.evaluation == FAKE_RESULT
    assert (
        "vs red-aggro: 3 wins, 1 losses, 0 unfinished (win rate 75%" in claude.evaluation_prompts[0]
    )


def test_failed_simulation_still_evaluates(card_store, regulation):
    def run_simulation(deck):
        raise SimulationError(["Node.js 22 or newer is needed"])

    claude = FakeClaude()
    final = _run_with_simulation(
        DeckState(leader_id=LEADER, deck=LEGAL_DECK), claude, card_store, regulation, run_simulation
    )
    assert final.simulation is None
    assert final.simulation_error == "Node.js 22 or newer is needed"
    assert final.evaluation == FAKE_RESULT
    assert "<simulation>" not in claude.evaluation_prompts[0]


def test_illegal_deck_is_never_simulated(card_store, regulation):
    def run_simulation(deck):
        raise AssertionError("simulated an illegal deck")

    final = _run_with_simulation(
        DeckState(leader_id=LEADER, deck=OFF_COLOR),
        FakeClaude(),
        card_store,
        regulation,
        run_simulation,
    )
    assert final.errors and final.simulation is None


def test_skip_evaluation_skips_simulation(card_store, regulation):
    def run_simulation(deck):
        raise AssertionError("simulated during generate")

    final = _run_with_simulation(
        DeckState(leader_id=LEADER, skip_evaluation=True),
        FakeClaude(LEGAL_DECK),
        card_store,
        regulation,
        run_simulation,
    )
    assert final.deck == LEGAL_DECK and final.simulation is None
