"""Whether a deck can be played: deck construction rules plus the format's bans and blocks.

Every problem is a sentence Claude can act on, because the same checks drive both the
errors users see and the feedback Claude gets when it retries.
"""

from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.deck import MAIN_DECK_SIZE, MAX_COPIES, Deck
from op_tcg_evaluator.formats import Regulation
from op_tcg_evaluator.models import Card, CardCategory

ANY_NUMBER_TEXT = "you may have any number of this card in your deck"


def leader_problem(leader_id: str, card_store: CardStore, regulation: Regulation) -> str | None:
    leader = card_store.get_many([leader_id]).get(leader_id)
    if leader is None:
        return f"leader_id: {leader_id} is not in the card database"
    if leader.category != CardCategory.LEADER:
        return f"leader_id: {leader_id} ({leader.name}) is a {leader.category}, not a Leader"
    return regulation.card_problem(leader)


def deck_problems(deck: Deck, card_store: CardStore, regulation: Regulation) -> list[str]:
    """Every rule the deck breaks, or an empty list if it's legal."""
    ids = deck.card_ids()
    errors = []
    if len(ids) != len(set(ids)):
        errors.append("each card id may appear only once; combine quantities")
    total = sum(quantity for _, quantity in deck.entries())
    if total != MAIN_DECK_SIZE:
        errors.append(f"main deck must have {MAIN_DECK_SIZE} cards, got {total}")

    if problem := leader_problem(deck.leader_id, card_store, regulation):
        errors.append(problem)
    cards = card_store.get_many([deck.leader_id, *ids])
    leader = cards.get(deck.leader_id)
    if leader is not None and leader.category != CardCategory.LEADER:
        leader = None

    for card_id in dict.fromkeys(ids):
        if problem := _card_problem(card_id, cards.get(card_id), leader, regulation):
            errors.append(problem)
    for card_id, quantity in deck.entries():
        if problem := _copy_problem(card_id, cards.get(card_id), quantity):
            errors.append(problem)
    errors.extend(regulation.pair_problems([deck.leader_id, *ids]))
    errors.extend(regulation.copy_problems(deck.entries()))
    return errors


def _card_problem(
    card_id: str, card: Card | None, leader: Card | None, regulation: Regulation
) -> str | None:
    if card is None:
        return f"{card_id} is not in the card database"
    if card.category == CardCategory.LEADER:
        return f"{card_id} ({card.name}) is a Leader and cannot be in the main deck"
    if leader is not None and not set(card.colors) & set(leader.colors):
        return (
            f"{card_id} ({card.name}) is {card.color}, but leader {leader.id} "
            f"({leader.name}) is {leader.color}"
        )
    return regulation.card_problem(card)


def allows_any_number(card: Card) -> bool:
    """Whether the card's own text lifts the copy limit, as OP18-093 Sleeptids does."""
    return ANY_NUMBER_TEXT in (card.card_text or "").lower()


def _copy_problem(card_id: str, card: Card | None, quantity: int) -> str | None:
    # An unknown card is already reported by _card_problem.
    if quantity <= MAX_COPIES or card is None or allows_any_number(card):
        return None
    return f"{card_id} ({card.name}) may have at most {MAX_COPIES} copies, got {quantity}"


def legal_pool(leader: Card, card_store: CardStore, regulation: Regulation) -> list[Card]:
    """Every card the leader's deck may use.

    Cards banned in a pair with the leader are left out too. Pairs of two deck cards stay
    in, since either card alone is fine; see banned_pairs_within.
    """
    excluded = regulation.banned_with(leader.id)
    return [
        card
        for card in card_store.non_leaders_in_colors(leader.colors)
        if card.id not in excluded and regulation.card_problem(card) is None
    ]


def banned_pairs_within(pool: list[Card], regulation: Regulation) -> list[tuple[str, str]]:
    ids = {card.id for card in pool}
    return [(a, b) for a, b in regulation.rules.banned_pairs if a in ids and b in ids]
