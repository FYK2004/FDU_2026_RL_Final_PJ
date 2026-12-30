"""Build a Markdown table appendix from the saved experiment JSON artifacts."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

from .common import paired_difference_summary
from .io_utils import DEFAULT_OUT_DIR, configure_console, ensure_dirs, load_json


def _ci_text(metrics: dict[str, Any]) -> str:
    low = max(0.0, min(1.0, metrics["a_ci95_low"]))
    high = max(0.0, min(1.0, metrics["a_ci95_high"]))
    return f"[{100 * low:.1f}%, {100 * high:.1f}%]"


def _wdl(metrics: dict[str, Any]) -> str:
    return f"{metrics['a_wins']} / {metrics['draws']} / {metrics['b_wins']}"


def _score(metrics: dict[str, Any]) -> str:
    return f"{100 * metrics['a_score_rate']:.1f}%"


def _tournament_section(tournament: dict) -> list[str]:
    lines = ["## A. Tournament records (raw numbers)", ""]
    records = tournament["records"]
    config = tournament["config"]
    lines.append(
        f"Test seed base {config['test_base_seed']}; tuned baseline "
        f"epsilon* = {config['tuned_epsilon']:.2f} (selected on the disjoint "
        "validation seeds). W / D / L are from agent A's perspective."
    )
    lines.append("")
    header = "| id | A vs B | sims | games | W / D / L | A score | 95% CI | A ms/move |"
    lines.append(header)
    lines.append("|---|---|---:|---:|---|---:|---|---:|")
    for rec in records:
        m = rec["metrics"]
        lines.append(
            f"| `{rec['id']}` | {rec['agent_a']} vs {rec['agent_b']} | "
            f"{rec['simulations']} | {rec['games']} | {_wdl(m)} | {_score(m)} | "
            f"{_ci_text(m)} | {m['a_avg_ms_per_move']:.2f} |"
        )
    lines.append("")

    # Paired comparisons against the same opponent.
    lines.append("### Paired score differences on identical test seeds")
    lines.append("")
    lines.append(
        "Differences use per-game scores (UCT minus baseline) matched by game index. "
        "Positive means UCT scored more in that paired game."
    )
    lines.append("")
    lines.append("| budget | comparison | mean diff | 95% CI of diff | UCT better / tied / baseline better |")
    lines.append("|---:|---|---:|---|---|")
    by_id = {r["id"]: r for r in records}
    for budget in config["budgets"]:
        uct = by_id.get(f"c4_uct_vs_greedy_{budget}")
        for tag, label in (
            ("default", "UCT vs MCTS-eps default"),
            ("tuned", "UCT vs MCTS-eps tuned"),
        ):
            base = by_id.get(f"c4_eg_{tag}_vs_greedy_{budget}")
            if not uct or not base:
                continue
            summary = paired_difference_summary(
                uct["metrics"]["a_scores"], base["metrics"]["a_scores"]
            )
            lines.append(
                f"| {budget} | {label} | {summary['mean_diff']:+.3f} | "
                f"[{summary['ci95_low']:+.3f}, {summary['ci95_high']:+.3f}] | "
                f"{summary['a_better']} / {summary['ties']} / {summary['b_better']} |"
            )
    lines.append("")
    return lines


def _scaling_section(scaling: dict) -> list[str]:
    config = scaling["config"]
    lines = ["## B. Simulation-budget scaling", ""]
    lines.append(
        f"Connect Four vs Greedy: {config['c4_games']} games per point, base seed "
        f"{config['c4_base_seed']}, MCTS-eps uses epsilon* = {config['c4_eg_epsilon']:.2f}. "
        "Timing is sequential CPU time of agent A."
    )
    lines.append("")
    lines.append("| method | sims | games | W / D / L | score | 95% CI | ms/move | sims/s |")
    lines.append("|---|---:|---:|---|---:|---|---:|---:|")
    for rec in scaling["c4_records"]:
        m = rec["metrics"]
        method = "UCT" if rec["agent"] == "uct" else f"MCTS-eps ({rec['epsilon']:.2f})"
        rate = rec["simulations_per_second"]
        rate_text = f"{rate:,.0f}" if rate else "-"
        lines.append(
            f"| {method} | {rec['simulations']} | {rec['games']} | {_wdl(m)} | "
            f"{_score(m)} | {_ci_text(m)} | {m['a_avg_ms_per_move']:.1f} | {rate_text} |"
        )
    lines.append("")

    # Paired UCT - EG differences along the curve.
    c4 = {
        (rec["agent"], rec["simulations"]): rec for rec in scaling["c4_records"]
    }
    budgets = sorted({rec["simulations"] for rec in scaling["c4_records"]})
    lines.append("### Paired difference along the budget curve (UCT minus MCTS-eps*)")
    lines.append("")
    lines.append("| sims | mean diff | 95% CI of diff | UCT better / tied / baseline better |")
    lines.append("|---:|---:|---|---|")
    for budget in budgets:
        uct = c4.get(("uct", budget))
        eg = c4.get(("mcts_epsilon", budget))
        if not uct or not eg:
            continue
        summary = paired_difference_summary(
            uct["metrics"]["a_scores"], eg["metrics"]["a_scores"]
        )
        lines.append(
            f"| {budget} | {summary['mean_diff']:+.3f} | "
            f"[{summary['ci95_low']:+.3f}, {summary['ci95_high']:+.3f}] | "
            f"{summary['a_better']} / {summary['ties']} / {summary['b_better']} |"
        )
    lines.append("")

    lines.append(
        f"Tic-Tac-Toe vs perfect Minimax: {config['ttt_games']} games per point, "
        f"default epsilon={config['ttt_eg_epsilon']:.2f} for both sanity-check methods."
    )
    lines.append("")
    lines.append("| method | sims | games | W / D / L | non-loss rate | ms/move |")
    lines.append("|---|---:|---:|---|---:|---:|")
    for rec in scaling["ttt_records"]:
        m = rec["metrics"]
        method = "UCT" if rec["agent"] == "uct" else "MCTS-eps (0.10)"
        non_loss = (m["a_wins"] + m["draws"]) / m["games"]
        lines.append(
            f"| {method} | {rec['simulations']} | {rec['games']} | {_wdl(m)} | "
            f"{100 * non_loss:.1f}% | {m['a_avg_ms_per_move']:.2f} |"
        )
    lines.append("")
    return lines


def _ablation_section(ablation: dict) -> list[str]:
    config = ablation["config"]
    lines = ["## C. Validation-seed parameter sensitivity", ""]
    lines.append(
        f"Connect Four vs Greedy, {config['simulations']} simulations, "
        f"{config['games_per_setting']} games per setting, validation base seed "
        f"{config['validation_base_seed']}. Selected epsilon* = {ablation['selected_epsilon']:.2f}."
    )
    lines.append("")
    lines.append("| UCT c | W / D / L | score | 95% CI |")
    lines.append("|---:|---|---:|---|")
    for rec in ablation["c_sweep"]:
        m = rec["metrics"]
        lines.append(f"| {rec['c']:.3f} | {_wdl(m)} | {_score(m)} | {_ci_text(m)} |")
    lines.append("")
    lines.append("| MCTS-eps epsilon | W / D / L | score | 95% CI |")
    lines.append("|---:|---|---:|---|")
    for rec in ablation["epsilon_sweep"]:
        m = rec["metrics"]
        marker = " (selected)" if rec["epsilon"] == ablation["selected_epsilon"] else ""
        lines.append(
            f"| {rec['epsilon']:.2f}{marker} | {_wdl(m)} | {_score(m)} | {_ci_text(m)} |"
        )
    lines.append("")
    return lines


def _root_section(root: dict) -> list[str]:
    config = root["config"]
    lines = ["## D. Root visit allocation (empty Connect Four board)", ""]
    lines.append(
        f"{config['simulations']} simulations per search, averaged over "
        f"{config['search_seeds']} independent search seeds."
    )
    lines.append("")
    lines.append("| policy | col0 | col1 | col2 | col3 (center) | col4 | col5 | col6 | center chosen | mean nodes |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for variant in root["variants"]:
        shares = " | ".join(f"{100 * s:.1f}%" for s in variant["visit_share"])
        center = variant["chosen_counts"][3]
        lines.append(
            f"| {variant['label']} | {shares} | {center}/{config['search_seeds']} "
            f"| {variant['mean_nodes_created']:.1f} |"
        )
    lines.append("")
    return lines


def generate_tables(out_dir: str | Path = DEFAULT_OUT_DIR) -> Path:
    out_path, _ = ensure_dirs(out_dir)
    lines = ["# MCTS experiment tables (auto-generated from JSON)", ""]
    if (out_path / "tournament.json").exists():
        lines += _tournament_section(load_json(out_path / "tournament.json"))
    if (out_path / "scaling.json").exists():
        lines += _scaling_section(load_json(out_path / "scaling.json"))
    if (out_path / "ablation.json").exists():
        lines += _ablation_section(load_json(out_path / "ablation.json"))
    if (out_path / "root_analysis.json").exists():
        lines += _root_section(load_json(out_path / "root_analysis.json"))
    target = out_path / "tables.md"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="results directory")
    args = parser.parse_args()
    print(f"[tables] wrote {generate_tables(args.out)}")


if __name__ == "__main__":
    main()
