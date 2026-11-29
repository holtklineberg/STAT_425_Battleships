import random
from statistics import mean
from time import perf_counter

from scipy.stats import ttest_rel

from board import OpponentBoard, generate_ships, play_random
from gibbs import play_gibbs
from plots import plot_paired_results

if __name__ == "__main__":
    games = 20
    random_scores = []
    gibbs_scores = []
    shots_saved = []

    for game in range(1, games + 1):
        random.seed(425 + game - 1)
        start = perf_counter()

        # Both players face the same fleet and keep separate shot histories.
        ships = generate_ships()
        random_board = OpponentBoard(ships)
        gibbs_board = OpponentBoard(ships)

        # Gibbs starts with its own independently generated guess.
        candidate_fleet = generate_ships()

        random_shots = play_random(random_board)
        gibbs_shots = play_gibbs(gibbs_board, candidate_fleet)
        saved = random_shots - gibbs_shots

        random_scores.append(random_shots)
        gibbs_scores.append(gibbs_shots)
        shots_saved.append(saved)

        print(
            f"Game {game}/{games}: random = {random_shots}, "
            f"Gibbs = {gibbs_shots}, shots saved = {saved}, "
            f"time = {perf_counter() - start:.1f}s",
            flush=True
        )

    print(f"\nAverage random shots: {mean(random_scores):.2f}")
    print(f"Average Gibbs shots: {mean(gibbs_scores):.2f}")
    print(f"Average shots saved by Gibbs: {mean(shots_saved):.2f}")

    if len(set(shots_saved)) > 1:
        result = ttest_rel(random_scores, gibbs_scores)
        ci = result.confidence_interval(confidence_level=0.95)

        print(f"95% CI for mean shots saved: ({ci.low:.2f}, {ci.high:.2f})")
        print(f"Two-sided paired t-test p-value: {result.pvalue:.4g}")
    else:
        print("All games had the same shots saved, so the standard error is zero.")
    
    plot_paired_results(random_scores, gibbs_scores)