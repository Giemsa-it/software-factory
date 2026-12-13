import copy
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.game import BLACK, WHITE, Game  # noqa: E402
from chess.move import MoveError  # noqa: E402
from chess.play import play  # noqa: E402

MOVES = ["e2 e4", "e7 e5", "g1 f3", "b8 c6", "f1 c4"]


def test_new_game_starts_with_white():
    assert Game().turn == WHITE


def test_turn_has_two_values():
    assert {WHITE, BLACK} == {"white", "black"}


@pytest.mark.parametrize("n, expected", [(0, WHITE), (1, BLACK), (2, WHITE), (3, BLACK), (5, BLACK)])
def test_turn_alternates_after_moves(n, expected):
    game = Game()
    for command in MOVES[:n]:
        game.move(command)
    assert game.turn == expected


def test_invalid_move_keeps_turn_and_board():
    game = Game()
    game.move("e2 e4")
    before = copy.deepcopy(game.board)
    with pytest.raises(MoveError):
        game.move("e2e4")
    assert game.turn == BLACK
    assert game.board == before


def test_turn_text():
    game = Game()
    assert game.turn_text() == "White to move"
    game.move("e2 e4")
    assert game.turn_text() == "Black to move"


def test_turn_line_printed_before_each_prompt():
    inputs = iter(["e2 e4", "e7 e5", "quit"])
    events = []

    def read(prompt):
        events.append("PROMPT")
        return next(inputs)

    play(read=read, write=events.append)
    turn_lines = [events[i - 1] for i, e in enumerate(events) if e == "PROMPT"]
    assert turn_lines == ["White to move", "Black to move", "White to move"]


def test_python_m_chess_shows_turns_in_order():
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        input="e2 e4\ne7 e5\n",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    out = result.stdout
    first_white = out.index("White to move")
    black = out.index("Black to move", first_white)
    out.index("White to move", black)
    assert "4 . . . . P . . ." in out
