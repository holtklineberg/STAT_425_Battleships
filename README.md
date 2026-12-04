# STAT 425 Final Project: Bayesian Battleship

Authors: Holt Klineberg, Liam Durcan, Vanessa Mass

This project measures how much Bayesian reasoning reduces the number of shots needed to sink every ship in Battleship. Our main strategy is a Gibbs sampler that draws fleet layouts consistent with everything observed so far, estimates the probability that each unshot square holds a ship, and fires at the most likely square. We compare it against three baselines on identical boards: random guessing, a hunt-and-target heuristic, and the "smart 3-parity" strategy from [optimalbattleship.com](https://www.optimalbattleship.com).

## Game rules used in the simulation

- 10 x 10 grid with ships of length 5, 4, 3, 3, and 2 (17 ship cells total), placed horizontally or vertically with no overlap.
- Each shot returns `"miss"`, `"hit"`, or `"sunk"`. When a ship is sunk, its length is announced, but not its cells. Every strategy receives the same information.
- A game ends when all 17 ship cells have been hit. The score is the number of shots taken (lower is better).

## Repository structure

```
board.py               Board, ship generation, random baseline
gibbs.py               Gibbs sampler player (main Bayesian strategy)
hunt.py                Hunt-and-target baseline
smart_three_parity.py  Smart 3-parity baseline
paired.py              Head-to-head experiment and statistics
plots.py               Heatmap and paired-comparison figures
figures/*.png                  Figures produced by gibbs.py and paired.py
```

## Scripts

### board.py

Defines `OpponentBoard(ships, size=10)`, the board every strategy fires at. `fire(row, col)` returns `(outcome, length)` where outcome is `"miss"`, `"hit"`, or `"sunk"` and length is the sunk ship's length (otherwise `None`). It rejects repeated or out-of-bounds shots and records every result in `board.shots`, which is the only information a strategy is allowed to use. `generate_ships()` draws a random legal fleet by placing each ship at a uniformly random position and orientation and restarting whenever ships overlap. `play_random(board)` is the random baseline: it fires at a shuffled list of all 100 cells until 17 hits land. Running the file plays 1000 random games and prints the average shot count.

### gibbs.py

The main strategy. The player keeps a candidate fleet that must agree with every shot so far and uses Gibbs sampling to explore other fleets that also agree.

- `legal_placements` lists every placement of one ship that avoids misses and other ships and covers any hits not already explained by the other ships.
- `matches_history` replays a candidate fleet against the recorded shots and checks that every outcome, including sink announcements, matches what was observed.
- `gibbs_update` resamples one ship uniformly from the placements that keep the whole fleet consistent. `gibbs_pair_update` does the same for two ships at once, which helps the sampler move between configurations that single-ship updates cannot reach.
- `choose_gibbs_shot` runs a burn-in (default 5 sweeps) and then collects samples (default 25 sweeps). Each sweep updates every ship and then one random pair. It counts how often each unshot cell is occupied, converts the counts to probabilities, and returns the highest-probability cell with ties broken randomly.
- `find_starting_fleet` uses a backtracking search to build a new consistent fleet from scratch. `play_gibbs` calls it whenever a new shot makes the current candidate fleet inconsistent.
- `play_gibbs(board, candidate_fleet, ...)` runs a full game and returns the shot count. It can also capture the probability grids on chosen turns and pass them to `plots.plot_gibbs_heatmap`.

Running the file plays one seeded demo game and regenerates `gibbs_heatmap.png`.

### hunt.py

`play_hunt(board, rng)` is the hunt-and-target baseline. With no active hits it fires at a random untried cell. After a hit it fires at neighboring cells, and once two or more hits line up it prefers the cells at the ends of that line. `clear_sunk_hits` uses the announced sunk length to retire hits that must belong to the sunk ship (the cells shared by every placement that fits the active hits), so the strategy returns to hunting once all known hits are explained.

### smart_three_parity.py

`play_three_parity(board, rng)` implements the smart 3-parity strategy. `target_queue` builds the two diagonal cell sets spaced three apart, with a random starting offset and direction. The strategy runs in phases:

1. While a length-3 ship is afloat, it hunts along the 3-parity diagonals, skipping cells where a ship could not fit (`check_feasibility`).
2. Once the 3s are sunk, it hunts for the length-2 ship on the checkerboard color it has shot at more (`check_two_feasibility`).
3. When only the 4 and 5 remain, it sweeps whichever diagonal set has the fewest live cells.

Whenever there is an active hit it switches to the same chase logic as `hunt.py` and reuses `clear_sunk_hits` from that file.

### paired.py

The experiment driver. For each of 100 games it seeds the generators, builds one fleet, and gives a fresh copy of that board to random, Gibbs, hunt-and-target, and smart 3-parity so the comparison is paired. Gibbs starts from its own independently generated guess of the fleet. The script reports average shot counts, 95% paired confidence intervals and paired t-test p-values for shots saved by Gibbs against each baseline, a 95% confidence interval for each strategy's mean score, the share of games needing more than 60 shots, and 90th percentiles. It then calls `plots.plot_paired_results` once per baseline to save the figures below. This script is slow because Gibbs is simulated 100 times.

### plots.py

`plot_gibbs_heatmap(turns)` draws the Gibbs probability grids for the captured turns, marking previous hits and misses and outlining the chosen shot. `plot_paired_results(scores_a, scores_b, filename, label1, label2)` draws shots saved per game (baseline minus Gibbs) as a scatter plot with the mean and its 95% confidence interval.

## Figures

- **`gibbs_heatmap.png`** shows how the Gibbs player decides. Each panel is one turn, shaded by the fraction of sampled fleets containing each cell. Probability is spread out early, concentrates around known hits, and reaches 100% when the shot history pins down where a ship must be.
- **`random_vs_gibbs_100games.png`**, **`hunt_vs_gibbs_100games.png`**, and **`smart_parity_vs_gibbs_100games.png`** compare each baseline with Gibbs over the same 100 fleets. Each dot is one game and positive values mean Gibbs needed fewer shots. In our run Gibbs saves about 47 shots per game over random guessing and about 10 over hunt-and-target, with both confidence intervals well above zero. Against smart 3-parity the mean difference is under 1 shot and the confidence interval includes zero, so the two strategies are statistically indistinguishable on these games. Individual games vary a lot in every comparison.

## Running

Requires Python 3 with `numpy`, `scipy`, and `matplotlib`:

```bash
pip install numpy scipy matplotlib
python board.py     # random baseline over 1000 games
python gibbs.py     # one Gibbs demo game and gibbs_heatmap.png
python paired.py    # full 100-game comparison and the three paired figures
```

## Reproducibility notes

- `paired.py` seeds the global generator with `425 + game - 1` for each game, so fleets and Gibbs randomness are repeatable. Hunt-and-target and smart 3-parity use their own seeded `random.Random` objects.
- Strategies only see `board.shots`, never `board.ships`.
