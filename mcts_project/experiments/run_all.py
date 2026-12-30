"""One-command pipeline: ablation -> tournament -> scaling -> root probe -> figures."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from .ablation import run_ablation
from .io_utils import DEFAULT_OUT_DIR, configure_console, ensure_dirs, save_json
from .plots import generate_all_plots
from .root_analysis import run_root_analysis
from .scaling import run_scaling
from .tables import generate_tables
from .tournament import run_tournament


def _find_record(records: list[dict], record_id: str) -> dict | None:
    for record in records:
        if record["id"] == record_id:
            return record
    return None


def run_all(out_dir: str | Path, *, quick: bool = False) -> dict:
    out_path, _ = ensure_dirs(out_dir)
    started = time.perf_counter()
    print("=" * 78)
    print(f"MCTS experiment pipeline  (mode={'quick' if quick else 'full'})")
    print(f"output directory: {out_path}")
    print("=" * 78, flush=True)

    timings: dict[str, float] = {}

    print("\n--- Stage 1/4: validation-seed parameter sweep ---", flush=True)
    t0 = time.perf_counter()
    ablation = run_ablation(out_path, quick=quick)
    timings["ablation"] = time.perf_counter() - t0
    tuned_epsilon = float(ablation["selected_epsilon"])

    print("\n--- Stage 2/4: correctness checks and main tournament ---", flush=True)
    t0 = time.perf_counter()
    tournament = run_tournament(out_path, quick=quick, tuned_epsilon=tuned_epsilon)
    timings["tournament"] = time.perf_counter() - t0

    print("\n--- Stage 3/4: simulation-budget scaling ---", flush=True)
    t0 = time.perf_counter()
    scaling = run_scaling(out_path, quick=quick, tuned_epsilon=tuned_epsilon)
    timings["scaling"] = time.perf_counter() - t0

    print("\n--- Stage 4/4: root visit mechanism probe ---", flush=True)
    t0 = time.perf_counter()
    root = run_root_analysis(out_path, quick=quick, tuned_epsilon=tuned_epsilon)
    timings["root_analysis"] = time.perf_counter() - t0

    print("\n--- Generating figures and tables ---", flush=True)
    t0 = time.perf_counter()
    figures = generate_all_plots(out_path)
    tables_path = generate_tables(out_path)
    timings["outputs"] = time.perf_counter() - t0
    timings["total"] = time.perf_counter() - started

    budgets = sorted(tournament["config"]["budgets"])
    max_budget = budgets[-1]
    records = tournament["records"]
    summary: dict = {
        "mode": "quick" if quick else "full",
        "out_dir": str(out_path),
        "timings_seconds": timings,
        "selected_epsilon": tuned_epsilon,
        "figures": [str(p) for p in figures],
        "tables": str(tables_path),
    }
    if not quick:
        headline_ids = [
            "ttt_uct_vs_minimax_800",
            "ttt_eg_default_vs_minimax_800",
            f"c4_uct_vs_greedy_{max_budget}",
            f"c4_eg_default_vs_greedy_{max_budget}",
            f"c4_eg_tuned_vs_greedy_{max_budget}",
            f"c4_uct_vs_eg_tuned_{max_budget}",
        ]
        headline = {}
        for match_id in headline_ids:
            record = _find_record(records, match_id)
            if record:
                m = record["metrics"]
                headline[match_id] = {
                    "wins": m["a_wins"],
                    "draws": m["draws"],
                    "losses": m["b_wins"],
                    "score_rate": m["a_score_rate"],
                    "ms_per_move": m["a_avg_ms_per_move"],
                }
        summary["headline"] = headline
    save_json(out_path / "run_summary.json", summary)

    print("\n" + "=" * 78)
    print(f"All done in {timings['total']:.1f}s  (ablation {timings['ablation']:.1f}s, "
          f"tournament {timings['tournament']:.1f}s, scaling {timings['scaling']:.1f}s, "
          f"root {timings['root_analysis']:.1f}s)")
    print(f"selected epsilon* = {tuned_epsilon:.2f}")
    for key in (
        "ttt_uct_vs_minimax_800",
        "ttt_eg_default_vs_minimax_800",
        f"c4_uct_vs_greedy_{max_budget}",
        f"c4_eg_default_vs_greedy_{max_budget}",
        f"c4_eg_tuned_vs_greedy_{max_budget}",
        f"c4_uct_vs_eg_tuned_{max_budget}",
    ):
        record = _find_record(records, key)
        if record:
            m = record["metrics"]
            print(
                f"  {key:32s} W/D/L={m['a_wins']:3d}/{m['draws']:2d}/{m['b_wins']:3d} "
                f"score={m['a_score_rate']:.3f}"
            )
    print(f"tables: {tables_path}")
    print(f"figures: {out_path / 'figures'}")
    print("=" * 78)
    return summary


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="tiny smoke run (default output: mcts_project/results_quick)",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="output directory (default: mcts_project/results; quick: mcts_project/results_quick)",
    )
    args = parser.parse_args()
    if args.out is not None:
        out_dir = Path(args.out)
    elif args.quick:
        out_dir = DEFAULT_OUT_DIR.parent / "results_quick"
    else:
        out_dir = DEFAULT_OUT_DIR
    run_all(out_dir, quick=args.quick)


if __name__ == "__main__":
    main()
