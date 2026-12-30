"""Correctness checks and the main UCT vs MCTS-epsilon tournament.

Games:
* Tic-Tac-Toe: sanity checks against Random and the perfect Minimax solver.
* Connect Four: anchored matches against Random and Greedy, plus direct
  UCT-vs-MCTS-epsilon matches at matched simulation budgets.

Player 0 alternates between the two agents across games, and all methods are
evaluated on the same test seed block. The MCTS-epsilon baseline is reported
both with the standard default epsilon=0.1 and with epsilon* selected on the
separate validation block by ``ablation.py``.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from .ablation import DEFAULT_EPSILON, DEFAULT_UCB_C
from .common import make_game, run_match
from .io_utils import (
    DEFAULT_OUT_DIR,
    configure_console,
    ensure_dirs,
    environment_info,
    load_json,
    save_json,
)

TEST_BASE_SEED = 10_000

FULL = {
    "ttt_random_games": 100,
    "ttt_minimax_games": 50,
    "c4_games": 60,
    "h2h_games": 40,
    "random_games": 30,
    "anchor_games": 100,
    "budgets": (300, 1000),
}
QUICK = {
    "ttt_random_games": 12,
    "ttt_minimax_games": 6,
    "c4_games": 8,
    "h2h_games": 6,
    "random_games": 6,
    "anchor_games": 20,
    "budgets": (300,),
}


def _record(
    match_id: str,
    label: str,
    game_name: str,
    agent_a: str,
    agent_b: str,
    *,
    simulations: int,
    games: int,
    base_seed: int,
    metrics: dict,
    ucb_c: float | None = None,
    epsilon: float | None = None,
    note: str = "",
) -> dict:
    return {
        "id": match_id,
        "label": label,
        "game": game_name,
        "agent_a": agent_a,
        "agent_b": agent_b,
        "simulations": simulations,
        "games": games,
        "base_seed": base_seed,
        "ucb_c": ucb_c,
        "epsilon": epsilon,
        "note": note,
        "metrics": metrics,
    }


def _run_and_record(
    records: list[dict],
    match_id: str,
    label: str,
    game_name: str,
    agent_a: str,
    agent_b: str,
    *,
    simulations: int,
    games: int,
    base_seed: int,
    ucb_c: float = DEFAULT_UCB_C,
    epsilon: float = DEFAULT_EPSILON,
    note: str = "",
    verbose: bool = True,
) -> dict:
    game = make_game(game_name)
    metrics = run_match(
        game,
        agent_a,
        agent_b,
        games=games,
        simulations=simulations,
        base_seed=base_seed,
        ucb_c=ucb_c,
        epsilon=epsilon,
    )
    record = _record(
        match_id,
        label,
        game_name,
        agent_a,
        agent_b,
        simulations=simulations,
        games=games,
        base_seed=base_seed,
        metrics=metrics,
        ucb_c=ucb_c,
        epsilon=epsilon,
        note=note,
    )
    records.append(record)
    if verbose:
        print(
            f"[tournament] {match_id:34s} W/D/L="
            f"{metrics['a_wins']:3d}/{metrics['draws']:2d}/{metrics['b_wins']:3d} "
            f"score={metrics['a_score_rate']:.3f} "
            f"CI=[{max(0.0, metrics['a_ci95_low']):.3f},"
            f"{min(1.0, metrics['a_ci95_high']):.3f}] "
            f"{metrics['a_avg_ms_per_move']:.1f} ms/move",
            flush=True,
        )
    return record


def run_tournament(
    out_dir: str | Path = DEFAULT_OUT_DIR,
    *,
    quick: bool = False,
    tuned_epsilon: float | None = None,
    verbose: bool = True,
) -> dict:
    out_path, _figures = ensure_dirs(out_dir)
    config = QUICK if quick else FULL
    records: list[dict] = []

    ablation_path = out_path / "ablation.json"
    if tuned_epsilon is None:
        if ablation_path.exists():
            tuned_epsilon = float(load_json(ablation_path)["selected_epsilon"])
            source = "ablation.json"
        else:
            tuned_epsilon = DEFAULT_EPSILON
            source = "fallback_default_no_ablation"
    else:
        source = "explicit_argument"

    # ---------------- Tic-Tac-Toe correctness checks ----------------
    _run_and_record(
        records,
        "ttt_uct_vs_random_200",
        "Tic-Tac-Toe: UCT(200) vs Random",
        "tic_tac_toe",
        "uct",
        "random",
        simulations=200,
        games=config["ttt_random_games"],
        base_seed=TEST_BASE_SEED + 30_000,
        ucb_c=DEFAULT_UCB_C,
    )
    _run_and_record(
        records,
        "ttt_uct_vs_minimax_800",
        "Tic-Tac-Toe: UCT(800) vs Minimax",
        "tic_tac_toe",
        "uct",
        "minimax",
        simulations=800,
        games=config["ttt_minimax_games"],
        base_seed=TEST_BASE_SEED + 31_000,
        ucb_c=DEFAULT_UCB_C,
    )
    _run_and_record(
        records,
        "ttt_eg_default_vs_minimax_800",
        "Tic-Tac-Toe: MCTS-eps(0.1, 800) vs Minimax",
        "tic_tac_toe",
        "mcts_epsilon",
        "minimax",
        simulations=800,
        games=config["ttt_minimax_games"],
        base_seed=TEST_BASE_SEED + 31_000,
        epsilon=DEFAULT_EPSILON,
    )

    # ---------------- Connect Four anchors ----------------
    _run_and_record(
        records,
        "c4_greedy_vs_random",
        "Connect Four: Greedy vs Random (anchor)",
        "connect_four",
        "greedy",
        "random",
        simulations=1,  # ignored by both agents
        games=config["anchor_games"],
        base_seed=TEST_BASE_SEED + 1_000,
    )
    _run_and_record(
        records,
        "c4_uct_vs_random_300",
        "Connect Four: UCT(300) vs Random",
        "connect_four",
        "uct",
        "random",
        simulations=300,
        games=config["random_games"],
        base_seed=TEST_BASE_SEED + 2_000,
        ucb_c=DEFAULT_UCB_C,
    )
    _run_and_record(
        records,
        "c4_eg_tuned_vs_random_300",
        f"Connect Four: MCTS-eps*(eps={tuned_epsilon:.2f}, 300) vs Random",
        "connect_four",
        "mcts_epsilon",
        "random",
        simulations=300,
        games=config["random_games"],
        base_seed=TEST_BASE_SEED + 2_000,
        epsilon=tuned_epsilon,
    )

    # ---------------- Main matches against Greedy ----------------
    for simulations in config["budgets"]:
        base_seed = TEST_BASE_SEED + simulations
        _run_and_record(
            records,
            f"c4_uct_vs_greedy_{simulations}",
            f"Connect Four: UCT({simulations}) vs Greedy",
            "connect_four",
            "uct",
            "greedy",
            simulations=simulations,
            games=config["c4_games"],
            base_seed=base_seed,
            ucb_c=DEFAULT_UCB_C,
        )
        default_record = _run_and_record(
            records,
            f"c4_eg_default_vs_greedy_{simulations}",
            f"Connect Four: MCTS-eps(0.10, {simulations}) vs Greedy",
            "connect_four",
            "mcts_epsilon",
            "greedy",
            simulations=simulations,
            games=config["c4_games"],
            base_seed=base_seed,
            epsilon=DEFAULT_EPSILON,
        )
        if abs(tuned_epsilon - DEFAULT_EPSILON) < 1e-12:
            tuned_metrics = default_record["metrics"]
            note = "same configuration as default epsilon; result reused"
        else:
            tuned_metrics = run_match(
                make_game("connect_four"),
                "mcts_epsilon",
                "greedy",
                games=config["c4_games"],
                simulations=simulations,
                base_seed=base_seed,
                epsilon=tuned_epsilon,
            )
            note = ""
        tuned_record = _record(
            f"c4_eg_tuned_vs_greedy_{simulations}",
            f"Connect Four: MCTS-eps*(eps={tuned_epsilon:.2f}, {simulations}) vs Greedy",
            "connect_four",
            "mcts_epsilon",
            "greedy",
            simulations=simulations,
            games=config["c4_games"],
            base_seed=base_seed,
            metrics=tuned_metrics,
            epsilon=tuned_epsilon,
            note=note,
        )
        records.append(tuned_record)
        if verbose:
            print(
                f"[tournament] {tuned_record['id']:34s} W/D/L="
                f"{tuned_metrics['a_wins']:3d}/{tuned_metrics['draws']:2d}/"
                f"{tuned_metrics['b_wins']:3d} score={tuned_metrics['a_score_rate']:.3f} "
                f"CI=[{max(0.0, tuned_metrics['a_ci95_low']):.3f},"
                f"{min(1.0, tuned_metrics['a_ci95_high']):.3f}] "
                f"{tuned_metrics['a_avg_ms_per_move']:.1f} ms/move",
                flush=True,
            )

    # ---------------- Direct head-to-head ----------------
    for simulations in config["budgets"]:
        _run_and_record(
            records,
            f"c4_uct_vs_eg_tuned_{simulations}",
            f"Connect Four: UCT({simulations}) vs MCTS-eps*(eps={tuned_epsilon:.2f})",
            "connect_four",
            "uct",
            "mcts_epsilon",
            simulations=simulations,
            games=config["h2h_games"],
            base_seed=TEST_BASE_SEED + simulations + 5_000,
            ucb_c=DEFAULT_UCB_C,
            epsilon=tuned_epsilon,
        )

    payload = {
        "meta": environment_info(),
        "description": "Tic-Tac-Toe checks and Connect Four main tournament",
        "config": {
            **config,
            "budgets": list(config["budgets"]),
            "quick": quick,
            "test_base_seed": TEST_BASE_SEED,
            "default_epsilon": DEFAULT_EPSILON,
            "default_ucb_c": DEFAULT_UCB_C,
            "tuned_epsilon": tuned_epsilon,
            "tuned_epsilon_source": source,
            "note": "score = win 1, draw 0.5, loss 0; this is MCTS-eps(0.1) unless marked tuned/eps*",
        },
        "records": records,
    }
    save_json(out_path / "tournament.json", payload)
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
    run_tournament(args.out, quick=args.quick, tuned_epsilon=args.epsilon)


if __name__ == "__main__":
    main()
