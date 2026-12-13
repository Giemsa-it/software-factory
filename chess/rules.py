"""Chess rules. So far only pawn moves are checked (no en passant or promotion)."""
from chess.board import EMPTY, FILES
from chess.move import MoveError, _index


class IllegalMoveError(MoveError):
    """Raised when a move breaks the rules of chess."""


def _piece(board, square):
    row, col = _index(square)
    return board[row][col]


def _is_white(piece):
    return piece.isupper()


def check_pawn_move(board, source, target):
    """Raise IllegalMoveError if moving the pawn on source to target is not allowed.

    A pawn may move one square forward to an empty square, two squares forward from
    its starting rank if both squares are empty, or one square diagonally forward to
    capture an opponent's piece. White moves towards rank 8, black towards rank 1.
    """
    pawn = _piece(board, source)
    white = _is_white(pawn)
    direction = 1 if white else -1
    start_rank = 2 if white else 7
    rank_step = int(target[1]) - int(source[1])
    file_step = FILES.index(target[0]) - FILES.index(source[0])
    captured = _piece(board, target)

    if file_step == 0 and rank_step == direction and captured == EMPTY:
        return
    if file_step == 0 and rank_step == 2 * direction and int(source[1]) == start_rank:
        between = f"{source[0]}{int(source[1]) + direction}"
        if _piece(board, between) == EMPTY and captured == EMPTY:
            return
    if abs(file_step) == 1 and rank_step == direction and captured != EMPTY:
        if _is_white(captured) != white:
            return
    raise IllegalMoveError(f"Illegal pawn move {source} {target}")


def check_move(board, source, target):
    """Raise MoveError if the move is not allowed. Only pawn moves are checked so far."""
    piece = _piece(board, source)
    if piece == EMPTY:
        raise MoveError(f"No piece on {source}")
    if piece.upper() == "P":
        check_pawn_move(board, source, target)
