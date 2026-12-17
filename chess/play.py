"""Interactive play in the terminal: type moves like "e2 e4". Run with `python -m chess`."""
from chess.board import render_board_with_coordinates
from chess.game import Game
from chess.move import MoveError

HELP_EXAMPLE = "e2 e4"
QUIT_COMMAND = "quit"
HELP_TEXT = (
    "How to write a move: type two squares separated by one space,\n"
    "first the square to move from, then the square to move to.\n"
    "A square is a file a-h followed by a rank 1-8.\n"
    f"Example: {HELP_EXAMPLE} moves the piece on e2 to e4.\n"
    f"Type {QUIT_COMMAND} to stop the game."
)


def is_help(command):
    """Return True if command is 'help', ignoring letter case and surrounding whitespace."""
    return command.strip().lower() == "help"


def render(board):
    """Return board with ranks 8-1 on the left and files a-h below it."""
    return render_board_with_coordinates(board)


def play(read=input, write=print):
    """Read moves until 'quit' or end of input, printing the board after each move.

    Before each move prompt, prints whose turn it is.
    """
    game = Game()
    write(render(game.board))
    while True:
        write(game.turn_text())
        try:
            command = read("Move (e.g. e2 e4, 'quit' to stop): ")
        except EOFError:
            return
        if command == QUIT_COMMAND:
            return
        if is_help(command):
            write(HELP_TEXT)
            continue
        try:
            game.move(command)
        except MoveError as error:
            write(str(error))
            continue
        write(render(game.board))


if __name__ == "__main__":
    play()
