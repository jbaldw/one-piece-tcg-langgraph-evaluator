import shutil
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from op_tcg_evaluator import meta
from op_tcg_evaluator.cards.connection import init_db
from op_tcg_evaluator.cards.optcgapi import cache_dir, fetch_all
from op_tcg_evaluator.cards.seed import seed_db
from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.config import get_settings
from op_tcg_evaluator.deck import Deck, DecklistError, parse_decklist
from op_tcg_evaluator.deck_view import open_in_browser, write_deck_page
from op_tcg_evaluator.formats import Format, Regulation
from op_tcg_evaluator.graph import DeckState, build_graph
from op_tcg_evaluator.legality import deck_problems
from op_tcg_evaluator.live_table import LiveTable
from op_tcg_evaluator.models import CardCategory, EvaluationResult
from op_tcg_evaluator.simulate import (
    DEFAULT_GAMES_PER_OPPONENT,
    Opponent,
    SimulationError,
    SimulationReport,
    load_opponents,
    simulate,
)

app = typer.Typer(help="Evaluate One Piece TCG decklists.", no_args_is_help=True)

LeaderArgument = Annotated[str, typer.Argument(help="Leader card ID, e.g. OP01-001.")]
DecklistArgument = Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)]
ShowOption = Annotated[
    bool, typer.Option("--show", help="Also write an HTML page of the deck's card images.")
]
FormatOption = Annotated[
    Format, typer.Option("--format", help="Tournament format whose bans and blocks apply.")
]
GamesOption = Annotated[
    int,
    typer.Option(
        "--games", min=0, help="Simulated games against each opponent deck; 0 skips simulation."
    ),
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


@app.command("fetch-meta")
def fetch_meta(
    format: FormatOption = Format.STANDARD,
    days: Annotated[int, typer.Option(min=1, help="How far back to look for events.")] = (
        meta.DEFAULT_DAYS
    ),
    decks: Annotated[int, typer.Option(min=1, help="Opponent decks in the gauntlet.")] = (
        meta.DEFAULT_GAUNTLET_SIZE
    ),
) -> None:
    """Fetch recent tournament results from Limitless and pick the opponent decks."""
    db_path = get_settings().db_path
    card_store = _card_store()
    init_db(db_path)
    today = datetime.now(UTC).date()
    typer.echo(f"Reading {format} events since {meta.since_days(days, today)} from Limitless...")
    api = meta.LimitlessApi(db_path.parent / "limitless")
    report = meta.collect(api, format, meta.since_days(days, today))
    legal, problems = meta.legal_decks(report.decks, card_store, Regulation(format))
    typer.echo(
        f"{report.tournaments} events, {sum(s.entries for s in report.leaders.values())} "
        f"players, {len(report.leaders)} leaders. {len(report.decks)} public decklists: "
        f"{len(legal)} legal, {len(problems)} rejected, {report.malformed} malformed."
    )
    for problem in problems[:3]:
        typer.echo(f"  rejected: {problem}")

    playable = _playable
    if shutil.which("node") is None:
        typer.echo("warning: Node.js not found, so decks weren't test-played", err=True)
        playable = None
    leader_names = {c.id: c.name for c in card_store.get_many(report.leaders).values()}
    typer.echo(f"Test-playing candidates for the top {decks} leaders...")
    gauntlet, notes = meta.choose_gauntlet(report.leaders, legal, leader_names, decks, playable)
    for note in notes:
        typer.echo(f"  {note}")
    if not gauntlet:
        _fail(["no playable meta decks found; opponents stay the built-in test decks"])
    meta.save(db_path, format, report, legal, gauntlet, today)

    total = sum(s.entries for s in report.leaders.values())
    typer.echo(f"Gauntlet ({format}):")
    for g in gauntlet:
        share = report.leaders[g.opponent.leader_id].entries / total
        placed = f"placed {g.meta.placing} of {g.meta.players}" if g.meta.placing else "played"
        typer.echo(
            f"  {g.rank}. {g.opponent.name:<40} {share:>6.1%} of players, "
            f"list {placed} on {g.meta.tournament_date}"
        )


def _playable(opponent: Opponent) -> str | None:
    # One mirror game catches cards the simulator doesn't know before they break a real run.
    try:
        simulate(opponent, [opponent], games_per_opponent=1)
    except SimulationError as exc:
        return "; ".join(exc.errors)
    return None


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
    leader_id: LeaderArgument,
    show: ShowOption = False,
    format: FormatOption = Format.STANDARD,
    games: GamesOption = DEFAULT_GAMES_PER_OPPONENT,
) -> None:
    """Generate a deck for a leader, simulate and evaluate it, and print all of it as JSON."""
    card_store = _card_store()
    final = _run(DeckState(leader_id=leader_id), card_store, format, games)
    typer.echo(final.model_dump_json(include={"deck", "simulation", "evaluation"}, indent=2))
    if show:
        _show_deck(final.deck, card_store, final.evaluation)


@app.command()
def evaluate(
    decklist_file: DecklistArgument,
    format: FormatOption = Format.STANDARD,
    games: GamesOption = DEFAULT_GAMES_PER_OPPONENT,
) -> None:
    """Simulate and evaluate a decklist file (leader id on line 1, then '<qty>x<card id>')."""
    deck = _read_deck(decklist_file)
    final = _run(DeckState(leader_id=deck.leader_id, deck=deck), _card_store(), format, games)
    typer.echo(final.model_dump_json(include={"simulation", "evaluation"}, indent=2))


@app.command("simulate")
def simulate_command(
    decklist_file: DecklistArgument,
    games: GamesOption = DEFAULT_GAMES_PER_OPPONENT,
    seed: Annotated[int, typer.Option(help="Same seed and deck, same games.")] = 1,
    format: FormatOption = Format.STANDARD,
) -> None:
    """Play a decklist against the opponent decks and print win rates as JSON. No Claude call."""
    if games == 0:
        _fail(["--games must be at least 1"])
    deck = _read_deck(decklist_file)
    try:
        report = _simulate_with_notice(deck, _opponents(format), games, seed)
    except SimulationError as exc:
        _fail(exc.errors)
    typer.echo(report.model_dump_json(indent=2))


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


def _run(state: DeckState, card_store: CardStore, format: Format, games: int = 0) -> DeckState:
    """Run the graph, and exit with its errors unless it ended with a legal deck."""
    run_simulation = None
    if games and not state.skip_evaluation:
        run_simulation = partial(
            _simulate_with_notice,
            opponents=_opponents(format),
            games_per_opponent=games,
            card_store=card_store,
        )
    graph = build_graph(card_store, Regulation(format), run_simulation=run_simulation)
    final = DeckState.model_validate(graph.invoke(state))
    if final.simulation_error:
        typer.echo(
            f"warning: no simulation, evaluating without it: {final.simulation_error}", err=True
        )
    if final.errors:
        if final.attempts:
            typer.echo(f"error: no legal deck after {final.attempts} attempts", err=True)
        _fail(final.errors)
    return final


def _opponents(format: Format) -> list[Opponent]:
    # Results depend on which decks were played against, so say which and how fresh.
    gauntlet = meta.load_gauntlet(get_settings().db_path, format)
    if gauntlet is None:
        typer.echo("Opponents: built-in test decks (run fetch-meta for meta decks)", err=True)
        return load_opponents()
    typer.echo(f"Opponents: meta decks from Limitless, fetched {gauntlet.fetched_on}", err=True)
    return gauntlet.opponents


def _simulate_with_notice(
    deck: Deck,
    opponents: list[Opponent],
    games_per_opponent: int,
    seed: int = 1,
    card_store: CardStore | None = None,
) -> SimulationReport:
    # Simulation takes a minute or more, so the deck and a live results table go to stderr
    # while it runs. stdout stays clean for the final JSON.
    typer.echo(_deck_listing(deck, card_store), err=True)
    typer.echo(
        f"Simulating {games_per_opponent} games against each of {len(opponents)} opponent decks:",
        err=True,
    )
    table = LiveTable([o.name for o in opponents], games_per_opponent)
    table.start()
    try:
        return simulate(deck, opponents, games_per_opponent, seed, on_game=table.update)
    finally:
        table.finish()


def _deck_listing(deck: Deck, card_store: CardStore | None) -> str:
    """The decklist, with card names when the card database is at hand."""
    cards = card_store.get_many([deck.leader_id, *deck.card_ids()]) if card_store else {}

    def name(card_id: str) -> str:
        return f" {cards[card_id].name}" if card_id in cards else ""

    lines = [f"Deck: {deck.leader_id}{name(deck.leader_id)}"]
    lines += [f"  {e.quantity}x {e.card_id}{name(e.card_id)}" for e in deck.cards]
    return "\n".join(lines)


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
