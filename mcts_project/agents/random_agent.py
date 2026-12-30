"""Uniform random baseline."""

from __future__ import annotations

import random
from typing import Any

from ..games.base import Game


class RandomAgent:
    def __init__(self, game: Game, seed: int = 0) -> None:
        self.game = game
        self.rng = random.Random(seed)

    def select_action(self, state: Any) -> int:
        return self.rng.choice(self.game.legal_actions(state))

