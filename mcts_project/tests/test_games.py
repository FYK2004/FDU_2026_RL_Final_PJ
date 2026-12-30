from __future__ import annotations

import unittest

from mcts_project.games import ConnectFour, TicTacToe
from mcts_project.games.connect_four import _has_four


class TicTacToeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = TicTacToe()

    def test_initial_state(self) -> None:
        state = self.game.initial_state()
        self.assertEqual(self.game.current_player(state), 0)
        self.assertEqual(self.game.legal_actions(state), list(range(9)))
        self.assertFalse(self.game.is_terminal(state))

    def test_transition_and_alternation(self) -> None:
        state = self.game.initial_state()
        state = self.game.next_state(state, 4)
        self.assertEqual(state[0][4], 1)
        self.assertEqual(self.game.current_player(state), 1)
        state = self.game.next_state(state, 0)
        self.assertEqual(state[0][0], 2)
        self.assertEqual(self.game.current_player(state), 0)

    def test_horizontal_win_and_illegal_actions(self) -> None:
        state = self.game.initial_state()
        for action in (0, 3, 1, 4, 2):
            state = self.game.next_state(state, action)
        self.assertTrue(self.game.is_terminal(state))
        self.assertEqual(self.game.winner(state), 0)
        self.assertEqual(self.game.legal_actions(state), [])
        self.assertEqual(self.game.terminal_value(state, 0), 1.0)
        self.assertEqual(self.game.terminal_value(state, 1), -1.0)

    def test_diagonal_win(self) -> None:
        state = self.game.initial_state()
        for action in (0, 1, 4, 2, 8):
            state = self.game.next_state(state, action)
        self.assertEqual(self.game.winner(state), 0)

    def test_occupied_action_rejected(self) -> None:
        state = self.game.initial_state()
        state = self.game.next_state(state, 4)
        with self.assertRaises(ValueError):
            self.game.next_state(state, 4)


class ConnectFourTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = ConnectFour()

    def test_initial_state(self) -> None:
        state = self.game.initial_state()
        self.assertEqual(self.game.current_player(state), 0)
        self.assertEqual(self.game.legal_actions(state), list(range(7)))
        self.assertFalse(self.game.is_terminal(state))

    def test_stone_drops_to_lowest_free_row(self) -> None:
        state = self.game.initial_state()
        state = self.game.next_state(state, 3)
        state = self.game.next_state(state, 3)
        pos0, pos1, player = state
        row0 = 1 << (3 * 7 + 0)
        row1 = 1 << (3 * 7 + 1)
        self.assertTrue(pos0 & row0)
        self.assertTrue(pos1 & row1)
        self.assertEqual(player, 0)

    def test_has_four_in_all_directions(self) -> None:
        def bit(col: int, row: int) -> int:
            return 1 << (col * 7 + row)

        self.assertTrue(_has_four(sum(bit(c, 2) for c in range(4))))  # horizontal
        self.assertTrue(_has_four(sum(bit(6, r) for r in range(4))))  # vertical
        self.assertTrue(_has_four(sum(bit(c, c) for c in range(4))))  # diagonal up
        self.assertTrue(_has_four(sum(bit(c, 3 - c) for c in range(4))))  # diagonal down
        self.assertFalse(_has_four(bit(6, 0) | bit(0, 1) | bit(0, 2) | bit(0, 3)))

    def test_horizontal_win_ends_game(self) -> None:
        state = self.game.initial_state()
        for column in (0, 0, 1, 1, 2, 2, 3):
            state = self.game.next_state(state, column)
        self.assertEqual(self.game.winner(state), 0)
        self.assertTrue(self.game.is_terminal(state))
        self.assertEqual(self.game.legal_actions(state), [])

    def test_diagonal_win(self) -> None:
        # P0 builds (0,0),(1,1),(2,2),(3,3); P1 stones only support those drops.
        state = self.game.initial_state()
        for column in (0, 1, 1, 2, 6, 2, 2, 3, 5, 3, 5, 3, 3):
            state = self.game.next_state(state, column)
        self.assertEqual(self.game.winner(state), 0)
        self.assertTrue(self.game.is_terminal(state))

    def test_full_column_rejected(self) -> None:
        state = self.game.initial_state()
        for _ in range(6):
            state = self.game.next_state(state, 0)
        self.assertNotIn(0, self.game.legal_actions(state))
        with self.assertRaises(ValueError):
            self.game.next_state(state, 0)


if __name__ == "__main__":
    unittest.main()

