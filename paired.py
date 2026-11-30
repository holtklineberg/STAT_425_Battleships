import random
from statistics import mean, stdev
from time import perf_counter

from scipy.stats import ttest_rel, t
from math import sqrt

from board import OpponentBoard, generate_ships, play_random
from gibbs import play_gibbs
from plots import plot_paired_results
from hunt import play_hunt

if __name__ == "__main__":
    games = 100
    random_scores = []
    gibbs_scores = []
    shots_saved = []
    hunt_scores = []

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

        hunt_board = OpponentBoard(ships)
        hunt_rng = random.Random(10_000 + game)
        hunt_shots = play_hunt(hunt_board, hunt_rng)
        hunt_scores.append(hunt_shots)

        print(f"Game {game}: hunt-and-target = {hunt_shots} shots")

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

    hunt_savings = [
        hunt - gibbs
        for hunt, gibbs in zip(hunt_scores, gibbs_scores)
    ]

    print(f"\nAverage hunt-and-target shots: {mean(hunt_scores):.2f}")
    print(f"Average Gibbs shots: {mean(gibbs_scores):.2f}")
    print(f"Average shots saved by Gibbs over hunt: {mean(hunt_savings):.2f}")

    if len(set(hunt_savings)) > 1:
        result = ttest_rel(hunt_scores, gibbs_scores)
        ci = result.confidence_interval()
        print(f"95% paired CI for shots saved: ({ci.low:.2f}, {ci.high:.2f})")
        print(f"Two-sided paired t-test p-value: {result.pvalue:.4g}")

    if len(set(shots_saved)) > 1:
        result = ttest_rel(random_scores, gibbs_scores)
        ci = result.confidence_interval(confidence_level=0.95)

        print(f"95% CI for mean shots saved: ({ci.low:.2f}, {ci.high:.2f})")
        print(f"Two-sided paired t-test p-value: {result.pvalue:.4g}")
    else:
        print("All games had the same shots saved, so the standard error is zero.")

    plot_paired_results(hunt_scores, gibbs_scores,"hunt_vs_gibbs_100games.png","hunt and target","gibbs")
    plot_paired_results(random_scores,gibbs_scores,"random_vs_gibbs_100games.png","random", "gibbs")

    #Confidence Intervals for theta = number of shots / score under each strategy
    n = games
    s_gibbs = stdev(gibbs_scores) 
    s_random = stdev(random_scores)
    s_hunt = stdev(hunt_scores)

    gibbs_hw = t.ppf(.975,df=n-1) * (s_gibbs/sqrt(n))
    random_hw = t.ppf(.975,df=n-1) * (s_random/sqrt(n))
    hunt_hw = t.ppf(.975,df=n-1) * (s_hunt/sqrt(n))

    gibbs_CI = ((mean(gibbs_scores) - gibbs_hw), (mean(gibbs_scores) + gibbs_hw))
    random_CI = (mean(random_scores) - random_hw, mean(random_scores) + random_hw)
    hunt_CI = (mean(hunt_scores) - hunt_hw, mean(hunt_scores) + hunt_hw)

    print(f"The 95% Confidence Interval for the Gibbs Strategy is: ({gibbs_CI[0]:.2f}, {gibbs_CI[1]:.2f})")
    print(f"The 95% Confidence Interval for the Random Strategy is: ({random_CI[0]:.2f}, {random_CI[1]:.2f})")
    print(f"The 95% Confidence Interval for the Hunt and Target Strategy is: ({hunt_CI[0]:.2f}, {hunt_CI[1]:.2f})")


    #Tail probabilites - Proportion of games with more than 60 shots needed
    print(f"The proportion of games with Gibbs strategy with more than 60 shots needed is: {sum(s>60 for s in gibbs_scores)/n}")
    print(f"The proportion of games with Random strategy with more than 60 shots needed is: {sum(s>60 for s in random_scores)/n}")
    print(f"The proportion of games with Hunt and Target strategy with more than 60 shots needed is: {sum(s>60 for s in hunt_scores)/n}")

    #Tail analysis continued - 90th Percentiles
    print(f"90th percentile of Gibbs strategy shots: {sorted(gibbs_scores)[int(0.9*n)]}")
    print(f"90th percentile of Random strategy shots: {sorted(random_scores)[int(0.9*n)]}")
    print(f"90th percentile of Hunt and Target strategy shots: {sorted(hunt_scores)[int(0.9*n)]}")
