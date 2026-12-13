from pathlib import Path
from typing import Annotated, NoReturn

import typer

from op_tcg_evaluator.cards.optcgapi import cache_dir, fetch_all
from op_tcg_evaluator.cards.seed import seed_db
from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.config import get_settings
from op_tcg_evaluator.deck import Deck, DecklistError, parse_decklist
from op_tcg_evaluator.deck_view import open_in_browser, write_deck_page
from op_tcg_evaluator.formats import Format, Regulation
from op_tcg_evaluator.graph import DeckState, build_graph
from op_tcg_evaluator.legality import deck_problems
from op_tcg_evaluator.models import CardCategory, EvaluationResult

app = typer.Typer(help="Evaluate One Piece TCG decklists.", no_args_is_help=True)

LeaderArgument = Annotated[str, typer.Argument(help="Leader card ID, e.g. OP01-001.")]
DecklistArgument = Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)]
ShowOption = Annotated[
    bool, typer.Option("--show", help="Also write an HTML page of the deck's card images.")
]
FormatOption = Annotated[
    Format, typer.Option("--format", help="Tournament format whose bans and blocks apply.")
]


@app.command("fetch-cards")
def fetch_cards() -> None:
    """Download the official card list from optcgapi.com into the data directory."""
    dest = cache_dir(get_settings().db_path)
    counts = fetch_all(dest)
    summary = ", ".join(f"{n} {source}" for source, n in counts.items())
    typer.echo(f"Saved {summary} printings to {dest}")


@app.command()
def seed() -> None:
    """Load the cached card list (from fetch-cards) into the database."""
    seed_db(get_settings().db_path)


@app.command()
def generate(
    leader_id: LeaderArgument, show: ShowOption = False, format: FormatOption = Format.STANDARD
) -> None:
    """Have Claude build a 50-card deck for a leader and print it as a decklist file."""
    card_store = _card_store()
    final = _run(DeckState(leader_id=leader_id, skip_evaluation=True), card_store, format)
    typer.echo(final.deck.to_text(), nl=False)
    if show:
        _show_deck(final.deck, card_store)


@app.command()
def build(
    leader_id: LeaderArgument, show: ShowOption = False, format: FormatOption = Format.STANDARD
) -> None:
    """Generate a deck for a leader, evaluate it, and print both as one JSON object."""
    card_store = _card_store()
    final = _run(DeckState(leader_id=leader_id), card_store, format)
    typer.echo(final.model_dump_json(include={"deck", "evaluation"}, indent=2))
    if show:
        _show_deck(final.deck, card_store, final.evaluation)


@app.command()
def evaluate(decklist_file: DecklistArgument, format: FormatOption = Format.STANDARD) -> None:
    """Evaluate a decklist file (leader id on line 1, then '<qty>x<card id>' lines)."""
    deck = _read_deck(decklist_file)
    final = _run(DeckState(leader_id=deck.leader_id, deck=deck), _card_store(), format)
    typer.echo(final.evaluation.model_dump_json(indent=2))


@app.command("show")
def show_command(decklist_file: DecklistArgument, format: FormatOption = Format.STANDARD) -> None:
    """Write an HTML page of a decklist's card images and open it in your browser."""
    deck = _read_deck(decklist_file)
    card_store = _card_store()
    known = card_store.get_many([deck.leader_id, *deck.card_ids()])
    blocking = [
        f"{card_id} is not in the card database"
        for card_id in dict.fromkeys([deck.leader_id, *deck.card_ids()])
        if card_id not in known
    ]
    leader = known.get(deck.leader_id)
    if leader is not None and leader.category != CardCategory.LEADER:
        blocking.insert(0, f"{deck.leader_id} ({leader.name}) is a {leader.category}, not a Leader")
    if blocking:
        _fail(blocking)
    # A deck that breaks a rule (e.g. an off-color card) is still worth looking at.
    for problem in deck_problems(deck, card_store, Regulation(format)):
        typer.echo(f"warning: {problem}", err=True)
    _show_deck(deck, card_store)


def _card_store() -> CardStore:
    return CardStore(get_settings().db_path)


def _run(state: DeckState, card_store: CardStore, format: Format) -> DeckState:
    """Run the graph, and exit with its errors unless it ended with a legal deck."""
    graph = build_graph(card_store, Regulation(format))
    final = DeckState.model_validate(graph.invoke(state))
    if final.errors:
        if final.attempts:
            typer.echo(f"error: no legal deck after {final.attempts} attempts", err=True)
        _fail(final.errors)
    return final


def _read_deck(path: Path) -> Deck:
    # utf-8-sig drops the byte-order mark PowerShell's `>` writes, which would otherwise
    # become part of the leader ID.
    try:
        return parse_decklist(path.read_text(encoding="utf-8-sig"))
    except DecklistError as exc:
        _fail(exc.errors)


def _show_deck(
    deck: Deck, card_store: CardStore, evaluation: EvaluationResult | None = None
) -> None:
    # Status goes to stderr so generate's decklist and build's JSON on stdout stay clean.
    path = write_deck_page(deck, card_store, get_settings().db_path.parent / "decks", evaluation)
    try:
        shown = path.resolve().relative_to(Path.cwd())
    except ValueError:
        shown = path
    if open_in_browser(path):
        typer.echo(f"Opened deck page {shown}", err=True)
    else:
        typer.echo(f"Deck page written to {shown}; open it in your browser.", err=True)


def _fail(errors: list[str]) -> NoReturn:
    for error in errors:
        typer.echo(f"error: {error}", err=True)
    raise typer.Exit(code=1)
