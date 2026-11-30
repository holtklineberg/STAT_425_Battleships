from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import PercentFormatter
from scipy.stats import t


SHIP_COLORS = ["#4477AA", "#E69F00", "#009E73", "#AA5599", "#84704D"]


def save_figure(fig, filename):
    path = Path(__file__).resolve().with_name(filename)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}", flush=True)


def cell_name(cell):
    row, col = cell
    return f"{chr(65 + row)}{col + 1}"


def format_board(ax, history):
    ax.set_xlim(-0.5, 9.5)
    ax.set_ylim(9.5, -0.5)
    ax.set_aspect("equal")

    ax.set_xticks(range(10), labels=range(1, 11))
    ax.set_yticks(range(10), labels=list("ABCDEFGHIJ"))
    ax.xaxis.tick_top()

    edges = np.arange(-0.5, 10, 1)
    ax.set_xticks(edges, minor=True)
    ax.set_yticks(edges, minor=True)
    ax.tick_params(which="both", length=0, labelsize=9)
    ax.grid(which="minor", color="#d7d7d7", linewidth=0.6)
    ax.set_axisbelow(True)

    for (row, col), (outcome, _) in history.items():
        marker = "o" if outcome == "miss" else "x"
        ax.plot(
            col, row, marker=marker, color="black", linestyle="none",
            markerfacecolor="none", markersize=7, markeredgewidth=1.7,
            zorder=5
        )


def outline_shot(ax, shot):
    row, col = shot
    ax.add_patch(Rectangle(
        (col - 0.47, row - 0.47), 0.94, 0.94,
        fill=False, edgecolor="#d74900", linewidth=3, zorder=6
    ))


def draw_fleet(ax, fleet):
    for ship, color in zip(fleet, SHIP_COLORS):
        rows = [row for row, col in ship]
        cols = [col for row, col in ship]

        ax.add_patch(Rectangle(
            (min(cols) - 0.44, min(rows) - 0.44),
            max(cols) - min(cols) + 0.88,
            max(rows) - min(rows) + 0.88,
            facecolor=color, edgecolor="none", zorder=2
        ))


def draw_heatmap(ax, values, maximum):
    grid = np.full((10, 10), np.nan)

    for (row, col), value in values.items():
        grid[row, col] = value

    cmap = plt.colormaps["Blues"].copy()
    cmap.set_bad("#eeeeee")

    return ax.imshow(grid, cmap=cmap, vmin=0, vmax=maximum)


def plot_shot_decision(example, history, shot, samples, turn):
    before = example["before"]
    after = example["after"]
    votes = example["votes"]

    fig, axes = plt.subplots(
        1, 3, figsize=(14, 5.7), layout="constrained"
    )

    # First two boards: compare the same ships before and after one sweep.
    draw_fleet(axes[0], before)
    draw_fleet(axes[1], after)

    axes[0].set_title("1. Before one sweep", pad=10)
    axes[1].set_title("2. After one sweep", pad=10)

    legend = []
    for i, ship in enumerate(before):
        label = f"Ship {i + 1} · length {len(ship)}"
        legend.append(Patch(facecolor=SHIP_COLORS[i], label=label))

    axes[0].legend(
        handles=legend, loc="upper center", bbox_to_anchor=(0.5, -0.04),
        ncol=2, frameon=False, fontsize=8
    )
    axes[1].set_xlabel(f"One of the {samples} fleets counted at right")

    # Third board: use the actual vote counts that determined the shot.
    ax = axes[2]
    image = draw_heatmap(ax, votes, samples)
    ax.set_title(f"3. Votes from all {samples} fleets", pad=10)

    best_count = max(votes.values())
    winners = [cell for cell, count in votes.items() if count == best_count]

    for row, col in winners:
        text_color = "white" if best_count / samples > 0.55 else "black"
        ax.text(
            col, row, str(best_count), ha="center", va="center",
            color=text_color, weight="bold", fontsize=10, zorder=4
        )

    for board_ax in axes:
        format_board(board_ax, history)

    outline_shot(ax, shot)

    if len(winners) == 1:
        reason = "Only cell with the highest count"
    else:
        reason = f"Random tie-break among {len(winners)} cells"

    ax.set_xlabel(
        f"Shot: {cell_name(shot)} · {best_count}/{samples} votes\n{reason}"
    )

    colorbar = fig.colorbar(image, ax=ax, shrink=0.68, pad=0.03)
    colorbar.set_label("Number of fleets occupying the cell")

    fig.suptitle(
        f"How the Gibbs player chose its shot on turn {turn}\n"
        "× = previous hit     ○ = previous miss     Orange outline = chosen shot",
        fontsize=15
    )

    save_figure(fig, f"gibbs_decision_turn_{turn}.png")


def plot_gibbs_heatmap(turns):
    fig, axes = plt.subplots(
        1, len(turns), figsize=(4.5 * len(turns), 5.3),
        squeeze=False, layout="constrained"
    )
    axes = axes[0]

    for ax, turn in zip(axes, turns):
        probabilities = turn["probabilities"]
        shot = turn["shot"]

        image = draw_heatmap(ax, probabilities, 1)
        format_board(ax, turn["history"])
        outline_shot(ax, shot)

        ax.set_title(
            f"Turn {turn['number']}\n"
            f"Shot {cell_name(shot)} · {probabilities[shot]:.0%}",
            fontsize=13
        )

        outcome, length = turn["result"]
        feedback = f"sank length {length}" if outcome == "sunk" else outcome
        ax.set_xlabel(f"Result: {feedback}")

    colorbar = fig.colorbar(image, ax=list(axes), shrink=0.72, pad=0.02)
    colorbar.set_label("Fraction of sampled fleets containing the cell")
    colorbar.ax.yaxis.set_major_formatter(PercentFormatter(1))

    fig.suptitle(
        "How the Gibbs player chooses a shot\n"
        "× = previous hit     ○ = previous miss     Orange outline = chosen shot",
        fontsize=15
    )

    save_figure(fig, "gibbs_heatmap.png")


def plot_paired_results(random_scores, gibbs_scores):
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
    ax.set_xlabel("Paired game")
    ax.set_ylabel("Shots saved (random − Gibbs)")
    ax.set_title(
        f"Gibbs saved {mean_saved:.1f} shots per game on average\n"
        f"{len(saved)} shared fleet layouts · "
        f"95% CI [{lower:.1f}, {upper:.1f}]",
        loc="left", fontsize=15
    )

    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)

    save_figure(fig, "paired_results.png")

