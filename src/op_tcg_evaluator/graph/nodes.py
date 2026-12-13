"""Graph nodes. Each one reads the state, calls plain functions, and returns its update."""

from collections.abc import Callable

from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.deck import Deck
from op_tcg_evaluator.formats import Regulation
from op_tcg_evaluator.graph.state import DeckState
from op_tcg_evaluator.legality import banned_pairs_within, deck_problems, leader_problem, legal_pool
from op_tcg_evaluator.models import EvaluationResult
from op_tcg_evaluator.prompts import evaluation_prompt, generation_prompt
from op_tcg_evaluator.simulate import SimulationError, SimulationReport

AskForDeck = Callable[[str], tuple[Deck | None, list[str]]]
AskForEvaluation = Callable[[str], EvaluationResult]
RunSimulation = Callable[[Deck], SimulationReport]


def check_leader(state: DeckState, card_store: CardStore, regulation: Regulation) -> dict:
    # Runs first so a typo or a non-leader fails before any call to Claude.
    problem = leader_problem(state.leader_id, card_store, regulation)
    return {"errors": [problem]} if problem else {}


def generate(
    state: DeckState, card_store: CardStore, regulation: Regulation, ask_for_deck: AskForDeck
) -> dict:
    leader = card_store.get_many([state.leader_id])[state.leader_id]
    pool = legal_pool(leader, card_store, regulation)
    prompt = generation_prompt(
        leader, pool, banned_pairs_within(pool, regulation), state.deck, state.errors
    )
    deck, errors = ask_for_deck(prompt)
    return {"attempts": state.attempts + 1, "deck": deck, "errors": errors}


def check_deck(state: DeckState, card_store: CardStore, regulation: Regulation) -> dict:
    if state.deck is None:
        return {}  # Claude's reply didn't fit the schema; errors already say why.
    errors = deck_problems(state.deck, card_store, regulation)
    if state.deck.leader_id != state.leader_id:
        errors.insert(0, f"leader_id must be {state.leader_id}, got {state.deck.leader_id}")
    return {"errors": errors}


def simulate(state: DeckState, run_simulation: RunSimulation) -> dict:
    try:
        return {"simulation": run_simulation(state.deck)}
    except SimulationError as exc:
        return {"simulation_error": str(exc)}


def evaluate(state: DeckState, card_store: CardStore, ask_for_evaluation: AskForEvaluation) -> dict:
    cards = card_store.get_many([state.deck.leader_id, *state.deck.card_ids()])
    prompt = evaluation_prompt(state.deck, cards, state.simulation)
    return {"evaluation": ask_for_evaluation(prompt)}
