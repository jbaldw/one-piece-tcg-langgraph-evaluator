"""The results table drawn while games run."""

import io

from op_tcg_evaluator.live_table import LiveTable
from op_tcg_evaluator.simulate import GameResult


def _game(opponent: str, outcome: str) -> GameResult:
    return GameResult(
        type="game", opponent=opponent, game=1, outcome=outcome, went_first=True, turns=9
    )


def test_counts_and_win_rate_leave_out_unfinished_games():
    table = LiveTable(["red-aggro", "blue-control"], 4, io.StringIO())
    for outcome in ("win", "win", "loss", "stopped"):
        table.update(_game("red-aggro", outcome))
    red, blue, overall = table.lines()[1:]
    assert red.split() == ["red-aggro", "4/4", "2", "1", "1", "67%"]
    assert blue.split() == ["blue-control", "0/4", "0", "0", "0", "-"]
    assert overall.split() == ["overall", "4/8", "2", "1", "1", "67%"]


def test_outside_a_terminal_only_the_final_table_is_printed():
    stream = io.StringIO()
    table = LiveTable(["red-aggro"], 2, stream)
    table.start()
    table.update(_game("red-aggro", "win"))
    assert stream.getvalue() == ""
    table.finish()
    assert "\x1b" not in stream.getvalue()
    assert "red-aggro" in stream.getvalue() and "1/2" in stream.getvalue()


def test_in_a_terminal_the_table_redraws_over_itself():
    stream = io.StringIO()
    table = LiveTable(["red-aggro"], 2, stream)
    table.live = True
    table.start()
    table.update(_game("red-aggro", "win"))
    output = stream.getvalue()
    # Header, one opponent, and overall: the second draw moves up those 3 lines first.
    assert output.count("\x1b[3F") == 1
    assert output.endswith("100%\n")
