"""Search-tree node."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Node:
    """A node in the search tree.

    ``value_sum`` and ``visits`` store the empirical outcome from the
    perspective of the player who moved from the parent into this node.
    Therefore a parent can use each child's mean value directly when choosing
    among its children. The root has no mover and only keeps a visit count.
    """

    state: Any
    parent: Node | None = None
    action: int | None = None
    player_who_moved: int | None = None
    untried_actions: list[int] = field(default_factory=list)
    children: list[Node] = field(default_factory=list)
    visits: int = 0
    value_sum: float = 0.0

    @property
    def mean_value(self) -> float:
        return self.value_sum / self.visits if self.visits else 0.0

