from __future__ import annotations

import unittest

from mcts_project.experiments.common import (
    make_game,
    paired_difference_summary,
    run_match,
)


class ExperimentHelperTests(unittest.TestCase):
    def test_run_match_records_per_game_scores_and_outcomes(self) -> None:
        game = make_game("tic_tac_toe")
        result = run_match(
            game,
            "greedy",
            "random",
            games=8,
            simulations=1,
            base_seed=7,
        )
        self.assertEqual(result["games"], 8)
        self.assertEqual(len(result["a_scores"]), 8)
        self.assertEqual(len(result["a_outcomes"]), 8)
        self.assertEqual(
            result["a_wins"] + result["draws"] + result["b_wins"], 8
        )
        mapping = {"win": 1.0, "draw": 0.5, "loss": 0.0}
        self.assertEqual(
            result["a_scores"],
            [mapping[outcome] for outcome in result["a_outcomes"]],
        )
        self.assertAlmostEqual(
            result["a_score_rate"], sum(result["a_scores"]) / 8
        )
        self.assertLessEqual(result["a_ci95_low"], result["a_score_rate"])
        self.assertGreaterEqual(result["a_ci95_high"], result["a_score_rate"])

    def test_paired_difference_summary(self) -> None:
        summary = paired_difference_summary(
            [1.0, 0.5, 0.0, 1.0], [0.5, 0.5, 0.5, 0.0]
        )
        self.assertEqual(summary["n_pairs"], 4)
        self.assertAlmostEqual(summary["mean_diff"], 0.25)
        self.assertEqual(summary["a_better"], 2)
        self.assertEqual(summary["ties"], 1)
        self.assertEqual(summary["b_better"], 1)
        with self.assertRaises(ValueError):
            paired_difference_summary([1.0], [1.0, 0.0])


if __name__ == "__main__":
    unittest.main()
