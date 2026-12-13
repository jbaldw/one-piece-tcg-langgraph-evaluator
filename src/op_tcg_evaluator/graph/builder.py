"""The deck graph:

check_leader --(deck given)--> check_deck
             --(no deck)-----> generate -> check_deck
check_deck --(legal)-------------------> evaluate, or END when skip_evaluation
           --(illegal, attempts left)--> generate
           --(illegal, otherwise)------> END
"""

from functools import partial

from langgraph.graph import END, START, StateGraph

from op_tcg_evaluator import llm
from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.formats import Regulation
from op_tcg_evaluator.graph import nodes
from op_tcg_evaluator.graph.state import DeckState

MAX_GENERATION_ATTEMPTS = 3


def _after_check_leader(state: DeckState) -> str:
    if state.errors:
        return END
    return "check_deck" if state.deck is not None else "generate"


def _after_check_deck(state: DeckState) -> str:
    if not state.errors:
        return END if state.skip_evaluation else "evaluate"
    # attempts is 0 for a deck read from a file, which Claude never gets to fix.
    if 0 < state.attempts < MAX_GENERATION_ATTEMPTS:
        return "generate"
    return END


def build_graph(
    card_store: CardStore,
    regulation: Regulation,
    ask_for_deck: nodes.AskForDeck = llm.ask_for_deck,
    ask_for_evaluation: nodes.AskForEvaluation = llm.ask_for_evaluation,
):
    """`ask_for_deck` and `ask_for_evaluation` are the Claude calls; tests pass fakes."""
    graph = StateGraph(DeckState)
    graph.add_node(
        "check_leader", partial(nodes.check_leader, card_store=card_store, regulation=regulation)
    )
    graph.add_node(
        "generate",
        partial(
            nodes.generate, card_store=card_store, regulation=regulation, ask_for_deck=ask_for_deck
        ),
    )
    graph.add_node(
        "check_deck", partial(nodes.check_deck, card_store=card_store, regulation=regulation)
    )
    graph.add_node(
        "evaluate",
        partial(nodes.evaluate, card_store=card_store, ask_for_evaluation=ask_for_evaluation),
    )

    graph.add_edge(START, "check_leader")
    graph.add_conditional_edges(
        "check_leader", _after_check_leader, ["check_deck", "generate", END]
    )
    graph.add_edge("generate", "check_deck")
    graph.add_conditional_edges("check_deck", _after_check_deck, ["evaluate", "generate", END])
    graph.add_edge("evaluate", END)
    return graph.compile()
