"""Interactive play in the terminal: type moves like "e2 e4". Run with `python -m chess.play`."""
from chess.board import FILES, starting_position
from chess.move import MoveError, apply_command


def render(board):
    """Return board with ranks 8-1 on the left and files a-h below it."""
    ranked = [f"{8 - i} {' '.join(row)}" for i, row in enumerate(board)]
    return "\n".join(ranked + ["  " + " ".join(FILES)])


def play(read=input, write=print):
    """Read moves until 'quit' or end of input, printing the board after each move."""
    board = starting_position()
    write(render(board))
    while True:
        try:
            command = read("Move (e.g. e2 e4, 'quit' to stop): ")
        except EOFError:
            return
        if command == "quit":
            return
        try:
            apply_command(board, command)
        except MoveError as error:
            write(str(error))
            continue
        write(render(board))


if __name__ == "__main__":
    play()
