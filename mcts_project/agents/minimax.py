"""Perfect minimax solver for Tic-Tac-Toe (used as a strength reference)."""

from __future__ import annotations

from typing import Any

from ..games.base import Game


class MinimaxAgent:
    def __init__(self, game: Game) -> None:
        self.game = game
        self._memo: dict[Any, float] = {}

    def select_action(self, state: Any) -> int:
        game = self.game
        actions = game.legal_actions(state)
        best_action = actions[0]
        best_value = -2.0
        for action in actions:
            value = -self._value(game.next_state(state, action))
            if value > best_value:
                best_value = value
                best_action = action
        return best_action

    def _value(self, state: Any) -> float:
        if state in self._memo:
            return self._memo[state]
        game = self.game
        if game.is_terminal(state):
            value = game.terminal_value(state, game.current_player(state))
            self._memo[state] = value
            return value
        best = -2.0
        for action in game.legal_actions(state):
            value = -self._value(game.next_state(state, action))
            if value > best:
                best = value
                if best == 1.0:
                    break
        self._memo[state] = best
        return best

