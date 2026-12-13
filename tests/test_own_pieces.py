import copy
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.game import BLACK, WHITE, Game  # noqa: E402
from chess.move import MoveError  # noqa: E402
from chess.rules import IllegalMoveError  # noqa: E402


def test_white_moves_white_piece():  # AC 1
    game = Game()
    game.move("e2 e4")
    assert game.turn == BLACK


def test_black_moves_black_piece():  # AC 2
    game = Game()
    game.move("e2 e4")
    game.move("e7 e5")
    assert game.turn == WHITE


def test_white_cannot_move_black_piece():  # AC 3
    game = Game()
    before = copy.deepcopy(game.board)
    with pytest.raises(IllegalMoveError, match="opponent's piece"):
        game.move("e7 e5")
    assert game.board == before
    assert game.turn == WHITE


def test_black_cannot_move_white_piece():  # AC 4
    game = Game()
    game.move("e2 e4")
    before = copy.deepcopy(game.board)
    with pytest.raises(IllegalMoveError, match="opponent's piece"):
        game.move("d2 d4")
    assert game.board == before
    assert game.turn == BLACK


def test_cannot_move_opponent_non_pawn():
    game = Game()
    with pytest.raises(MoveError, match="opponent's piece"):
        game.move("g8 f6")
    assert game.turn == WHITE


def test_valid_move_after_rejected_attempt():  # AC 5
    game = Game()
    with pytest.raises(MoveError):
        game.move("e7 e5")
    game.move("e2 e4")
    assert game.turn == BLACK
    with pytest.raises(MoveError):
        game.move("e4 e5")
    game.move("e7 e5")
    assert game.turn == WHITE


def test_python_m_chess_shows_error_for_opponent_piece():
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        input="e7 e5\n",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "You cannot move your opponent's piece on e7" in result.stdout
    assert "Black to move" not in result.stdout
