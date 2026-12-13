import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chess.board import render_board, render_board_with_coordinates  # noqa: E402


def lines():
    return render_board_with_coordinates().split("\n")


def test_has_8_board_lines_plus_file_line():
    assert len(lines()) == 9


def test_board_lines_start_with_ranks_8_to_1():
    for i, line in enumerate(lines()[:8]):
        assert line.split(" ")[0] == str(8 - i)


def test_last_line_contains_files_a_to_h_in_order():
    assert lines()[-1].split() == list("abcdefgh")


def test_each_file_letter_is_under_its_column():
    rows = lines()
    letters = rows[-1]
    plain = render_board().split("\n")
    for board_line, plain_line in zip(rows[:8], plain):
        squares_part = board_line[2:]
        assert squares_part == plain_line  # squares unchanged, nothing covered
        for col, letter in enumerate("abcdefgh"):
            index = letters.index(letter)
            assert board_line[index] == plain_line.split(" ")[col]


def test_white_rooks_on_a1_and_h1():
    rows = lines()
    rank1, letters = rows[7], rows[-1]
    assert rank1[letters.index("a")] == "R"
    assert rank1[letters.index("h")] == "R"
