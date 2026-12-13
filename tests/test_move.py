import copy
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.board import render_board_with_coordinates, starting_position  # noqa: E402
from chess.move import MoveError, apply_command, move_piece, parse_command  # noqa: E402
from chess.play import play, render  # noqa: E402


def at(board, square):
    return board[8 - int(square[1])]["abcdefgh".index(square[0])]


# Parser

def test_parse_e2_e4():
    assert parse_command("e2 e4") == ("e2", "e4")


def test_parse_corner_squares():
    assert parse_command("a1 h8") == ("a1", "h8")


@pytest.mark.parametrize(
    "command",
    ["e9 e4", "z2 e4", "e2", "e2e4", "", "e2-e4", "Nf3", "e0 e4", "e2 i4",
     "E2 E4", " e2 e4", "e2  e4", "e2 e4 "],
)
def test_parse_rejects_invalid(command):
    with pytest.raises(MoveError):
        parse_command(command)


# Moving

def test_e2_e4_moves_pawn():
    board = starting_position()
    apply_command(board, "e2 e4")
    assert at(board, "e4") == "P"
    assert at(board, "e2") == "."


def test_only_source_and_target_change():
    board = starting_position()
    before = copy.deepcopy(board)
    apply_command(board, "g1 f3")
    changed = [(r, c) for r in range(8) for c in range(8) if board[r][c] != before[r][c]]
    assert len(changed) == 2
    assert at(board, "f3") == "N" and at(board, "g1") == "."


def test_no_rule_check_e2_e5():
    board = starting_position()
    apply_command(board, "e2 e5")
    assert at(board, "e5") == "P"
    assert at(board, "e2") == "."


def test_empty_source_leaves_board_unchanged():
    board = starting_position()
    before = copy.deepcopy(board)
    with pytest.raises(MoveError):
        apply_command(board, "e4 e5")
    assert board == before


@pytest.mark.parametrize("command", ["e9 e4", "z2 e4", "e2", "e2e4", ""])
def test_invalid_command_leaves_board_unchanged(command):
    board = starting_position()
    before = copy.deepcopy(board)
    with pytest.raises(MoveError):
        apply_command(board, command)
    assert board == before


def test_move_onto_occupied_square_replaces_piece():
    board = starting_position()
    apply_command(board, "d1 d7")
    assert at(board, "d7") == "Q"
    assert at(board, "d1") == "."
    assert sum(cell != "." for row in board for cell in row) == 31


def test_same_square_leaves_board_unchanged():
    board = starting_position()
    before = copy.deepcopy(board)
    move_piece(board, "e2", "e2")
    assert board == before


# Interactive play

def test_render_starting_position_matches_existing_render():
    assert render(starting_position()) == render_board_with_coordinates()


def test_play_moves_and_reports_errors():
    inputs = iter(["e2 e4", "e2e4", "quit"])
    output = []
    play(read=lambda prompt: next(inputs), write=output.append)
    board = starting_position()
    assert output[0] == render(board)
    assert output[1] == "White to move"
    apply_command(board, "e2 e4")
    assert output[2] == render(board)
    assert output[3] == "Black to move"
    assert "Invalid move" in output[4]
    assert output[5] == "Black to move"
    assert len(output) == 6


def test_python_m_chess_play_stops_at_end_of_input():
    result = subprocess.run(
        [sys.executable, "-m", "chess.play"],
        cwd=REPO_ROOT,
        input="e2 e4\n",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert "4 . . . . P . . ." in result.stdout
    assert "2 P P P P . P P P" in result.stdout
