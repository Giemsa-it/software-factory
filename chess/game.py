"""Game state: the board and whose turn it is."""
from chess.board import starting_position
from chess.move import move_piece, parse_command
from chess.rules import check_move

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
        or illegal (IllegalMoveError).
        """
        source, target = parse_command(command)
        check_move(self.board, source, target)
        move_piece(self.board, source, target)
        self.turn = BLACK if self.turn == WHITE else WHITE

    def turn_text(self):
        """Return the line telling whose turn it is, e.g. "White to move"."""
        return f"{self.turn.capitalize()} to move"
