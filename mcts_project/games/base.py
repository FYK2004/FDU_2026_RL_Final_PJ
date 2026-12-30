"""Minimal interface for deterministic, two-player, zero-sum games."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Game(ABC):
    """A deterministic alternating-turn two-player game.

    Players are numbered 0 and 1. A state must contain enough information to
    determine whose turn it is, so ``current_player`` is well defined even for
    terminal states produced by the last move.
    """

    @abstractmethod
    def initial_state(self) -> Any:
        """Return the empty initial state."""

    @abstractmethod
    def legal_actions(self, state: Any) -> list[int]:
        """Return legal actions for the player to move; empty if terminal."""

    @abstractmethod
    def next_state(self, state: Any, action: int) -> Any:
        """Return the state after the current player takes ``action``."""

    @abstractmethod
    def is_terminal(self, state: Any) -> bool:
        """Whether the game has ended or no move remains."""

    @abstractmethod
    def current_player(self, state: Any) -> int:
        """Return 0 or 1 for the player who is to move."""

    @abstractmethod
    def winner(self, state: Any) -> int | None:
        """Return 0 or 1 if that player has won, otherwise None."""

    @abstractmethod
    def render(self, state: Any) -> str:
        """Return a human-readable board string."""

    def terminal_value(self, state: Any, player: int) -> float:
        """Outcome of a terminal state from ``player``'s point of view."""

        winner = self.winner(state)
        if winner is None:
            return 0.0
        return 1.0 if winner == player else -1.0

