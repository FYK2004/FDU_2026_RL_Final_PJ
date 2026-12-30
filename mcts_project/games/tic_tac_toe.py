"""Tic-Tac-Toe on a 3x3 board."""

from __future__ import annotations

from typing import Any

from .base import Game

Board = tuple[int, ...]
TTTState = tuple[Board, int]

_WIN_LINES: tuple[tuple[int, int, int], ...] = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


class TicTacToe(Game):
    """Deterministic Tic-Tac-Toe. Cell values: 0 empty, 1 player 0, 2 player 1."""

    def initial_state(self) -> TTTState:
        return ((0,) * 9, 0)

    def current_player(self, state: TTTState) -> int:
        return state[1]

    def winner(self, state: TTTState) -> int | None:
        board, _player = state
        for a, b, c in _WIN_LINES:
            value = board[a]
            if value != 0 and value == board[b] == board[c]:
                return value - 1
        return None

    def is_terminal(self, state: TTTState) -> bool:
        board, _player = state
        return self.winner(state) is not None or 0 not in board

    def legal_actions(self, state: TTTState) -> list[int]:
        if self.is_terminal(state):
            return []
        board, _player = state
        return [index for index, value in enumerate(board) if value == 0]

    def next_state(self, state: TTTState, action: int) -> TTTState:
        board, player = state
        if board[action] != 0:
            raise ValueError(f"illegal Tic-Tac-Toe action {action}")
        cells = list(board)
        cells[action] = player + 1
        return (tuple(cells), player ^ 1)

    def render(self, state: Any) -> str:
        board, player = state
        symbols = {0: ".", 1: "X", 2: "O"}
        rows = [
            " ".join(symbols[board[3 * r + c]] for c in range(3))
            for r in range(3)
        ]
        return "\n".join(rows) + f"\n(next player: {player})"

