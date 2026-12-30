"""Generate all report figures from saved experiment JSON artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .common import mean_confidence_interval  # noqa: E402
from .io_utils import (  # noqa: E402
    DEFAULT_OUT_DIR,
    configure_console,
    ensure_dirs,
    load_json,
)

COLORS = {
    "uct": "#1f5fa8",
    "eg_default": "#f0a35e",
    "eg_tuned": "#c05621",
    "neutral": "#6b7280",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 170,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
            "font.size": 10.5,
            "axes.titlesize": 12,
            "axes.labelsize": 11,
            "axes.titleweight": "bold",
            "legend.frameon": False,
        }
    )


def _ci_errors(metrics: dict[str, Any]) -> tuple[float, float]:
    mean = metrics["a_score_rate"]
    low = max(0.0, min(1.0, metrics["a_ci95_low"]))
    high = max(0.0, min(1.0, metrics["a_ci95_high"]))
    return max(0.0, mean - low), max(0.0, high - mean)


def _nonloss_ci(metrics: dict[str, Any]) -> tuple[float, float, float]:
    values = [1.0 if outcome in {"win", "draw"} else 0.0 for outcome in metrics["a_outcomes"]]
    return mean_confidence_interval(values)


def plot_main_tournament(tournament: dict, figures_dir: Path) -> Path:
    _style()
    records = {record["id"]: record for record in tournament["records"]}
    config = tournament["config"]
    budgets = sorted(
        int(record["simulations"])
        for record in tournament["records"]
        if record["id"].startswith("c4_uct_vs_greedy_")
    )
    eps_default = config["default_epsilon"]
    eps_tuned = config["tuned_epsilon"]

    fig, (ax_left, ax_right) = plt.subplots(
        1, 2, figsize=(12.2, 4.7), gridspec_kw={"width_ratios": [1.55, 1.0]}
    )
    x = np.arange(len(budgets))
    width = 0.25
    series = [
        (
            "uct",
            r"UCT ($c=\sqrt{2}$)",
            [records[f"c4_uct_vs_greedy_{b}"]["metrics"] for b in budgets],
            COLORS["uct"],
            -width,
        ),
        (
            "default",
            rf"MCTS-$\epsilon$ ($\epsilon={eps_default:.2f}$)",
            [records[f"c4_eg_default_vs_greedy_{b}"]["metrics"] for b in budgets],
            COLORS["eg_default"],
            0.0,
        ),
        (
            "tuned",
            rf"MCTS-$\epsilon^\ast$ ($\epsilon={eps_tuned:.2f}$)",
            [records[f"c4_eg_tuned_vs_greedy_{b}"]["metrics"] for b in budgets],
            COLORS["eg_tuned"],
            width,
        ),
    ]
    for _name, label, metrics_list, color, offset in series:
        means = [m["a_score_rate"] for m in metrics_list]
        errors = np.array([_ci_errors(m) for m in metrics_list]).T
        bars = ax_left.bar(
            x + offset,
            means,
            width=width,
            color=color,
            label=label,
            edgecolor="white",
            linewidth=0.6,
            yerr=errors,
            capsize=4,
            error_kw={"elinewidth": 1.3, "ecolor": "#333333"},
        )
        for bar, mean, mean_error in zip(bars, means, errors[1]):
            ax_left.text(
                bar.get_x() + bar.get_width() / 2,
                min(1.24, mean + mean_error + 0.022),
                f"{mean:.2f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )
    ax_left.axhline(
        0.5,
        color=COLORS["neutral"],
        linestyle=":",
        linewidth=1.1,
        label="even (0.50)",
    )
    ax_left.set_xticks(x, [f"{b}" for b in budgets])
    ax_left.set_xlabel("Simulations per move")
    ax_left.set_ylabel("Score rate  (win=1, draw=0.5, loss=0)")
    ax_left.set_ylim(0, 1.27)
    ax_left.set_title("Connect Four vs Greedy (common opponent)")
    ax_left.legend(loc="upper left", fontsize=9.0, ncol=1)

    # Right panel: direct head-to-head UCT vs tuned MCTS-epsilon.
    h2h_means = []
    h2h_errors = []
    for b in budgets:
        metrics = records[f"c4_uct_vs_eg_tuned_{b}"]["metrics"]
        h2h_means.append(metrics["a_score_rate"])
        h2h_errors.append(_ci_errors(metrics))
    h2h_errors_arr = np.array(h2h_errors).T
    bars = ax_right.bar(
        np.arange(len(budgets)),
        h2h_means,
        width=0.52,
        color=COLORS["uct"],
        yerr=h2h_errors_arr,
        capsize=5,
        error_kw={"elinewidth": 1.3, "ecolor": "#333333"},
    )
    for bar, mean, mean_error in zip(bars, h2h_means, h2h_errors_arr[1]):
        ax_right.text(
            bar.get_x() + bar.get_width() / 2,
            min(1.03, mean + mean_error + 0.022),
            f"{mean:.2f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
        )
    ax_right.axhline(
        0.5,
        color=COLORS["neutral"],
        linestyle=":",
        linewidth=1.1,
        label="even (0.50)",
    )
    ax_right.legend(loc="upper left", fontsize=8.8)
    ax_right.set_xticks(np.arange(len(budgets)), [f"{b}" for b in budgets])
    ax_right.set_xlabel("Simulations per move (equal for both)")
    ax_right.set_ylabel("UCT score rate vs MCTS-$\\epsilon^\\ast$")
    ax_right.set_ylim(0, 1.02)
    ax_right.set_title("Direct head-to-head")

    fig.suptitle(
        "Connect Four main tournament: UCT vs MCTS-$\\epsilon$ at matched budgets",
        fontsize=13.5,
        fontweight="bold",
        y=1.0,
    )
    fig.text(
        0.5,
        0.925,
        f"{config['c4_games']} games per bar (alternating first player); error bars: 95% CI; "
        f"head-to-head: {config['h2h_games']} games",
        ha="center",
        fontsize=9.2,
        color="#4b5563",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    path = figures_dir / "fig1_main_tournament.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_scaling(scaling: dict, figures_dir: Path) -> Path:
    _style()
    records = {(r["agent"], r["simulations"]): r for r in scaling["c4_records"]}
    budgets = sorted({r["simulations"] for r in scaling["c4_records"]})
    eps_tuned = scaling["config"]["c4_eg_epsilon"]
    games = scaling["config"]["c4_games"]

    fig, (ax_score, ax_time) = plt.subplots(1, 2, figsize=(12.2, 4.7))
    styles = [
        (
            "uct",
            r"UCT ($c=\sqrt{2}$)",
            COLORS["uct"],
            "o",
            "score",
        ),
        (
            "mcts_epsilon",
            rf"MCTS-$\epsilon^\ast$ ($\epsilon={eps_tuned:.2f}$)",
            COLORS["eg_tuned"],
            "s",
            "score",
        ),
    ]
    for agent, label, color, marker, _kind in styles:
        metrics_list = [records[(agent, b)]["metrics"] for b in budgets]
        means = [m["a_score_rate"] for m in metrics_list]
        errors = np.array([_ci_errors(m) for m in metrics_list]).T
        ax_score.errorbar(
            budgets,
            means,
            yerr=errors,
            color=color,
            marker=marker,
            markersize=6,
            linewidth=2.0,
            capsize=4,
            label=label,
        )
        ms = [records[(agent, b)]["metrics"]["a_avg_ms_per_move"] for b in budgets]
        ax_time.plot(
            budgets,
            ms,
            color=color,
            marker=marker,
            markersize=6,
            linewidth=2.0,
            label=label,
        )
    ax_score.axhline(0.5, color=COLORS["neutral"], linestyle=":", linewidth=1.1)
    ax_score.set_xscale("log")
    ax_score.set_xticks(budgets, [str(b) for b in budgets])
    ax_score.minorticks_off()
    ax_score.set_ylim(-0.02, 1.08)
    ax_score.set_xlabel("Simulations per move (log scale)")
    ax_score.set_ylabel("Score rate vs Greedy")
    ax_score.set_title("Strength vs search budget")
    ax_score.legend(loc="upper left", fontsize=9.3)

    ax_time.set_xscale("log")
    ax_time.set_xticks(budgets, [str(b) for b in budgets])
    ax_time.minorticks_off()
    ax_time.set_xlabel("Simulations per move (log scale)")
    ax_time.set_ylabel("Average thinking time (ms per move)")
    ax_time.set_title("Cost vs search budget")
    ax_time.legend(loc="upper left", fontsize=9.3)
    ax_time.text(
        0.97,
        0.06,
        "Both lines nearly overlap:\nUCT's UCB bookkeeping adds only a small cost",
        transform=ax_time.transAxes,
        ha="right",
        va="bottom",
        fontsize=8.8,
        color="#374151",
    )
    fig.suptitle(
        "Connect Four vs Greedy: budget scaling and computational cost",
        fontsize=13.5,
        fontweight="bold",
        y=1.0,
    )
    fig.text(
        0.5,
        0.925,
        f"{games} games per point; same seeds for both methods; error bars: 95% CI; timing measured sequentially",
        ha="center",
        fontsize=9.2,
        color="#4b5563",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    path = figures_dir / "fig2_budget_scaling.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_ablation(ablation: dict, figures_dir: Path) -> Path:
    _style()
    config = ablation["config"]
    fig, (ax_c, ax_eps) = plt.subplots(1, 2, figsize=(12.2, 4.7))

    c_records = ablation["c_sweep"]
    xs = [r["c"] for r in c_records]
    ys = [r["metrics"]["a_score_rate"] for r in c_records]
    errs = np.array([_ci_errors(r["metrics"]) for r in c_records]).T
    ax_c.errorbar(
        xs,
        ys,
        yerr=errs,
        color=COLORS["uct"],
        marker="o",
        markersize=6,
        linewidth=2.0,
        capsize=4,
    )
    ax_c.axvline(
        ablation["default_ucb_c"],
        color=COLORS["neutral"],
        linestyle="--",
        linewidth=1.2,
    )
    ax_c.set_title(r"UCT exploration constant c  (dashed: default $c=\sqrt{2}$)")
    ax_c.set_xlabel("c in Q + c * sqrt(ln N_parent / N_child)")
    ax_c.set_ylabel("Score rate vs Greedy")
    ax_c.set_ylim(-0.02, 1.08)
    ax_c.axhline(0.5, color=COLORS["neutral"], linestyle=":", linewidth=1.0)

    eps_records = ablation["epsilon_sweep"]
    xs = [r["epsilon"] for r in eps_records]
    ys = [r["metrics"]["a_score_rate"] for r in eps_records]
    errs = np.array([_ci_errors(r["metrics"]) for r in eps_records]).T
    ax_eps.errorbar(
        xs,
        ys,
        yerr=errs,
        color=COLORS["eg_tuned"],
        marker="s",
        markersize=6,
        linewidth=2.0,
        capsize=4,
    )
    selected = ablation["selected_epsilon"]
    ax_eps.axvline(selected, color=COLORS["eg_tuned"], linestyle="--", linewidth=1.2)
    ax_eps.set_title(
        rf"MCTS-$\epsilon$ exploration probability  (dashed: tuned $\epsilon^\ast={selected:.2f}$)"
    )
    ax_eps.set_xlabel(r"$\epsilon$ (probability of a random child during tree selection)")
    ax_eps.set_ylabel("Score rate vs Greedy")
    ax_eps.set_ylim(-0.02, 1.08)
    ax_eps.axhline(0.5, color=COLORS["neutral"], linestyle=":", linewidth=1.0)

    fig.suptitle(
        "Validation-seed parameter sensitivity (Connect Four vs Greedy)",
        fontsize=13.5,
        fontweight="bold",
        y=1.0,
    )
    fig.text(
        0.5,
        0.925,
        f"{config['simulations']} simulations, {config['games_per_setting']} games per point; "
        "validation seeds are disjoint from all test seeds; error bars: 95% CI",
        ha="center",
        fontsize=9.2,
        color="#4b5563",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    path = figures_dir / "fig3_parameter_ablation.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_ttt_scaling(scaling: dict, figures_dir: Path) -> Path:
    _style()
    records = {(r["agent"], r["simulations"]): r for r in scaling["ttt_records"]}
    budgets = sorted({r["simulations"] for r in scaling["ttt_records"]})
    games = scaling["config"]["ttt_games"]
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    for agent, label, color, marker in (
        ("uct", r"UCT ($c=\sqrt{2}$)", COLORS["uct"], "o"),
        (
            "mcts_epsilon",
            r"MCTS-$\epsilon$ ($\epsilon=0.10$)",
            COLORS["eg_tuned"],
            "s",
        ),
    ):
        means = []
        lows = []
        highs = []
        for b in budgets:
            m = records[(agent, b)]["metrics"]
            mean, low, high = _nonloss_ci(m)
            means.append(mean)
            lows.append(max(0.0, mean - low))
            highs.append(max(0.0, high - mean))
        ax.errorbar(
            budgets,
            means,
            yerr=np.array([lows, highs]),
            color=color,
            marker=marker,
            markersize=6,
            linewidth=2.0,
            capsize=4,
            label=label,
        )
    ax.set_xscale("log")
    ax.set_xticks(budgets, [str(b) for b in budgets])
    ax.minorticks_off()
    ax.set_ylim(-0.02, 1.25)
    ax.set_xlabel("Simulations per move (log scale)")
    ax.set_ylabel("Non-loss rate vs perfect Minimax")
    ax.set_title("Tic-Tac-Toe sanity check against perfect play")
    ax.legend(loc="lower right", fontsize=9.3)
    ax.text(
        0.02,
        0.975,
        "Ceiling is 100% draws: Minimax is perfect and cannot be beaten.\n"
        f"{games} games per point; error bars: 95% CI.",
        transform=ax.transAxes,
        va="top",
        fontsize=8.8,
        color="#374151",
    )
    fig.tight_layout()
    path = figures_dir / "fig4_ttt_minimax.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_root_analysis(root_analysis: dict, figures_dir: Path) -> Path:
    _style()
    variants = root_analysis["variants"]
    actions = root_analysis["actions"]
    config = root_analysis["config"]
    colors = [COLORS["uct"], COLORS["eg_default"], COLORS["eg_tuned"]]
    width = 0.26
    x = np.arange(len(actions))
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    for idx, variant in enumerate(variants):
        n = config["search_seeds"]
        chosen_center = variant["chosen_counts"][3]
        if variant["id"] == "uct":
            base_label = r"UCT ($c=\sqrt{2}$)"
        elif variant["id"] == "eg_default":
            base_label = rf"MCTS-$\epsilon$ ($\epsilon={variant['epsilon']:.2f}$)"
        else:
            base_label = rf"MCTS-$\epsilon^\ast$ ($\epsilon={variant['epsilon']:.2f}$)"
        label = f"{base_label}  |  center chosen {chosen_center}/{n}"
        ax.bar(
            x + (idx - 1) * width,
            variant["visit_share"],
            width=width,
            color=colors[idx],
            label=label,
            edgecolor="white",
            linewidth=0.5,
        )
    ax.set_xticks(x, [str(a) for a in actions])
    ax.set_xlabel("First-move column (0 = left edge, 3 = center, 6 = right edge)")
    ax.set_ylabel("Share of root visits (average over seeds)")
    ax.set_title("How each tree policy allocates its search budget at the empty board")
    ax.legend(loc="upper right", fontsize=8.8)
    fig.text(
        0.5,
        0.005,
        f"Connect Four, {config['simulations']} simulations per search, averaged over "
        f"{config['search_seeds']} search seeds.",
        ha="center",
        fontsize=9,
        color="#4b5563",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    path = figures_dir / "fig5_root_visits.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def generate_all_plots(out_dir: str | Path = DEFAULT_OUT_DIR) -> list[Path]:
    out_path, figures_dir = ensure_dirs(out_dir)
    generated: list[Path] = []
    if (out_path / "tournament.json").exists():
        generated.append(
            plot_main_tournament(load_json(out_path / "tournament.json"), figures_dir)
        )
    if (out_path / "scaling.json").exists():
        scaling = load_json(out_path / "scaling.json")
        generated.append(plot_scaling(scaling, figures_dir))
        generated.append(plot_ttt_scaling(scaling, figures_dir))
    if (out_path / "ablation.json").exists():
        generated.append(
            plot_ablation(load_json(out_path / "ablation.json"), figures_dir)
        )
    if (out_path / "root_analysis.json").exists():
        generated.append(
            plot_root_analysis(load_json(out_path / "root_analysis.json"), figures_dir)
        )
    return generated


def main() -> None:
    configure_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="results directory")
    args = parser.parse_args()
    for path in generate_all_plots(args.out):
        print(f"[plots] wrote {path}")


if __name__ == "__main__":
    main()
