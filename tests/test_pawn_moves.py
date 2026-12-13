import copy
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.board import EMPTY, FILES  # noqa: E402
from chess.game import Game  # noqa: E402
from chess.move import MoveError, move_piece  # noqa: E402
from chess.rules import IllegalMoveError, check_move  # noqa: E402


def empty_board():
    return [[EMPTY] * 8 for _ in range(8)]


def setup(pieces):
    """Return a board with only the given pieces, e.g. {"e2": "P", "d5": "p"}."""
    board = empty_board()
    for square, piece in pieces.items():
        board[8 - int(square[1])][FILES.index(square[0])] = piece
    return board


def at(board, square):
    return board[8 - int(square[1])][FILES.index(square[0])]


def move(board, source, target):
    """Check the move against the rules, then make it (as Game.move does)."""
    check_move(board, source, target)
    move_piece(board, source, target)


def assert_legal(pieces, source, target):
    board = setup(pieces)
    pawn = at(board, source)
    move(board, source, target)
    assert at(board, target) == pawn
    assert at(board, source) == EMPTY
    expected = dict(pieces)
    del expected[source]
    expected[target] = pawn
    assert board == setup(expected)


def assert_rejected(pieces, source, target):
    board = setup(pieces)
    before = copy.deepcopy(board)
    with pytest.raises(IllegalMoveError):
        move(board, source, target)
    assert board == before


# Legal moves (AC 1-4, 9, 10)

def test_white_one_forward():  # AC 1
    assert_legal({"e2": "P"}, "e2", "e3")


def test_black_one_forward():  # AC 2
    assert_legal({"e7": "p"}, "e7", "e6")


def test_white_two_forward_from_start():  # AC 3
    assert_legal({"e2": "P"}, "e2", "e4")


def test_black_two_forward_from_start():  # AC 4
    assert_legal({"e7": "p"}, "e7", "e5")


@pytest.mark.parametrize("target", ["d5", "f5"])
def test_white_captures_diagonally(target):  # AC 9
    assert_legal({"e4": "P", target: "n"}, "e4", target)


@pytest.mark.parametrize("target", ["d4", "f4"])
def test_black_captures_diagonally(target):  # AC 10
    assert_legal({"e5": "p", target: "B"}, "e5", target)


# Rejected moves (AC 5-8, 11-17)

def test_two_forward_not_from_start():  # AC 5
    assert_rejected({"e3": "P"}, "e3", "e5")


@pytest.mark.parametrize("blocker", ["P", "p"])
def test_two_forward_blocked_on_e3(blocker):  # AC 6
    assert_rejected({"e2": "P", "e3": blocker}, "e2", "e4")


@pytest.mark.parametrize("blocker", ["P", "p"])
def test_two_forward_blocked_on_e4(blocker):  # AC 7
    assert_rejected({"e2": "P", "e4": blocker}, "e2", "e4")


@pytest.mark.parametrize("blocker", ["P", "p"])
def test_one_forward_blocked(blocker):  # AC 8
    assert_rejected({"e2": "P", "e3": blocker}, "e2", "e3")


def test_black_two_forward_blocked():
    assert_rejected({"e7": "p", "e6": "P"}, "e7", "e5")


def test_diagonal_to_empty_square():  # AC 11
    assert_rejected({"e4": "P"}, "e4", "d5")


def test_diagonal_onto_own_piece():  # AC 12
    assert_rejected({"e4": "P", "d5": "N"}, "e4", "d5")


def test_black_diagonal_onto_own_piece():
    assert_rejected({"e5": "p", "d4": "n"}, "e5", "d4")


@pytest.mark.parametrize(
    "pieces, source, target",
    [({"e4": "P"}, "e4", "e3"), ({"e5": "p"}, "e5", "e6"),
     ({"e4": "P", "d3": "p"}, "e4", "d3")],
)
def test_backwards(pieces, source, target):  # AC 13
    assert_rejected(pieces, source, target)


@pytest.mark.parametrize("pieces", [{"e4": "P"}, {"e4": "P", "d4": "p"}])
def test_sideways(pieces):  # AC 14
    assert_rejected(pieces, "e4", "d4")


def test_more_than_two_forward():  # AC 15
    assert_rejected({"e2": "P"}, "e2", "e5")


def test_diagonal_more_than_one():  # AC 16
    assert_rejected({"e2": "P", "g4": "p"}, "e2", "g4")


def test_same_square_rejected():
    assert_rejected({"e2": "P"}, "e2", "e2")


def test_rejected_move_leaves_full_board_unchanged():  # AC 17
    game = Game()
    before = copy.deepcopy(game.board)
    with pytest.raises(IllegalMoveError):
        game.move("e2 e5")
    assert game.board == before


def test_rejection_is_visible_as_move_error():  # AC 18
    assert issubclass(IllegalMoveError, MoveError)
    game = Game()
    with pytest.raises(MoveError):
        game.move("e2 e5")
    assert game.turn == "white"


# Integration with the game

def test_game_allows_legal_pawn_moves():
    game = Game()
    for command in ["e2 e4", "d7 d5", "e4 d5"]:
        game.move(command)
    assert at(game.board, "d5") == "P"
    assert sum(cell != EMPTY for row in game.board for cell in row) == 31


def test_non_pawn_moves_not_checked():
    game = Game()
    game.move("g1 f3")
    assert at(game.board, "f3") == "N"


def test_python_m_chess_rejects_illegal_pawn_move():
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        input="e2 e5\n",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "Illegal pawn move e2 e5" in result.stdout
    assert "Black to move" not in result.stdout
