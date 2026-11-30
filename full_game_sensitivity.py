import csv
import random
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import pandas as pd

from board import OpponentBoard, generate_ships
from gibbs import play_gibbs


N_BOARDS = 5
FOLDER = Path(__file__).resolve().parent
RESULTS_FILE = FOLDER / "full_game_sensitivity.csv"
PLOT_FILE = FOLDER / "full_game_sensitivity.png"

# Each tuple is (warm-up sweeps, joint updates per sweep, retained sweeps).
BASELINE = (5, 1, 25)

EXPERIMENTS = [
    ("Warm-up sweeps per shot", 0, [0, 5, 20]),
    ("Joint updates per sweep", 1, [0, 1, 3]),
    ("Retained sweeps per shot", 2, [10, 25, 50]),
]

COLUMNS = ["board", "warmup", "joint", "retained", "shots", "seconds"]
SETTINGS = ["warmup", "joint", "retained"]


def get_configurations():
    configurations = [BASELINE]

    for _, index, values in EXPERIMENTS:
        for value in values:
            setting = list(BASELINE)
            setting[index] = value
            setting = tuple(setting)

            if setting not in configurations:
                configurations.append(setting)

    return configurations


def run_games():
    configurations = get_configurations()
    completed = set()

    if RESULTS_FILE.exists():
        previous = pd.read_csv(RESULTS_FILE)
        completed = set(
            previous[["board", *SETTINGS]].itertuples(index=False, name=None)
        )

    with RESULTS_FILE.open("a", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(COLUMNS)

        for board_number in range(1, N_BOARDS + 1):
            # Every configuration sees the same opponent and starting guess
            # for this board. The guess is generated independently of the truth.
            random.seed(425 + board_number)
            opponent_ships = generate_ships()
            starting_guess = generate_ships()

            # Vary execution order so one setting does not always run first.
            order = configurations.copy()
            random.Random(1000 + board_number).shuffle(order)

            for warmup, joint, retained in order:
                key = (board_number, warmup, joint, retained)
                if key in completed:
                    continue

                board = OpponentBoard(opponent_ships)
                candidate_fleet = deepcopy(starting_guess)
                random.seed(2000 + board_number)

                start = perf_counter()
                shots = play_gibbs(
                    board,
                    candidate_fleet,
                    burn_in=warmup,
                    samples=retained,
                    joint_updates=joint,
                    verbose=False,
                )
                seconds = perf_counter() - start

                writer.writerow([*key, shots, seconds])
                file.flush()

                print(
                    f"Board {board_number}/{N_BOARDS} | "
                    f"warm-up={warmup}, joint={joint}, retained={retained} | "
                    f"{shots} shots, {seconds:.1f} seconds",
                    flush=True,
                )


def summarize_and_plot():
    results = pd.read_csv(RESULTS_FILE)
    results = results[results["board"] <= N_BOARDS].copy()

    # Match each result to the baseline on that exact opponent board.
    baseline = results[
        (results["warmup"] == BASELINE[0])
        & (results["joint"] == BASELINE[1])
        & (results["retained"] == BASELINE[2])
    ][["board", "shots"]].rename(columns={"shots": "baseline_shots"})

    results = results.merge(baseline, on="board", validate="many_to_one")
    results["shots_saved"] = results["baseline_shots"] - results["shots"]

    summary = results.groupby(SETTINGS, as_index=False).agg(
        boards=("board", "count"),
        mean_shots=("shots", "mean"),
        mean_seconds=("seconds", "mean"),
        mean_saved_vs_baseline=("shots_saved", "mean"),
    )

    print("\nFull-game results")
    print(summary.round(2).to_string(index=False))

    fig, axes = plt.subplots(
        2, 3, figsize=(12, 6.4), sharey="row", layout="constrained"
    )

    for col, (title, index, values) in enumerate(EXPERIMENTS):
        setting_name = SETTINGS[index]
        subset = summary.copy()

        for j, name in enumerate(SETTINGS):
            if j != index:
                subset = subset[subset[name] == BASELINE[j]]

        subset = subset.set_index(setting_name).loc[values]
        x = range(len(values))

        for row, metric in enumerate(["mean_shots", "mean_seconds"]):
            ax = axes[row, col]
            y = subset[metric]

            ax.plot(x, y, color="#216987", marker="o", linewidth=2)
            base_x = values.index(BASELINE[index])
            ax.scatter(
                base_x, y.iloc[base_x],
                color="#d56721", s=75, zorder=3
            )

            ax.set_xticks(list(x), labels=values)
            ax.grid(axis="y", alpha=0.25)
            ax.spines[["top", "right"]].set_visible(False)

        axes[0, col].set_title(title, fontsize=12)

    axes[0, 0].set_ylabel("Mean shots to sink the fleet")
    axes[1, 0].set_ylabel("Mean seconds per game")

    fig.suptitle(
        f"Gibbs settings across {N_BOARDS} shared 10×10 boards\n"
        "Orange marks the current player: 5 warm-up, 1 joint update, "
        "25 retained sweeps",
        fontsize=14,
    )

    fig.savefig(PLOT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved {PLOT_FILE}")


if __name__ == "__main__":
    run_games()
    summarize_and_plot()