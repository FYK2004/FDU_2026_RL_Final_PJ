"""MCTS with two selectable tree-policy rules: epsilon-greedy and UCT."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

from ..games.base import Game
from .node import Node


@dataclass(frozen=True)
class MCTSConfig:
    simulations: int = 1000
    selection: str = "uct"  # "uct" or "epsilon_greedy"
    c: float = math.sqrt(2.0)
    epsilon: float = 0.1


@dataclass
class SearchResult:
    action: int
    root: Node
    nodes_created: int
    simulations: int


class MCTS:
    """Monte Carlo Tree Search over a deterministic two-player game.

    Both variants share selection/expansion/simulation/backpropagation and the
    same random-rollout policy. Only the rule used to choose among *expanded*
    children differs:

    * ``selection="epsilon_greedy"``: with probability ``epsilon`` pick a
      random child, otherwise exploit the best empirical mean value. This is
      the basic MCTS baseline in our comparison.
    * ``selection="uct"``: pick by UCB1,
      ``Q + c * sqrt(ln(N_parent) / N_child)``.
    """

    def __init__(
        self,
        game: Game,
        simulations: int = 1000,
        selection: str = "uct",
        c: float = math.sqrt(2.0),
        epsilon: float = 0.1,
        seed: int = 0,
    ) -> None:
        if simulations < 1:
            raise ValueError("simulations must be at least 1")
        if selection not in {"uct", "epsilon_greedy"}:
            raise ValueError(f"unknown selection rule: {selection}")
        if c < 0:
            raise ValueError("exploration constant c must be nonnegative")
        if not 0.0 <= epsilon <= 1.0:
            raise ValueError("epsilon must be in [0, 1]")
        self.game = game
        self.config = MCTSConfig(
            simulations=simulations,
            selection=selection,
            c=c,
            epsilon=epsilon,
        )
        self.rng = random.Random(seed)
        self.nodes_created = 0

    def select_action(self, state: Any) -> int:
        """Run a fresh search from ``state`` and return the chosen action."""

        return self.search(state).action

    def search(self, state: Any) -> SearchResult:
        if self.game.is_terminal(state):
            raise ValueError("cannot search from a terminal state")
        self.nodes_created = 1
        root = Node(state=state, untried_actions=self._shuffled_legal(state))
        for _ in range(self.config.simulations):
            self._iterate(root)
        if not root.children:
            raise RuntimeError("search produced no children")
        best = max(
            root.children,
            key=lambda child: (child.visits, child.mean_value),
        )
        assert best.action is not None
        return SearchResult(
            action=best.action,
            root=root,
            nodes_created=self.nodes_created,
            simulations=self.config.simulations,
        )

    def _shuffled_legal(self, state: Any) -> list[int]:
        actions = list(self.game.legal_actions(state))
        self.rng.shuffle(actions)
        return actions

    def _iterate(self, root: Node) -> None:
        game = self.game
        node = root

        # 1. Selection: follow tree policy through fully expanded nodes.
        while not game.is_terminal(node.state) and not node.untried_actions:
            node = self._select_child(node)

        # 2. Expansion: add one new child if the node is not terminal.
        if not game.is_terminal(node.state) and node.untried_actions:
            action = node.untried_actions.pop()
            mover = game.current_player(node.state)
            child_state = game.next_state(node.state, action)
            child_untried = (
                [] if game.is_terminal(child_state) else self._shuffled_legal(child_state)
            )
            child = Node(
                state=child_state,
                parent=node,
                action=action,
                player_who_moved=mover,
                untried_actions=child_untried,
            )
            node.children.append(child)
            self.nodes_created += 1
            node = child

        # 3. Simulation: random playout to a terminal state.
        assert node.player_who_moved is not None
        value = self._rollout_value(node.state, node.player_who_moved)

        # 4. Backpropagation. Values alternate sign at each level because the
        # mover into a node is the opponent of the mover into its parent.
        current: Node | None = node
        while current is not None:
            current.visits += 1
            if current.player_who_moved is None:
                # Root: no mover, so only its visit count matters.
                break
            current.value_sum += value
            value = -value
            current = current.parent

    def _select_child(self, node: Node) -> Node:
        children = node.children
        if not children:
            raise RuntimeError("select_child called on an unexpanded node")

        if self.config.selection == "epsilon_greedy":
            if self.rng.random() < self.config.epsilon:
                return self.rng.choice(children)
            return max(children, key=lambda child: (child.mean_value, child.visits))

        # UCT / UCB1
        log_parent_visits = math.log(max(1, node.visits))
        best_child = children[0]
        best_score = -math.inf
        for child in children:
            if child.visits == 0:
                score = math.inf
            else:
                exploration = self.config.c * math.sqrt(
                    log_parent_visits / child.visits
                )
                score = child.mean_value + exploration
            if score > best_score:
                best_score = score
                best_child = child
        return best_child

    def _rollout_value(self, state: Any, perspective_player: int) -> float:
        """Random playout; return outcome from ``perspective_player``'s view."""

        game = self.game
        while not game.is_terminal(state):
            actions = game.legal_actions(state)
            state = game.next_state(state, self.rng.choice(actions))
        return game.terminal_value(state, perspective_player)

