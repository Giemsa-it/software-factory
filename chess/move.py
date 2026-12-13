"""Parse a move command like "e2 e4" and move a piece. No chess rules are checked."""
import re

from chess.board import EMPTY, FILES

SQUARE = r"[a-h][1-8]"
COMMAND = re.compile(rf"({SQUARE}) ({SQUARE})")


class MoveError(ValueError):
    """Raised when a move command is invalid or cannot be carried out."""


def parse_command(command):
    """Return (source, target) for a command like "e2 e4".

    Each square is a file a-h followed by a rank 1-8, separated by one space.
    Raises MoveError for anything else.
    """
    match = COMMAND.fullmatch(command)
    if not match:
        raise MoveError(f"Invalid move {command!r}: write two squares like 'e2 e4'")
    return match.group(1), match.group(2)


def _index(square):
    """Return (row, col) in a board stored from rank 8 (row 0) to rank 1 (row 7)."""
    return 8 - int(square[1]), FILES.index(square[0])


def move_piece(board, source, target):
    """Move the piece on source to target, replacing any piece there.

    Raises MoveError, without changing the board, if source is empty.
    """
    src_row, src_col = _index(source)
    dst_row, dst_col = _index(target)
    piece = board[src_row][src_col]
    if piece == EMPTY:
        raise MoveError(f"No piece on {source}")
    board[src_row][src_col] = EMPTY
    board[dst_row][dst_col] = piece


def apply_command(board, command):
    """Parse command and move the piece on board. Raises MoveError if invalid."""
    source, target = parse_command(command)
    move_piece(board, source, target)
