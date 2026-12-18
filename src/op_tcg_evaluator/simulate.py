"""The only module that runs the game simulator.

The simulator is TheCardGoat's One Piece engine, bundled with engine/runner.ts into
engine/sim.mjs and run with Node.js. Each call plays bot-vs-bot games between a deck and
a set of opponent decks and returns win/loss counts, reporting each game as it ends.
See engine/README.md.
"""

import json
import shutil
import subprocess
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from op_tcg_evaluator.deck import Deck, validation_messages

SIM_BUNDLE = Path(__file__).parent / "engine" / "sim.mjs"
OPPONENTS_FILE = Path(__file__).parent / "opponents.json"
DEFAULT_GAMES_PER_OPPONENT = 20
# A healthy game takes 60-150 commands; the cap only ends games the bots can't finish.
MAX_COMMANDS = 1500
# Per opponent process. Games average a few seconds each.
SECONDS_PER_GAME_LIMIT = 30

Bot = Literal["heuristic", "greedy"]


class SimulationError(RuntimeError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


class Opponent(Deck):
    name: str = Field(pattern=r"^[A-Za-z0-9 _-]{1,40}$")
    description: str = ""


class GameResult(BaseModel):
    """One finished game, streamed while the rest are still being played."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["game"]
    opponent: str
    game: int = Field(ge=1)
    outcome: Literal["win", "loss", "stopped"]
    went_first: bool
    turns: int = Field(ge=0)


OnGame = Callable[[GameResult], None]


class OpponentResult(BaseModel):
    # The runner bundles third-party code, so its output is checked like any outside input.
    model_config = ConfigDict(extra="forbid")

    opponent: str
    games: int = Field(ge=0)
    wins: int = Field(ge=0)
    losses: int = Field(ge=0)
    # Games that ended without a winner: the command cap, a repeated state, or an engine error.
    stopped: int = Field(ge=0)
    stop_reasons: dict[str, int] = Field(default_factory=dict)
    games_going_first: int = Field(ge=0)
    wins_going_first: int = Field(ge=0)
    average_turns: float = Field(ge=0)

    @model_validator(mode="after")
    def _counts_add_up(self):
        if self.wins + self.losses + self.stopped != self.games:
            raise ValueError("wins + losses + stopped must equal games")
        if self.wins_going_first > min(self.wins, self.games_going_first):
            raise ValueError("wins_going_first is larger than wins or games_going_first")
        return self

    @property
    def win_rate(self) -> float | None:
        """Share of finished games won; stopped games don't count either way."""
        finished = self.wins + self.losses
        return self.wins / finished if finished else None


class SimulationReport(BaseModel):
    engine_commit: str
    bot: Bot
    games_per_opponent: int
    results: list[OpponentResult]

    @property
    def win_rate(self) -> float | None:
        wins = sum(r.wins for r in self.results)
        finished = wins + sum(r.losses for r in self.results)
        return wins / finished if finished else None


class _RunnerReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["result"]
    engine: dict[str, str]
    results: list[OpponentResult]
    errors: list[str]


def load_opponents(path: Path = OPPONENTS_FILE) -> list[Opponent]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Opponent.model_validate(deck) for deck in data["decks"]]


def simulate(
    deck: Deck,
    opponents: list[Opponent],
    games_per_opponent: int = DEFAULT_GAMES_PER_OPPONENT,
    seed: int = 1,
    bot: Bot = "heuristic",
    on_game: OnGame | None = None,
) -> SimulationReport:
    """Play `games_per_opponent` games against each opponent. Raises SimulationError.

    `on_game` is called with each game as it ends. Opponents play in parallel, so calls
    come from several threads at once.
    """
    node = shutil.which("node")
    if node is None:
        raise SimulationError(
            ["Node.js 22 or newer is needed to simulate games; install it or run with Docker"]
        )
    # One Node process per opponent: games are CPU-bound and each process uses one core.
    with ThreadPoolExecutor(max_workers=len(opponents) or 1) as pool:
        replies = list(
            pool.map(
                lambda indexed: _run_runner(
                    node,
                    deck,
                    indexed[1],
                    games_per_opponent,
                    seed + indexed[0] * 100_000,
                    bot,
                    on_game,
                ),
                enumerate(opponents),
            )
        )
    errors = list(dict.fromkeys(e for reply in replies for e in reply.errors))
    if errors:
        raise SimulationError(errors)
    return SimulationReport(
        engine_commit=replies[0].engine.get("commit", "unknown") if replies else "unknown",
        bot=bot,
        games_per_opponent=games_per_opponent,
        results=[result for reply in replies for result in reply.results],
    )


def _run_runner(
    node: str,
    deck: Deck,
    opponent: Opponent,
    games: int,
    seed: int,
    bot: Bot,
    on_game: OnGame | None,
) -> _RunnerReply:
    request = {
        "deck": deck.model_dump(include={"leader_id", "cards"}),
        "opponents": [opponent.model_dump(include={"name", "leader_id", "cards"})],
        "games_per_opponent": games,
        "seed": seed,
        "max_commands": MAX_COMMANDS,
        "bot": bot,
    }
    process = subprocess.Popen(
        [node, str(SIM_BUNDLE)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    timed_out = threading.Event()

    def kill_on_timeout() -> None:
        timed_out.set()
        process.kill()

    timer = threading.Timer(SECONDS_PER_GAME_LIMIT * max(games, 1), kill_on_timeout)
    # stderr is drained on its own thread so a chatty engine can't fill the pipe and stall.
    stderr: list[str] = []
    stderr_reader = threading.Thread(target=lambda: stderr.extend(process.stderr), daemon=True)
    timer.start()
    stderr_reader.start()
    try:
        process.stdin.write(json.dumps(request))
        process.stdin.close()
        reply = _read_stream(process.stdout, opponent, games, on_game)
        process.wait()
    except SimulationError:
        process.kill()
        # A kill can cut the last line short; report the timeout, not the broken line.
        if timed_out.is_set():
            raise SimulationError([f"simulation against {opponent.name} timed out"]) from None
        raise
    finally:
        timer.cancel()
        stderr_reader.join(timeout=5)
    if timed_out.is_set():
        raise SimulationError([f"simulation against {opponent.name} timed out"])
    if process.returncode != 0:
        last_line = ("".join(stderr).strip().splitlines() or ["no error output"])[-1]
        raise SimulationError([f"simulator failed against {opponent.name}: {last_line[:300]}"])
    if reply is None:
        raise SimulationError(["simulator reply was malformed: it ended without a result"])
    return reply


def _read_stream(
    lines, opponent: Opponent, games: int, on_game: OnGame | None
) -> _RunnerReply | None:
    """Validate each line as it arrives. Game lines go to `on_game`; the result is returned."""
    reply = None
    for line in lines:
        if not line.strip():
            continue
        try:
            kind = json.loads(line).get("type") if line.lstrip().startswith("{") else None
            if kind == "game" and reply is None:
                game = GameResult.model_validate_json(line)
                if game.opponent != opponent.name or game.game > games:
                    raise SimulationError(["simulator reported a game that wasn't requested"])
                if on_game is not None:
                    on_game(game)
            elif kind == "result" and reply is None:
                reply = _RunnerReply.model_validate_json(line)
            else:
                raise SimulationError(["simulator reply was malformed: unexpected line"])
        except (ValidationError, json.JSONDecodeError) as exc:
            messages = (
                validation_messages(exc) if isinstance(exc, ValidationError) else ["not JSON"]
            )
            raise SimulationError(
                [f"simulator reply was malformed: {m}" for m in messages]
            ) from None
    if reply is not None and any(r.opponent != opponent.name for r in reply.results):
        raise SimulationError(["simulator reply named an opponent that wasn't requested"])
    return reply
