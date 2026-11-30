import random
from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from gibbs import (
    gibbs_pair_update,
    gibbs_update,
    legal_placements,
    matches_history,
)


def ship_outline(ship):
    rows = [row for row, col in ship]
    cols = [col for row, col in ship]

    left = min(cols) - 0.43
    top = min(rows) - 0.43
    width = max(cols) - min(cols) + 0.86
    height = max(rows) - min(rows) + 0.86

    return left, top, width, height


def draw_board(ax, before, after, selected, shots, title):
    ax.set_xlim(-0.5, 9.5)
    ax.set_ylim(9.5, -0.5)
    ax.set_aspect("equal")

    ax.set_xticks(range(10), labels=range(1, 11))
    ax.set_yticks(range(10), labels=list("ABCDEFGHIJ"))
    ax.xaxis.tick_top()

    edges = [i - 0.5 for i in range(11)]
    ax.set_xticks(edges, minor=True)
    ax.set_yticks(edges, minor=True)
    ax.tick_params(which="both", length=0, labelsize=9)
    ax.grid(which="minor", color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)

    # Draw the current fleet. Blue ships were selected for this update.
    for i, ship in enumerate(after):
        left, top, width, height = ship_outline(ship)
        color = "#2785bc" if i in selected else "#b8c0c6"

        ax.add_patch(Rectangle(
            (left, top), width, height,
            facecolor=color, edgecolor="white", linewidth=1
        ))

    # Outline where the selected ships were before the update.
    for i in selected:
        left, top, width, height = ship_outline(before[i])

        ax.add_patch(Rectangle(
            (left, top), width, height,
            fill=False, edgecolor="#b34b00",
            linewidth=2, linestyle="--"
        ))

    # These observations stay in the same cells throughout the sweep.
    for (row, col), (outcome, _) in shots.items():
        marker = "o" if outcome == "miss" else "x"

        ax.plot(
            col, row, marker=marker, linestyle="none",
            color="black", markerfacecolor="none",
            markersize=7, markeredgewidth=1.6
        )

    ax.set_title(title, fontsize=12, pad=9)


if __name__ == "__main__":
    random.seed(425)

    shots = {
        (2, 2): ("hit", None),   # C3
        (2, 3): ("hit", None),   # C4
        (3, 2): ("miss", None),  # D3
        (1, 1): ("miss", None),  # B2
        (2, 4): ("miss", None),  # C5
    }

    hits = {cell for cell, (outcome, _) in shots.items() if outcome == "hit"}
    misses = {cell for cell, (outcome, _) in shots.items() if outcome == "miss"}

    fleet = [
        [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],  # Ship 5:  A1–A5
        [(5, 0), (6, 0), (7, 0), (8, 0)],          # Ship 4:  F1–I1
        [(2, 1), (2, 2), (2, 3)],                  # Ship 3A: C2–C4
        [(5, 6), (5, 7), (5, 8)],                  # Ship 3B: F7–F9
        [(8, 7), (8, 8)],                          # Ship 2:  I8–I9
    ]
    names = ["5", "4", "3A", "3B", "2"]

    assert matches_history(fleet, shots)

    fig, axes = plt.subplots(2, 4, figsize=(16, 9))
    panels = list(axes.flat)

    draw_board(panels[0], fleet, fleet, [], shots, "Starting fleet")
    panels[0].set_xlabel("Hits at C3 and C4\nMisses at B2, C5, and D3")

    # Update each ship once, carrying its new location into the next panel.
    for i in range(len(fleet)):
        before = deepcopy(fleet)
        other_ships = fleet[:i] + fleet[i + 1:]
        length = len(fleet[i])

        # Hold the same four ships fixed in both counts so the difference
        # shows exactly how many placements the three misses rule out.
        without_misses = legal_placements(length, other_ships, hits, set())
        with_misses = legal_placements(length, other_ships, hits, misses)

        gibbs_update(fleet, i, shots)
        assert matches_history(fleet, shots)

        ax = panels[i + 1]
        draw_board(
            ax, before, fleet, [i], shots,
            f"{i + 1} · Resample ship {names[i]}"
        )
        ax.set_xlabel(
            f"Placements ignoring misses: {len(without_misses)}\n"
            f"Placements respecting misses: {len(with_misses)}",
            fontsize=10
        )

    # Finish the sweep with the same random pair update used by the player.
    i, j = random.sample(range(len(fleet)), 2)
    before = deepcopy(fleet)

    gibbs_pair_update(fleet, i, j, shots)
    assert matches_history(fleet, shots)

    draw_board(
        panels[6], before, fleet, [i, j], shots,
        f"6 · Joint update: {names[i]} and {names[j]}"
    )
    panels[6].set_xlabel("Both ships must avoid all three misses", fontsize=10)

    panels[7].axis("off")
    legend = [
        Patch(facecolor="#b8c0c6", label="Ship held fixed"),
        Patch(facecolor="#2785bc", label="Resampled placement"),
        Patch(
            facecolor="none", edgecolor="#b34b00",
            linestyle="--", linewidth=2, label="Previous placement"
        ),
        Line2D(
            [], [], marker="x", color="black",
            linestyle="none", label="Observed hit"
        ),
        Line2D(
            [], [], marker="o", color="black", markerfacecolor="none",
            linestyle="none", label="Observed miss"
        ),
    ]
    panels[7].legend(
        handles=legend, loc="center", frameon=False,
        title="How to read each board", fontsize=11
    )

    fig.suptitle("How three misses constrain a Gibbs sweep", fontsize=21)
    fig.subplots_adjust(top=0.86, bottom=0.09, hspace=0.63, wspace=0.25)

    output = Path(__file__).resolve().with_name("gibbs_sweep_with_misses.png")
    fig.savefig(output, dpi=300, bbox_inches="tight")
    print(f"Saved {output}")
    plt.show()