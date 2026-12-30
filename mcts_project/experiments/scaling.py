"""Simulation-budget scaling of UCT and MCTS-epsilon.

Connect Four (main): score rate and per-move thinking time against Greedy for
both tree policies at matched budgets. The epsilon-greedy baseline uses the
validation-tuned epsilon* so that it is as strong as we can reasonably make it.

Tic-Tac-Toe (sanity check): non-loss rate against the perfect Minimax solver,
using default parameters for both methods, showing convergence towards
perfect play as the budget grows.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from .ablation import DEFAULT_EPSILON, DEFAULT_UCB_C, resolve_tuned_epsilon
from .common import make_game, run_match
from .io_utils import (
    DEFAULT_OUT_DIR,
    configure_console,
    ensure_dirs,
    environment_info,
    load_json,
    save_json,
)

FULL = {
    "c4_budgets": (10, 30, 100, 300, 1000, 2000),
    "c4_games": 40,
    "ttt_budgets": (10, 30, 100, 300, 800),
    "ttt_games": 50,
}
QUICK = {
    "c4_budgets": (30, 300),
    "c4_games": 6,
    "ttt_budgets": (100, 800),
    "ttt_games": 8,
}

C4_BASE_SEED = 20_000
TTT_BASE_SEED = 25_000


def _scaling_record(
    game_name: str,
    agent: str,
    opponent: str,
    simulations: int,
    games: int,
    base_seed: int,
    metrics: dict,
    *,
    ucb_c: float,
    epsilon: float,
) -> dict:
    ms = metrics["a_avg_ms_per_move"]
    return {
        "id": f"{game_name}_{agent}_vs_{opponent}_{simulations}",
        "game": game_name,
        "agent": agent,
        "opponent": opponent,
        "simulations": simulations,
        "games": games,
        "base_seed": base_seed,
        "ucb_c": ucb_c,
        "epsilon": epsilon,
        "simulations_per_second": 1000.0 * simulations / ms if ms > 0 else None,
        "metrics": metrics,
    }


def run_scaling(
    out_dir: str | Path = DEFAULT_OUT_DIR,
    *,
    quick: bool = False,
    tuned_epsilon: float | None = None,
    verbose: bool = True,
) -> dict:
    out_path, _figures = ensure_dirs(out_dir)
    config = QUICK if quick else FULL

    ablation_path = out_path / "ablation.json"
    if tuned_epsilon is None:
        if ablation_path.exists():
            tuned_epsilon = float(load_json(ablation_path)["selected_epsilon"])
            source = "ablation.json"
        else:
            tuned_epsilon, _ = resolve_tuned_epsilon(out_path)
            source = "fallback_default_no_ablation"
    else:
        source = "explicit_argument"

    c4_records: list[dict] = []
    c4_game = make_game("connect_four")
    for simulations in config["c4_budgets"]:
        # Same seed stream at every budget for both methods -> paired within a
        # budget; different budget points reuse the same base seed on purpose.
        for agent, epsilon in (
            ("uct", DEFAULT_EPSILON),
            ("mcts_epsilon", tuned_epsilon),
        ):
            metrics = run_match(
                c4_game,
                agent,
                "greedy",
                games=config["c4_games"],
                simulations=simulations,
                base_seed=C4_BASE_SEED,
                ucb_c=DEFAULT_UCB_C,
                epsilon=epsilon,
            )
            record = _scaling_record(
                "connect_four",
                agent,
                "greedy",
                simulations,
                config["c4_games"],
                C4_BASE_SEED,
                metrics,
                ucb_c=DEFAULT_UCB_C,
                epsilon=epsilon,
            )
            c4_records.append(record)
            if verbose:
                print(
                    f"[scaling] C4 {agent:12s} sims={simulations:4d} "
                    f"W/D/L={metrics['a_wins']:2d}/{metrics['draws']:2d}/{metrics['b_wins']:2d} "
                    f"score={metrics['a_score_rate']:.3f} "
                    f"{metrics['a_avg_ms_per_move']:6.1f} ms/move",
                    flush=True,
                )

    ttt_records: list[dict] = []
    ttt_game = make_game("tic_tac_toe")
    for simulations in config["ttt_budgets"]:
        for agent in ("uct", "mcts_epsilon"):
            metrics = run_match(
                ttt_game,
                agent,
                "minimax",
                games=config["ttt_games"],
                simulations=simulations,
                base_seed=TTT_BASE_SEED,
                ucb_c=DEFAULT_UCB_C,
                epsilon=DEFAULT_EPSILON,
            )
            record = _scaling_record(
                "tic_tac_toe",
                agent,
                "minimax",
                simulations,
                config["ttt_games"],
                TTT_BASE_SEED,
                metrics,
                ucb_c=DEFAULT_UCB_C,
                epsilon=DEFAULT_EPSILON,
            )
            ttt_records.append(record)
            if verbose:
                print(
                    f"[scaling] TTT {agent:12s} sims={simulations:4d} "
                    f"W/D/L={metrics['a_wins']:2d}/{metrics['draws']:2d}/{metrics['b_wins']:2d} "
                    f"{metrics['a_avg_ms_per_move']:6.2f} ms/move",
                    flush=True,
                )

    payload = {
        "meta": environment_info(),
        "description": "Simulation-budget scaling on Connect Four and Tic-Tac-Toe",
        "config": {
            **config,
            "c4_budgets": list(config["c4_budgets"]),
            "ttt_budgets": list(config["ttt_budgets"]),
            "quick": quick,
            "c4_base_seed": C4_BASE_SEED,
            "ttt_base_seed": TTT_BASE_SEED,
            "c4_opponent": "greedy",
            "ttt_opponent": "minimax",
            "default_ucb_c": DEFAULT_UCB_C,
            "default_epsilon": DEFAULT_EPSILON,
            "c4_eg_epsilon": tuned_epsilon,
            "c4_eg_epsilon_source": source,
            "ttt_eg_epsilon": DEFAULT_EPSILON,
            "note": (
                "Connect Four uses validation-tuned epsilon* for MCTS-eps; "
                "Tic-Tac-Toe sanity check uses default epsilon=0.1 for both."
            ),
        },
        "c4_records": c4_records,
        "ttt_records": ttt_records,
    }
    save_json(out_path / "scaling.json", payload)
    return payload


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small smoke-run")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="output directory")
    parser.add_argument(
        "--epsilon",
        type=float,
        default=None,
        help="epsilon for the tuned baseline (default: read ablation.json)",
    )
    args = parser.parse_args()
    run_scaling(args.out, quick=args.quick, tuned_epsilon=args.epsilon)


if __name__ == "__main__":
    main()
