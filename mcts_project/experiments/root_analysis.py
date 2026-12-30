"""Mechanism probe: how each tree policy allocates visits at the root.

On an empty Connect Four board we run many independent searches with the same
simulation budget and record the average root-child visit distribution and how
often each column is finally chosen.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from ..games import ConnectFour
from ..mcts import MCTS
from .io_utils import (
    DEFAULT_OUT_DIR,
    configure_console,
    ensure_dirs,
    environment_info,
    load_json,
    save_json,
)

DEFAULT_UCB_C = math.sqrt(2.0)
DEFAULT_EPSILON = 0.1

FULL = {"simulations": 1000, "search_seeds": 30}
QUICK = {"simulations": 300, "search_seeds": 8}


def run_root_analysis(
    out_dir: str | Path = DEFAULT_OUT_DIR,
    *,
    quick: bool = False,
    tuned_epsilon: float | None = None,
    verbose: bool = True,
) -> dict:
    out_path, _figures = ensure_dirs(out_dir)
    config = QUICK if quick else FULL
    game = ConnectFour()
    state = game.initial_state()
    width = game.width

    ablation_path = out_path / "ablation.json"
    if tuned_epsilon is None:
        if ablation_path.exists():
            tuned_epsilon = float(load_json(ablation_path)["selected_epsilon"])
        else:
            tuned_epsilon = DEFAULT_EPSILON

    variants = [
        {
            "id": "uct",
            "label": f"UCT (c=sqrt(2))",
            "selection": "uct",
            "c": DEFAULT_UCB_C,
            "epsilon": None,
        },
        {
            "id": "eg_default",
            "label": "MCTS-eps (eps=0.10)",
            "selection": "epsilon_greedy",
            "c": DEFAULT_UCB_C,
            "epsilon": DEFAULT_EPSILON,
        },
        {
            "id": "eg_tuned",
            "label": f"MCTS-eps* (eps={tuned_epsilon:.2f})",
            "selection": "epsilon_greedy",
            "c": DEFAULT_UCB_C,
            "epsilon": tuned_epsilon,
        },
    ]

    results = []
    for variant in variants:
        total_visits = [0] * width
        chosen = [0] * width
        total_nodes = 0
        for seed in range(config["search_seeds"]):
            agent = MCTS(
                game,
                simulations=config["simulations"],
                selection=variant["selection"],
                c=variant["c"],
                epsilon=(
                    variant["epsilon"]
                    if variant["epsilon"] is not None
                    else DEFAULT_EPSILON
                ),
                seed=seed,
            )
            search = agent.search(state)
            for child in search.root.children:
                total_visits[child.action] += child.visits
            chosen[search.action] += 1
            total_nodes += search.nodes_created
        n = config["search_seeds"]
        grand_total = sum(total_visits)
        mean_visits = [v / n for v in total_visits]
        share = [v / grand_total for v in total_visits]
        results.append(
            {
                **{k: variant[k] for k in ("id", "label", "selection", "c", "epsilon")},
                "mean_visits_per_seed": mean_visits,
                "visit_share": share,
                "chosen_counts": chosen,
                "center_choice_rate": chosen[3] / n,
                "mean_nodes_created": total_nodes / n,
            }
        )
        if verbose:
            print(
                f"[root] {variant['id']:10s} share="
                + " ".join(f"{s:.3f}" for s in share)
                + f"  center chosen {chosen[3]}/{n}",
                flush=True,
            )

    payload = {
        "meta": environment_info(),
        "description": "Average root visit distribution on the empty Connect Four board",
        "config": {
            "game": "connect_four",
            "simulations": config["simulations"],
            "search_seeds": config["search_seeds"],
            "quick": quick,
            "tuned_epsilon": tuned_epsilon,
        },
        "actions": list(range(width)),
        "variants": results,
    }
    save_json(out_path / "root_analysis.json", payload)
    return payload


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small smoke-run")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="output directory")
    parser.add_argument("--epsilon", type=float, default=None)
    args = parser.parse_args()
    run_root_analysis(args.out, quick=args.quick, tuned_epsilon=args.epsilon)


if __name__ == "__main__":
    main()
