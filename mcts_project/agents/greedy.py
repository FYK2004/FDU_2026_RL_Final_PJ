"""One-ply heuristic baseline: win now, block now, prefer central columns."""

from __future__ import annotations

import random
from typing import Any

from ..games.base import Game


class GreedyAgent:
    """A deterministic-ish tactical baseline with random tie breaking.

    Priority:
    1. take an immediate winning move;
    2. otherwise avoid a move after which the opponent can win immediately;
    3. otherwise prefer actions near the middle of the action range.
    """

    def __init__(self, game: Game, seed: int = 0) -> None:
        self.game = game
        self.rng = random.Random(seed)

    def select_action(self, state: Any) -> int:
        game = self.game
        actions = game.legal_actions(state)
        player = game.current_player(state)

        # 1. Immediate win.
        winning: list[int] = []
        for action in actions:
            nxt = game.next_state(state, action)
            if game.winner(nxt) == player:
                winning.append(action)
        if winning:
            return self.rng.choice(winning)

        # 2. Avoid moves that allow an immediate opponent win.
        safe: list[int] = []
        for action in actions:
            nxt = game.next_state(state, action)
            opponent_can_win = False
            for reply in game.legal_actions(nxt):
                after_reply = game.next_state(nxt, reply)
                if game.winner(after_reply) == (player ^ 1):
                    opponent_can_win = True
                    break
            if not opponent_can_win:
                safe.append(action)
        candidates = safe if safe else actions

        # 3. Prefer the centre. For both games actions are ordered spatially.
        width = getattr(game, "width", max(candidates) + 1)
        centre_score = {
            action: -abs(action - (width - 1) / 2.0) for action in candidates
        }
        best_score = max(centre_score.values())
        best = [action for action in candidates if centre_score[action] == best_score]
        return self.rng.choice(best)

