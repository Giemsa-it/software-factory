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


def render_board():
    """Return the board as text: 8 lines, squares separated by spaces, white at the bottom."""
    return "\n".join(" ".join(row) for row in starting_position())
