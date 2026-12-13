"""Text rendering of a chess board in its starting position."""

BACK_RANK = ["R", "N", "B", "Q", "K", "B", "N", "R"]
EMPTY = "."


def starting_position():
    """Return the starting position as 8 rows, from rank 8 (top) to rank 1 (bottom)."""
    return [
        [piece.lower() for piece in BACK_RANK],
        ["p"] * 8,
        [EMPTY] * 8,
        [EMPTY] * 8,
        [EMPTY] * 8,
        [EMPTY] * 8,
        ["P"] * 8,
        list(BACK_RANK),
    ]


def render_board(board=None):
    """Return the board as text: 8 lines, squares separated by spaces, white at the bottom.

    Draws the starting position when no board is given.
    """
    if board is None:
        board = starting_position()
    return "\n".join(" ".join(row) for row in board)


FILES = "abcdefgh"


def render_board_with_coordinates(board=None):
    """Return the board with ranks 8-1 on the left and files a-h below it.

    Draws the starting position when no board is given.
    """
    rows = render_board(board).split("\n")
    ranked = [f"{8 - i} {row}" for i, row in enumerate(rows)]
    files = "  " + " ".join(FILES)
    return "\n".join(ranked + [files])
