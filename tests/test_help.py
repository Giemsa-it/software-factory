import copy
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import chess.play as play_module  # noqa: E402
from chess.board import starting_position  # noqa: E402
from chess.game import BLACK, WHITE, Game  # noqa: E402
from chess.move import parse_command  # noqa: E402
from chess.play import HELP_EXAMPLE, HELP_TEXT, play  # noqa: E402

HELP_INPUTS = ["help", "HELP", "Help", "hElP", " help", "help ", "  HELP  "]


def run_with_snapshots(monkeypatch, inputs):
    """Run play() with the given inputs; record (turn, board) at every prompt."""
    games = []

    class RecordingGame(Game):
        def __init__(self):
            super().__init__()
            games.append(self)

    monkeypatch.setattr(play_module, "Game", RecordingGame)
    remaining = iter(inputs)
    snapshots = []

    def read(prompt):
        game = games[0]
        snapshots.append((game.turn, copy.deepcopy(game.board)))
        return next(remaining)

    play(read=read)
    return snapshots, games[0]


@pytest.mark.parametrize("command", HELP_INPUTS)
def test_help_prints_guide_and_no_error(monkeypatch, capsys, command):
    run_with_snapshots(monkeypatch, [command, "quit"])
    out = capsys.readouterr().out
    assert HELP_TEXT in out
    assert "Invalid move" not in out


@pytest.mark.parametrize("command", HELP_INPUTS)
def test_help_keeps_turn_and_board(monkeypatch, command):
    snapshots, _ = run_with_snapshots(monkeypatch, [command, "quit"])
    (turn_before, board_before), (turn_after, board_after) = snapshots
    assert turn_before == turn_after == WHITE
    assert board_before == board_after == starting_position()


def test_help_keeps_turn_for_black(monkeypatch):
    snapshots, _ = run_with_snapshots(monkeypatch, ["e2 e4", "help", "quit"])
    (_, _), (turn_before, board_before), (turn_after, board_after) = snapshots
    assert turn_before == turn_after == BLACK
    assert board_before == board_after


@pytest.mark.parametrize("command", HELP_INPUTS)
def test_same_player_moves_after_help(monkeypatch, command):
    _, game = run_with_snapshots(monkeypatch, [command, "e2 e4", "quit"])
    assert game.turn == BLACK  # exactly one move (by white) was made
    assert game.board[4][4] == "P"  # e4
    assert game.board[6][4] == "."  # e2 is empty


def test_same_player_asked_again_after_help():
    inputs = iter(["help", "quit"])
    events = []

    def read(prompt):
        events.append("PROMPT")
        return next(inputs)

    play(read=read, write=events.append)
    turn_lines = [events[i - 1] for i, e in enumerate(events) if e == "PROMPT"]
    assert turn_lines[0] == "White to move"
    assert events[events.index(HELP_TEXT) + 1] == "White to move"


def test_help_example_is_valid_move_format():
    assert HELP_EXAMPLE in HELP_TEXT
    assert parse_command(HELP_EXAMPLE) == ("e2", "e4")


def test_help_text_describes_format_in_english():
    text = HELP_TEXT.lower()
    assert "two squares" in text
    assert "space" in text


@pytest.mark.parametrize("word", ["castling", "promotion", "en passant"])
def test_help_text_does_not_mention_special_moves(word):
    assert word not in HELP_TEXT.lower()


def test_help_text_mentions_quit():
    assert "quit" in HELP_TEXT
    assert "stop" in HELP_TEXT.lower()


def test_quit_named_in_guide_stops_game():
    inputs = iter(["help", "quit", "e2 e4"])
    reads = []

    def read(prompt):
        reads.append(prompt)
        return next(inputs)

    play(read=read, write=lambda *args: None)
    assert len(reads) == 2
