"""Shared helpers for agent construction, games, timing, and statistics."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Callable

from ..agents import GreedyAgent, MinimaxAgent, RandomAgent
from ..games import ConnectFour, TicTacToe
from ..games.base import Game
from ..mcts import MCTS

DISPLAY_NAMES = {
    "random": "Random",
    "greedy": "Greedy",
    "mcts_epsilon": "MCTS-ε",
    "uct": "UCT",
    "minimax": "Minimax",
}


def make_game(name: str) -> Game:
    if name in {"tic_tac_toe", "tictactoe", "ttt"}:
        return TicTacToe()
    if name in {"connect_four", "connect4", "c4"}:
        return ConnectFour()
    raise ValueError(f"unknown game: {name}")


def make_agent(
    name: str,
    game: Game,
    *,
    simulations: int,
    seed: int,
    ucb_c: float = math.sqrt(2.0),
    epsilon: float = 0.1,
) -> Any:
    if name == "random":
        return RandomAgent(game, seed=seed)
    if name == "greedy":
        return GreedyAgent(game, seed=seed)
    if name == "minimax":
        if not isinstance(game, TicTacToe):
            raise ValueError("minimax reference is only implemented for Tic-Tac-Toe")
        return MinimaxAgent(game)
    if name == "mcts_epsilon":
        return MCTS(
            game,
            simulations=simulations,
            selection="epsilon_greedy",
            epsilon=epsilon,
            seed=seed,
        )
    if name == "uct":
        return MCTS(
            game,
            simulations=simulations,
            selection="uct",
            c=ucb_c,
            seed=seed,
        )
    raise ValueError(f"unknown agent: {name}")


@dataclass
class GameRecord:
    winner: int | None
    moves_by_player: tuple[int, int]
    seconds_by_player: tuple[float, float]


def play_game(game: Game, agent0: Any, agent1: Any) -> GameRecord:
    """Play one game with agent0 as player 0 and agent1 as player 1."""

    state = game.initial_state()
    moves = [0, 0]
    seconds = [0.0, 0.0]
    agents = (agent0, agent1)
    while not game.is_terminal(state):
        player = game.current_player(state)
        started = time.perf_counter()
        action = agents[player].select_action(state)
        seconds[player] += time.perf_counter() - started
        state = game.next_state(state, action)
        moves[player] += 1
    return GameRecord(
        winner=game.winner(state),
        moves_by_player=(moves[0], moves[1]),
        seconds_by_player=(seconds[0], seconds[1]),
    )


def outcome_score(outcome: str) -> float:
    return {"win": 1.0, "draw": 0.5, "loss": 0.0}[outcome]


def mean_confidence_interval(values: list[float]) -> tuple[float, float, float]:
    """Mean and two-sided normal 95% CI (appropriate for >= 30 games)."""

    n = len(values)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    mean = sum(values) / n
    if n == 1:
        return mean, mean, mean
    variance = sum((value - mean) ** 2 for value in values) / (n - 1)
    half = 1.96 * math.sqrt(variance / n)
    return mean, mean - half, mean + half


def run_match(
    game: Game,
    agent_a: str,
    agent_b: str,
    *,
    games: int,
    simulations: int,
    base_seed: int,
    ucb_c: float = math.sqrt(2.0),
    epsilon: float = 0.1,
) -> dict[str, Any]:
    """Play A vs B, alternating which agent owns player 0."""

    wins = draws = losses = 0
    scores: list[float] = []
    outcomes: list[str] = []
    moves_a = moves_b = 0
    seconds_a = seconds_b = 0.0

    for index in range(games):
        a_is_player0 = index % 2 == 0
        seed_a = base_seed + 2 * index
        seed_b = base_seed + 2 * index + 1
        built_a = make_agent(
            agent_a,
            game,
            simulations=simulations,
            seed=seed_a,
            ucb_c=ucb_c,
            epsilon=epsilon,
        )
        built_b = make_agent(
            agent_b,
            game,
            simulations=simulations,
            seed=seed_b,
            ucb_c=ucb_c,
            epsilon=epsilon,
        )
        if a_is_player0:
            record = play_game(game, built_a, built_b)
        else:
            record = play_game(game, built_b, built_a)

        if record.winner is None:
            outcome = "draw"
            draws += 1
        elif (record.winner == 0) == a_is_player0:
            outcome = "win"
            wins += 1
        else:
            outcome = "loss"
            losses += 1
        scores.append(outcome_score(outcome))
        outcomes.append(outcome)

        if a_is_player0:
            moves_a += record.moves_by_player[0]
            moves_b += record.moves_by_player[1]
            seconds_a += record.seconds_by_player[0]
            seconds_b += record.seconds_by_player[1]
        else:
            moves_a += record.moves_by_player[1]
            moves_b += record.moves_by_player[0]
            seconds_a += record.seconds_by_player[1]
            seconds_b += record.seconds_by_player[0]

    score_mean, ci_low, ci_high = mean_confidence_interval(scores)
    return {
        "games": games,
        "a_wins": wins,
        "draws": draws,
        "b_wins": losses,
        "a_score_rate": score_mean,
        "a_ci95_low": ci_low,
        "a_ci95_high": ci_high,
        "a_scores": scores,
        "a_outcomes": outcomes,
        "a_moves": moves_a,
        "b_moves": moves_b,
        "a_avg_ms_per_move": 1000.0 * seconds_a / moves_a if moves_a else 0.0,
        "b_avg_ms_per_move": 1000.0 * seconds_b / moves_b if moves_b else 0.0,
        "a_seconds": seconds_a,
        "b_seconds": seconds_b,
    }


def paired_difference_summary(
    scores_a: list[float], scores_b: list[float]
) -> dict[str, Any]:
    """Summarise matched per-game score differences ``A - B``.

    Both lists must have the same length and refer to the same game indices
    (which is the case when two matches use the same base seed and game count).
    """

    if len(scores_a) != len(scores_b):
        raise ValueError("paired samples must have the same length")
    differences = [a - b for a, b in zip(scores_a, scores_b)]
    mean, low, high = mean_confidence_interval(differences)
    return {
        "n_pairs": len(differences),
        "mean_diff": mean,
        "ci95_low": low,
        "ci95_high": high,
        "a_better": sum(1 for d in differences if d > 0),
        "ties": sum(1 for d in differences if d == 0),
        "b_better": sum(1 for d in differences if d < 0),
    }


def format_pct(value: float) -> str:
    return f"{100.0 * value:.1f}%"

