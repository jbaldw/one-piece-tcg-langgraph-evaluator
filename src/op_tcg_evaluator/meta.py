"""Meta decks from Limitless (https://docs.limitlesstcg.com/developer), the opponents that
decks are simulated against.

Leader share and records come from every recent event; full decklists only from events
whose organizer made them public. Everything Limitless returns is outside input: replies are
validated field by field, decklists go through the same legality checks as generated decks,
and tournament names are cleaned, stored for reference, and never sent to Claude.
"""

import json
import re
import sqlite3
import time
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from op_tcg_evaluator.cards.connection import get_connection
from op_tcg_evaluator.cards.store import CardStore
from op_tcg_evaluator.deck import Deck, parse_decklist
from op_tcg_evaluator.formats import Format, Regulation
from op_tcg_evaluator.legality import deck_problems
from op_tcg_evaluator.models import CARD_ID_PATTERN
from op_tcg_evaluator.simulate import Opponent

API_URL = "https://play.limitlesstcg.com/api"
USER_AGENT = "op-tcg-evaluator"
# The API has no published limit for keyless use, so stay well under any reasonable one.
REQUEST_DELAY_SECONDS = 1.0
DEFAULT_DAYS = 30
DEFAULT_GAUNTLET_SIZE = 6
# Small events add noise to leader share and rarely have public lists.
MIN_PLAYERS = 16
# Standings can still change right after an event, so only older ones are cached.
SETTLED_AFTER = timedelta(days=2)
MAX_PAGES = 20
# Each candidate costs a test game, so a leader whose lists keep failing is skipped.
CANDIDATES_PER_LEADER = 3

# Returns why the deck can't be simulated, or None if it can.
PlayableCheck = Callable[[Opponent], str | None]


class LimitlessApi:
    def __init__(self, cache_dir: Path, delay: float = REQUEST_DELAY_SECONDS, timeout=30):
        self.cache_dir = cache_dir
        self.delay = delay
        self.timeout = timeout
        self._last_request = 0.0

    def get(self, path: str, params: dict | None = None, cache: bool = False):
        file = self.cache_dir / f"{re.sub(r'[^A-Za-z0-9]+', '_', path.strip('/'))}.json"
        if cache and file.exists():
            return json.loads(file.read_text(encoding="utf-8"))
        wait = self._last_request + self.delay - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        url = f"{API_URL}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.load(response)
        finally:
            self._last_request = time.monotonic()
        if cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = file.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(file)
        return data


class _Tournament(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # Goes into a URL path, so only the 24-hex-digit IDs Limitless uses are accepted.
    id: str = Field(pattern=r"^[0-9a-f]{24}$")
    format: str | None = None
    name: str
    date: datetime
    players: int = Field(ge=0)


class _Record(BaseModel):
    wins: int = Field(ge=0)
    losses: int = Field(ge=0)
    ties: int = Field(ge=0)


class _DeckType(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # Players whose deck wasn't recorded come back as "deck": {}.
    id: str | None = None


class _Standing(BaseModel):
    model_config = ConfigDict(extra="ignore")

    placing: int | None = Field(default=None, ge=1)
    record: _Record | None = None
    deck: _DeckType | None = None
    # Checked on its own, so one odd list doesn't cost the event's leader counts.
    decklist: dict | None = None


class _ListedCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int = Field(default=1, ge=1, le=50)
    name: str = ""
    set: str = Field(pattern=r"^[A-Z0-9]{1,6}$")
    number: str = Field(pattern=r"^\d{3}$")

    @property
    def card_id(self) -> str:
        return f"{self.set}-{self.number}"


class _Decklist(BaseModel):
    # Forbid unknown sections: a list with cards in one we don't read would come out short.
    model_config = ConfigDict(extra="forbid")

    leader: _ListedCard
    character: list[_ListedCard] = []
    event: list[_ListedCard] = []
    stage: list[_ListedCard] = []


def to_deck(decklist: dict) -> Deck:
    """A Limitless decklist as a Deck. Raises ValidationError if it doesn't fit."""
    listed = _Decklist.model_validate(decklist)
    counts: Counter[str] = Counter()
    for card in [*listed.character, *listed.event, *listed.stage]:
        counts[card.card_id] += card.count
    return Deck(
        leader_id=listed.leader.card_id,
        cards=[{"card_id": card_id, "quantity": n} for card_id, n in counts.items()],
    )


@dataclass
class LeaderStats:
    entries: int = 0
    wins: int = 0
    losses: int = 0
    ties: int = 0


@dataclass
class MetaDeck:
    deck: Deck
    tournament_id: str
    tournament_name: str
    tournament_date: date
    players: int
    placing: int | None
    record: _Record


@dataclass
class MetaReport:
    tournaments: int = 0
    leaders: dict[str, LeaderStats] = field(default_factory=dict)
    decks: list[MetaDeck] = field(default_factory=list)
    malformed: int = 0


def collect(api, format: Format, since: date, now: datetime | None = None) -> MetaReport:
    """Leader stats and decklists from events in `format` from `since` until `now`."""
    now = now or datetime.now(UTC)
    report = MetaReport()
    for tournament in _recent_tournaments(api, format, since, now):
        settled = now - tournament.date > SETTLED_AFTER
        rows = api.get(f"/tournaments/{tournament.id}/standings", cache=settled)
        if not isinstance(rows, list):
            continue
        report.tournaments += 1
        for row in rows:
            _add_standing(report, tournament, row)
    return report


def _recent_tournaments(api, format: Format, since: date, now: datetime) -> list[_Tournament]:
    found = []
    for page in range(1, MAX_PAGES + 1):
        rows = api.get("/tournaments", {"game": "OP", "limit": 50, "page": page})
        if not isinstance(rows, list) or not rows:
            break
        reached_since = False
        for row in rows:
            try:
                tournament = _Tournament.model_validate(row)
            except ValidationError:
                continue
            if tournament.date.date() < since:
                reached_since = True
            elif (
                tournament.date <= now
                and tournament.players >= MIN_PLAYERS
                and _format_of(tournament) == format
            ):
                found.append(tournament)
        # Newest first, so once one page reaches past `since`, later pages are all older.
        if reached_since:
            break
    return found


def _format_of(tournament: _Tournament) -> Format | None:
    # Standard events come back with no format at all.
    return {None: Format.STANDARD, "STANDARD": Format.STANDARD, "EXTRA": Format.EXTRA}.get(
        tournament.format
    )


def _add_standing(report: MetaReport, tournament: _Tournament, row) -> None:
    try:
        standing = _Standing.model_validate(row)
    except ValidationError:
        report.malformed += 1
        return
    record = standing.record or _Record(wins=0, losses=0, ties=0)
    if standing.deck and standing.deck.id and re.match(CARD_ID_PATTERN, standing.deck.id):
        stats = report.leaders.setdefault(standing.deck.id, LeaderStats())
        stats.entries += 1
        stats.wins += record.wins
        stats.losses += record.losses
        stats.ties += record.ties
    if standing.decklist is None:
        return
    try:
        deck = to_deck(standing.decklist)
    except ValidationError:
        report.malformed += 1
        return
    report.decks.append(
        MetaDeck(
            deck=deck,
            tournament_id=tournament.id,
            tournament_name=clean_text(tournament.name),
            tournament_date=tournament.date.date(),
            players=tournament.players,
            placing=standing.placing,
            record=record,
        )
    )


def clean_text(text: str, limit: int = 120) -> str:
    """Drop control characters (terminal escapes included) and cap the length."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)[:limit]


def legal_decks(
    decks: list[MetaDeck], card_store: CardStore, regulation: Regulation
) -> tuple[list[MetaDeck], list[str]]:
    """The decks that pass every legality check, and the first problem of each that doesn't."""
    legal, problems = [], []
    for meta in decks:
        if found := deck_problems(meta.deck, card_store, regulation):
            problems.append(found[0])
        else:
            legal.append(meta)
    return legal, problems


@dataclass
class GauntletDeck:
    rank: int
    opponent: Opponent
    meta: MetaDeck


def choose_gauntlet(
    leaders: dict[str, LeaderStats],
    decks: list[MetaDeck],
    leader_names: dict[str, str],
    size: int,
    playable: PlayableCheck | None,
) -> tuple[list[GauntletDeck], list[str]]:
    """The most played leaders, each with its best-placing legal list.

    Returns the gauntlet and notes on leaders that were skipped. A leader with no public
    list, or whose lists can't be simulated, makes way for the next most played one.
    """
    by_leader: dict[str, list[MetaDeck]] = {}
    for meta in decks:
        by_leader.setdefault(meta.deck.leader_id, []).append(meta)
    order = sorted(leaders, key=lambda leader: (-leaders[leader].entries, leader))
    gauntlet, notes = [], []
    for leader_id in order:
        if len(gauntlet) == size:
            break
        candidates = sorted(
            by_leader.get(leader_id, []),
            key=lambda m: (m.placing or 10**6, -m.players, -m.tournament_date.toordinal()),
        )
        if not candidates:
            notes.append(f"{leader_id}: no public legal list, skipped")
            continue
        for meta in candidates[:CANDIDATES_PER_LEADER]:
            opponent = _opponent(meta, leader_names.get(leader_id, ""))
            problem = playable(opponent) if playable else None
            if problem is None:
                gauntlet.append(GauntletDeck(len(gauntlet) + 1, opponent, meta))
                break
            notes.append(f"{leader_id}: a list can't be simulated ({problem})")
        else:
            notes.append(f"{leader_id}: no list could be simulated, skipped")
    return gauntlet, notes


def _opponent(meta: MetaDeck, leader_name: str) -> Opponent:
    # Opponent names reach prompts (escaped) and the results table, so only our own card
    # name is used, reduced to the characters Opponent allows.
    readable = " ".join(re.sub(r"[^A-Za-z0-9 _-]+", " ", leader_name).split())
    placed = f"placed {meta.placing} of {meta.players}" if meta.placing else "played"
    return Opponent(
        name=f"{meta.deck.leader_id} {readable}".strip()[:40],
        leader_id=meta.deck.leader_id,
        cards=meta.deck.cards,
        description=f"{readable}, {placed} on {meta.tournament_date} (Limitless)",
    )


def save(
    db_path: Path,
    format: Format,
    report: MetaReport,
    legal: list[MetaDeck],
    gauntlet: list[GauntletDeck],
    fetched_on: date,
) -> None:
    """Replace the stored meta for `format` with this fetch."""
    ranks = {id(g.meta): g.rank for g in gauntlet}
    names = {id(g.meta): g.opponent.name for g in gauntlet}
    with closing(get_connection(db_path)) as conn, conn:
        conn.execute("DELETE FROM meta_decks WHERE format = ?", (format.value,))
        conn.execute("DELETE FROM meta_leaders WHERE format = ?", (format.value,))
        conn.executemany(
            "INSERT INTO meta_leaders (format, leader_id, entries, wins, losses, ties, fetched_on)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (format.value, leader, s.entries, s.wins, s.losses, s.ties, fetched_on.isoformat())
                for leader, s in report.leaders.items()
            ],
        )
        conn.executemany(
            """
            INSERT INTO meta_decks (format, leader_id, name, decklist, tournament_id,
                tournament_name, tournament_date, players, placing, wins, losses, ties,
                gauntlet_rank, fetched_on)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    format.value,
                    m.deck.leader_id,
                    names.get(id(m)),
                    m.deck.to_text(),
                    m.tournament_id,
                    m.tournament_name,
                    m.tournament_date.isoformat(),
                    m.players,
                    m.placing,
                    m.record.wins,
                    m.record.losses,
                    m.record.ties,
                    ranks.get(id(m)),
                    fetched_on.isoformat(),
                )
                for m in legal
            ],
        )


@dataclass
class Gauntlet:
    opponents: list[Opponent]
    fetched_on: date


def load_gauntlet(db_path: Path, format: Format) -> Gauntlet | None:
    """The stored gauntlet for `format`, or None if fetch-meta hasn't been run for it."""
    if not db_path.exists():
        return None
    try:
        with closing(get_connection(db_path)) as conn:
            rows = conn.execute(
                "SELECT name, decklist, tournament_date, placing, players, fetched_on "
                "FROM meta_decks WHERE format = ? AND gauntlet_rank IS NOT NULL "
                "ORDER BY gauntlet_rank",
                (format.value,),
            ).fetchall()
    except sqlite3.OperationalError:
        # A database from before meta decks existed has no such table.
        return None
    if not rows:
        return None
    opponents = []
    for row in rows:
        deck = parse_decklist(row["decklist"])
        placed = f"placed {row['placing']} of {row['players']}" if row["placing"] else "played"
        opponents.append(
            Opponent(
                name=row["name"],
                leader_id=deck.leader_id,
                cards=deck.cards,
                description=f"{placed} on {row['tournament_date']} (Limitless)",
            )
        )
    return Gauntlet(opponents, date.fromisoformat(rows[0]["fetched_on"]))


def since_days(days: int, today: date | None = None) -> date:
    return (today or datetime.now(UTC).date()) - timedelta(days=days)
