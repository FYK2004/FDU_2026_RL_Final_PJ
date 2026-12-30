"""Validation-seed sensitivity analysis for UCB constant c and epsilon.

Both parameters are tuned/evaluated on the same held-out *validation* seed
block (separate from the test seeds used by the tournament and scaling
experiments). The best epsilon found here is reused as ``epsilon*`` for the
strong MCTS-epsilon baseline in later experiments, so UCT is compared against
a fairly tuned baseline rather than a straw man.
"""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path

from .common import make_game, run_match
from .io_utils import (
    DEFAULT_OUT_DIR,
    configure_console,
    ensure_dirs,
    environment_info,
    save_json,
)

DEFAULT_EPSILON = 0.1
DEFAULT_UCB_C = math.sqrt(2.0)

VALIDATION_BASE_SEED = 30_000

C_VALUES = (0.0, 0.25, 0.5, 1.0, DEFAULT_UCB_C, 2.0, 4.0)
EPSILON_VALUES = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5)


def run_ablation(
    out_dir: str | Path = DEFAULT_OUT_DIR,
    *,
    quick: bool = False,
    verbose: bool = True,
) -> dict:
    out_path, _figures = ensure_dirs(out_dir)
    game = make_game("connect_four")
    simulations = 300 if quick else 1000
    games = 8 if quick else 30

    started_all = time.perf_counter()
    c_sweep: list[dict] = []
    for c in C_VALUES:
        started = time.perf_counter()
        metrics = run_match(
            game,
            "uct",
            "greedy",
            games=games,
            simulations=simulations,
            base_seed=VALIDATION_BASE_SEED,
            ucb_c=c,
        )
        elapsed = time.perf_counter() - started
        c_sweep.append({"c": c, "wall_seconds": elapsed, "metrics": metrics})
        if verbose:
            print(
                f"[ablation] UCT c={c:5.3f}  W/D/L="
                f"{metrics['a_wins']:2d}/{metrics['draws']:2d}/{metrics['b_wins']:2d}  "
                f"score={metrics['a_score_rate']:.3f}  ({elapsed:.1f}s)",
                flush=True,
            )

    epsilon_sweep: list[dict] = []
    for epsilon in EPSILON_VALUES:
        started = time.perf_counter()
        metrics = run_match(
            game,
            "mcts_epsilon",
            "greedy",
            games=games,
            simulations=simulations,
            base_seed=VALIDATION_BASE_SEED,
            epsilon=epsilon,
        )
        elapsed = time.perf_counter() - started
        epsilon_sweep.append(
            {"epsilon": epsilon, "wall_seconds": elapsed, "metrics": metrics}
        )
        if verbose:
            print(
                f"[ablation] MCTS-eps={epsilon:4.2f}  W/D/L="
                f"{metrics['a_wins']:2d}/{metrics['draws']:2d}/{metrics['b_wins']:2d}  "
                f"score={metrics['a_score_rate']:.3f}  ({elapsed:.1f}s)",
                flush=True,
            )

    # Highest validation score wins; exact ties prefer the smaller epsilon.
    best = max(
        epsilon_sweep,
        key=lambda item: (item["metrics"]["a_score_rate"], -item["epsilon"]),
    )
    selected_epsilon = float(best["epsilon"])
    best_c = max(
        c_sweep, key=lambda item: (item["metrics"]["a_score_rate"], -item["c"])
    )

    payload = {
        "meta": environment_info(),
        "description": "Connect Four vs Greedy; validation-seed parameter sweep",
        "config": {
            "game": "connect_four",
            "opponent": "greedy",
            "simulations": simulations,
            "games_per_setting": games,
            "validation_base_seed": VALIDATION_BASE_SEED,
            "quick": quick,
        },
        "default_epsilon": DEFAULT_EPSILON,
        "default_ucb_c": DEFAULT_UCB_C,
        "c_values": list(C_VALUES),
        "epsilon_values": list(EPSILON_VALUES),
        "c_sweep": c_sweep,
        "epsilon_sweep": epsilon_sweep,
        "selected_epsilon": selected_epsilon,
        "selected_epsilon_validation_score": best["metrics"]["a_score_rate"],
        "best_c_observed": float(best_c["c"]),
        "best_c_observed_score": best_c["metrics"]["a_score_rate"],
        "wall_seconds": time.perf_counter() - started_all,
    }
    save_json(out_path / "ablation.json", payload)
    if verbose:
        print(
            f"[ablation] selected epsilon* = {selected_epsilon:.2f} "
            f"(validation score {best['metrics']['a_score_rate']:.3f}); "
            f"best observed c = {best_c['c']:.3f}",
            flush=True,
        )
    return payload


def resolve_tuned_epsilon(out_dir: str | Path = DEFAULT_OUT_DIR) -> tuple[float, float]:
    """Return ``(epsilon, simulations)`` selected by a previous ablation run.

    Falls back to the default epsilon with a warning when no ablation artifact
    exists yet (for example when running one experiment script in isolation).
    """

    path = Path(out_dir) / "ablation.json"
    if not path.exists():
        print(
            f"[warn] {path} not found; using default epsilon={DEFAULT_EPSILON}. "
            "Run ablation.py (or run_all.py) first for the tuned baseline.",
            flush=True,
        )
        return DEFAULT_EPSILON, 0
    from .io_utils import load_json

    data = load_json(path)
    return float(data["selected_epsilon"]), int(data["config"]["simulations"])


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small smoke-run")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="output directory")
    args = parser.parse_args()
    run_ablation(args.out, quick=args.quick)


if __name__ == "__main__":
    main()
