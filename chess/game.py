"""Game state: the board and whose turn it is."""
from chess.board import EMPTY, starting_position
from chess.move import _index, move_piece, parse_command
from chess.rules import IllegalMoveError, check_move

WHITE = "white"
BLACK = "black"


class Game:
    """A game of chess. White moves first; the turn switches after every completed move."""

    def __init__(self):
        self.board = starting_position()
        self.turn = WHITE

    def move(self, command):
        """Make the move and switch the turn.

        Raises MoveError, without changing the board or the turn, if the move is invalid
        or illegal (IllegalMoveError), including when the player to move tries to move
        one of the opponent's pieces.
        """
        source, target = parse_command(command)
        self._check_own_piece(source)
        check_move(self.board, source, target)
        move_piece(self.board, source, target)
        self.turn = BLACK if self.turn == WHITE else WHITE

    def _check_own_piece(self, source):
        """Raise IllegalMoveError if the piece on source belongs to the opponent."""
        row, col = _index(source)
        piece = self.board[row][col]
        if piece == EMPTY:
            return  # handled by check_move
        owner = WHITE if piece.isupper() else BLACK
        if owner != self.turn:
            raise IllegalMoveError(
                f"You cannot move your opponent's piece on {source}: it is {self.turn}'s turn"
            )

    def turn_text(self):
        """Return the line telling whose turn it is, e.g. "White to move"."""
        return f"{self.turn.capitalize()} to move"
