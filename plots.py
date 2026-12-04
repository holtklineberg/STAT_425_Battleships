from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter
from scipy.stats import t

FIGURES = Path("figures")  # all saved images go here


def plot_gibbs_heatmap(turns):
    fig, axes = plt.subplots(
        1, len(turns), figsize=(13, 5.5), layout="constrained", squeeze=False
    )
    axes = axes[0]

    cmap = plt.colormaps["Blues"].copy()
    cmap.set_bad("#eeeeee")  # Previously fired cells

    for ax, turn in zip(axes, turns):
        grid = np.full((10, 10), np.nan)

        for (row, col), probability in turn["probabilities"].items():
            grid[row, col] = probability

        image = ax.imshow(grid, cmap=cmap, vmin=0, vmax=1)

        for (row, col), (outcome, _) in turn["history"].items():
            marker = "o" if outcome == "miss" else "x"
            ax.plot(
                col, row, marker=marker, color="#303030",
                markersize=7, markerfacecolor="none", markeredgewidth=1.6
            )

        row, col = turn["shot"]
        ax.add_patch(Rectangle(
            (col - 0.48, row - 0.48), 0.96, 0.96,
            fill=False, edgecolor="#e45719", linewidth=3
        ))

        ax.set_xticks(range(10))
        ax.set_yticks(range(10))
        ax.set_xticks(np.arange(-0.5, 10, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, 10, 1), minor=True)
        ax.grid(which="minor", color="white", linewidth=0.6)
        ax.tick_params(which="both", length=0)
        ax.set_xlabel("Column")
        ax.set_title(
            f"Turn {turn['number']}\n"
            f"Shot ({row}, {col}) · {turn['probabilities'][row, col]:.0%}",
            fontsize=13
        )

        outcome, length = turn["result"]
        feedback = f"sank length {length}" if outcome == "sunk" else outcome
        ax.text(
            0.5, -0.18, f"Result: {feedback}",
            transform=ax.transAxes, ha="center", fontsize=11
        )

    axes[0].set_ylabel("Row")
    colorbar = fig.colorbar(image, ax=list(axes), shrink=0.75, pad=0.02)
    colorbar.set_label("Fraction of sampled fleets containing the cell")
    colorbar.ax.yaxis.set_major_formatter(PercentFormatter(1))

    fig.suptitle(
        "How the Gibbs player chooses a shot\n"
        "× previous hit     ○ previous miss     Orange outline = chosen shot",
        fontsize=15
    )
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / "gibbs_heatmap.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_paired_results(random_scores, gibbs_scores,filename,label1,label2):
    saved = np.array(random_scores) - np.array(gibbs_scores)
    games = np.arange(1, len(saved) + 1)

    mean_saved = saved.mean()
    standard_error = saved.std(ddof=1) / np.sqrt(len(saved))
    margin = t.ppf(0.975, df=len(saved) - 1) * standard_error
    lower = mean_saved - margin
    upper = mean_saved + margin

    fig, ax = plt.subplots(figsize=(10, 5.5), layout="constrained")

    ax.axhspan(lower, upper, color="#cfe7e5", label="95% CI for the mean")
    ax.axhline(
        mean_saved, color="#00776f", linewidth=2,
        label=f"Mean saved: {mean_saved:.1f}"
    )
    ax.axhline(0, color="#555555", linewidth=1)
    ax.scatter(
        games, saved, s=55, color="#173552", zorder=3,
        label="One paired game"
    )

    ax.set_xticks(games)
    if len(games) > 20: #so ticks don't overlap and ruin picture
        ax.tick_params('x',labelbottom = False)
    ax.set_xlabel("Paired game")
    ax.set_ylabel(f"Shots saved ({label1} − {label2})")
    ax.set_title(
        f"Gibbs saved {mean_saved:.1f} shots per game on average\n"
        f"{len(saved)} shared fleet layouts · 95% CI [{lower:.1f}, {upper:.1f}]",
        loc="left", fontsize=15
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="best")

    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / filename, dpi=300, bbox_inches="tight")
    plt.close(fig)