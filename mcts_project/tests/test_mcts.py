from __future__ import annotations

import math
import unittest

from mcts_project.agents import GreedyAgent, MinimaxAgent, RandomAgent
from mcts_project.games import ConnectFour, TicTacToe
from mcts_project.mcts import MCTS


def play_match(game, make_a, make_b, games: int) -> tuple[int, int, int]:
    """Return wins, draws, losses for agent A, alternating who moves first."""

    wins = draws = losses = 0
    for index in range(games):
        a_is_player0 = index % 2 == 0
        agent_a = make_a(index)
        agent_b = make_b(index)
        state = game.initial_state()
        while not game.is_terminal(state):
            player = game.current_player(state)
            a_to_move = (player == 0) == a_is_player0
            action = (
                agent_a.select_action(state)
                if a_to_move
                else agent_b.select_action(state)
            )
            state = game.next_state(state, action)
        winner = game.winner(state)
        if winner is None:
            draws += 1
        elif (winner == 0) == a_is_player0:
            wins += 1
        else:
            losses += 1
    return wins, draws, losses


class MCTSTests(unittest.TestCase):
    def test_visit_count_and_legal_action(self) -> None:
        game = TicTacToe()
        state = game.initial_state()
        for selection in ("uct", "epsilon_greedy"):
            search = MCTS(game, simulations=120, selection=selection, seed=3)
            result = search.search(state)
            self.assertIn(result.action, game.legal_actions(state))
            self.assertEqual(result.root.visits, 120)
            self.assertEqual(result.simulations, 120)
            self.assertLessEqual(result.nodes_created, 121)
            self.assertEqual(
                sum(child.visits for child in result.root.children), 120
            )
            for child in result.root.children:
                self.assertIn(child.action, game.legal_actions(state))
                self.assertGreaterEqual(child.mean_value, -1.0)
                self.assertLessEqual(child.mean_value, 1.0)

    def test_same_seed_is_reproducible(self) -> None:
        game = TicTacToe()
        state = game.initial_state()
        a = MCTS(game, simulations=100, selection="uct", seed=11).select_action(state)
        b = MCTS(game, simulations=100, selection="uct", seed=11).select_action(state)
        self.assertEqual(a, b)

    def test_takes_immediate_win(self) -> None:
        game = TicTacToe()
        state = game.initial_state()
        # X: 0,1; O: 3,4 -> X to move can win at 2.
        for action in (0, 3, 1, 4):
            state = game.next_state(state, action)
        action = MCTS(game, simulations=200, selection="uct", seed=0).select_action(state)
        self.assertEqual(action, 2)

    def test_invalid_configuration(self) -> None:
        game = TicTacToe()
        with self.assertRaises(ValueError):
            MCTS(game, simulations=0)
        with self.assertRaises(ValueError):
            MCTS(game, selection="unknown")
        with self.assertRaises(ValueError):
            MCTS(game, c=-1.0)

    def test_uct_strong_against_random_and_does_not_lose_to_minimax(self) -> None:
        game = TicTacToe()
        wins, draws, losses = play_match(
            game,
            lambda i: MCTS(game, simulations=200, selection="uct", seed=i),
            lambda i: RandomAgent(game, seed=i),
            games=12,
        )
        self.assertGreaterEqual(wins, 8)
        self.assertEqual(losses, 0)

        wins, draws, losses = play_match(
            game,
            lambda i: MCTS(game, simulations=800, selection="uct", seed=i),
            lambda i: MinimaxAgent(game),
            games=6,
        )
        self.assertEqual(wins, 0)
        self.assertEqual(losses, 0)
        self.assertEqual(draws, 6)

    def test_epsilon_greedy_mode_runs_on_connect_four(self) -> None:
        game = ConnectFour()
        state = game.initial_state()
        action = MCTS(
            game,
            simulations=80,
            selection="epsilon_greedy",
            epsilon=0.1,
            seed=1,
        ).select_action(state)
        self.assertIn(action, game.legal_actions(state))

    def test_greedy_takes_immediate_win(self) -> None:
        game = TicTacToe()
        state = game.initial_state()
        for action in (0, 3, 1, 4):
            state = game.next_state(state, action)
        action = GreedyAgent(game, seed=0).select_action(state)
        self.assertEqual(action, 2)

    def test_default_uct_c_is_sqrt_two(self) -> None:
        self.assertAlmostEqual(MCTS(TicTacToe()).config.c, math.sqrt(2.0))


if __name__ == "__main__":
    unittest.main()

