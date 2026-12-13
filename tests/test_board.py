import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.board import render_board, render_board_with_coordinates  # noqa: E402


def lines():
    return render_board().split("\n")


def squares(line):
    return line.split(" ")


def test_board_has_8_lines_of_8_squares():
    rows = lines()
    assert len(rows) == 8
    for row in rows:
        assert len(squares(row)) == 8


def test_rank_8_is_black_back_rank():
    assert squares(lines()[0]) == ["r", "n", "b", "q", "k", "b", "n", "r"]


def test_rank_7_is_black_pawns():
    assert squares(lines()[1]) == ["p"] * 8


def test_ranks_6_to_3_are_empty():
    for row in lines()[2:6]:
        assert squares(row) == ["."] * 8


def test_rank_2_is_white_pawns():
    assert squares(lines()[6]) == ["P"] * 8


def test_rank_1_is_white_back_rank():
    assert squares(lines()[7]) == ["R", "N", "B", "Q", "K", "B", "N", "R"]


def test_queens_on_d1_and_d8():
    rows = lines()
    file_d = "abcdefgh".index("d")
    assert squares(rows[7])[file_d] == "Q"  # d1
    assert squares(rows[0])[file_d] == "q"  # d8


def test_board_has_32_pieces_16_per_side():
    cells = [cell for row in lines() for cell in squares(row)]
    assert sum(cell.isupper() for cell in cells) == 16
    assert sum(cell.islower() for cell in cells) == 16
    assert sum(cell != "." for cell in cells) == 32


def test_python_m_chess_prints_board_and_exits_0():
    result = subprocess.run(
        [sys.executable, "-m", "chess"],
        cwd=REPO_ROOT,
        input="",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert result.stdout.startswith(render_board_with_coordinates() + "\n")
    assert "White to move" in result.stdout
