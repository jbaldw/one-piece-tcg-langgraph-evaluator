"""A results table on stderr that redraws in place as simulated games finish.

In a terminal it moves the cursor back up and rewrites its own lines (ANSI escape codes).
Anywhere else (a pipe, a file, `docker compose run -T`) those codes would show up as
garbage, so it stays quiet and prints the finished table once at the end.
"""

import sys
import threading
from dataclasses import dataclass
from typing import TextIO

from op_tcg_evaluator.simulate import GameResult

_MOVE_UP_LINES = "\x1b[{}F"
_CLEAR_LINE = "\x1b[2K"


@dataclass
class _Row:
    played: int = 0
    wins: int = 0
    losses: int = 0
    stopped: int = 0


class LiveTable:
    def __init__(self, opponents: list[str], games_per_opponent: int, stream: TextIO = sys.stderr):
        self.games = games_per_opponent
        self.rows = {name: _Row() for name in opponents}
        self.width = max([18, *(len(name) + 2 for name in opponents)])
        self.stream = stream
        self.live = stream.isatty() and _enable_ansi(stream)
        self._lock = threading.Lock()
        self._drawn_lines = 0

    def start(self) -> None:
        if self.live:
            self._draw()

    def update(self, game: GameResult) -> None:
        # Called from one thread per opponent, so drawing is serialized.
        with self._lock:
            row = self.rows[game.opponent]
            row.played += 1
            if game.outcome == "win":
                row.wins += 1
            elif game.outcome == "loss":
                row.losses += 1
            else:
                row.stopped += 1
            if self.live:
                self._draw()

    def finish(self) -> None:
        with self._lock:
            if not self.live:
                self._draw()

    def lines(self) -> list[str]:
        total = _Row()
        out = [
            f"{'opponent':<{self.width}}{'games':>9}{'W':>5}{'L':>5}{'unfinished':>12}{'win %':>7}"
        ]
        for name, row in self.rows.items():
            out.append(self._format(name, row, self.games, self.width))
            for field in ("played", "wins", "losses", "stopped"):
                setattr(total, field, getattr(total, field) + getattr(row, field))
        out.append(self._format("overall", total, self.games * len(self.rows), self.width))
        return out

    @staticmethod
    def _format(name: str, row: _Row, games: int, width: int) -> str:
        finished = row.wins + row.losses
        rate = f"{row.wins / finished:.0%}" if finished else "-"
        return (
            f"{name:<{width}}{f'{row.played}/{games}':>9}{row.wins:>5}{row.losses:>5}"
            f"{row.stopped:>12}{rate:>7}"
        )

    def _draw(self) -> None:
        lines = self.lines()
        text = _MOVE_UP_LINES.format(self._drawn_lines) if self._drawn_lines else ""
        if self.live:
            text += "".join(f"{_CLEAR_LINE}{line}\n" for line in lines)
        else:
            text += "\n".join(lines) + "\n"
        self.stream.write(text)
        self.stream.flush()
        self._drawn_lines = len(lines)


def _enable_ansi(stream: TextIO) -> bool:
    """Windows consoles only act on escape codes once asked to; elsewhere they just work."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        import msvcrt

        kernel32 = ctypes.windll.kernel32
        handle = msvcrt.get_osfhandle(stream.fileno())
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        enable_virtual_terminal_processing = 0x0004
        return bool(
            kernel32.SetConsoleMode(handle, mode.value | enable_virtual_terminal_processing)
        )
    except (AttributeError, OSError, ValueError):
        return False
