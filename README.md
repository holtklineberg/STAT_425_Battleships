# STAT 425 Final Project: Bayesian Battleship

Authors: Holt Klineberg, Liam Durcan, Vanessa Mass

This project investigates how much Bayesian updating reduces the number of shots needed to sink all ships in Battleship, compared with simple search strategies. Our Bayesian strategy samples ship configurations consistent with the observed shots, estimates the probability that each untested square holds a ship, and fires at the most likely square. We compare it against random guessing and a hunt/target baseline on the same set of simulated boards. We also plan to simulate head-to-head games between players with different placement and guessing strategies.

## Game rules used in the simulation

- 10 x 10 grid, ships of length 5, 4, 3, 3, and 2, placed horizontally or vertically with no overlap.
- Each shot reveals a hit or a miss.
- When a shot sinks a ship, the length of that ship is announced. Only the length is revealed, not the ship's cells. Every strategy receives the same information.

## Repository structure

```
board.py          Board class and ship placement
strategies.py     Strategy base class, baseline strategies, Bayesian strategy
experiment.py     Player class, play() and play_versus(), experiment runner
```

### board.py

- `Board(rng=random.Random(), edge_placement=False)`: creates a board with randomly placed ships. By default the board uses an unseeded generator, so the layout is random and not reproducible. In experiments, pass a seeded `random.Random(seed)` so the same board can be rebuilt. Set `edge_placement=True` to bias ships toward the outer two rows and columns.
- `Board.fire(row, col)`: fires at a cell and returns `(hit, sunk_length)`. `sunk_length` is the length of the ship sunk by this shot, or `0` if no ship was sunk. Test it with `if sunk_length:`, not `is not None`.
- `Board.all_ships_sunk()`: returns `True` when every ship has been sunk.
- `Board.reset()`: restores all ships and clears the shot record, so one layout can be reused across strategies.
- `Board.shots`: dictionary mapping `(row, col)` to `(hit, sunk_length)`. This is the only part of the board a strategy is allowed to see.

### strategies.py

Every strategy follows the same interface:

- `next_shot(shots)`: given the shot record, returns the next `(row, col)` to fire at. It must never choose a cell that has already been shot.
- `observe(row, col, hit, sunk_length)`: called after each shot so stateful strategies can update their beliefs.

Strategies must only use `board.shots` and the values returned by `fire`. They must never read `board.ships`. Each strategy takes an optional `rng` argument (a `random.Random`) for any random choices, kept separate from the board's generator so changing a strategy's randomness never changes which boards are played.

#### RandomStrategy

The baseline and lower benchmark. It uses no information from the game.

- **Selection:** picks uniformly at random among cells that have not been shot yet.
- **State:** none. `observe` does nothing, and hits and sunk announcements are ignored.
- **Purpose:** shows how many shots are needed with no reasoning at all, so every other strategy has something to beat.

#### HuntTargetStrategy

A simple heuristic baseline that reacts to hits but does no probabilistic reasoning. It alternates between two modes.

- **Hunt mode:** pick a random unshot cell, as `RandomStrategy` does.
- **Target mode:** after a hit, add the unshot, on-board neighbors (up, down, left, right) of that cell to a queue of target cells, and fire at the queue before returning to hunt mode.
- **State:** the queue of target cells, the number of hits seen so far, and the total length of ships announced as sunk.
- **Using sunk announcements:** when a ship is announced sunk, add its length to the sunk total. If the number of hits equals the total length sunk, every hit is accounted for, so the queue is cleared and the strategy returns to hunt mode. Otherwise some hits belong to ships that are still afloat, and targeting continues around them. Only the announced length is used, never the ship's cells.
- **Purpose:** the "target neighboring squares after a hit" comparison from the proposal.

#### BayesianStrategy

The main model. It keeps a posterior over ship configurations and shoots where a ship is most likely to be.

- **Prior:** all valid configurations (ship lengths known, horizontal or vertical, no overlap) are equally likely. An alternative prior, such as one favoring edges, can be supplied for the extension experiments.
- **Likelihood:** a configuration is consistent only if it matches every hit and miss, every announced sinking matches a ship of that length whose cells were all hit at that exact shot, and every ship not yet announced sunk still has at least one unhit cell. Consistent configurations have equal posterior probability, and all others have probability zero.
- **Posterior approximation:** sample valid configurations consistent with the observations. For each unshot cell, estimate the probability it contains a ship as the fraction of sampled configurations in which the cell is occupied.
- **Selection:** fire at the unshot cell with the highest estimated probability, breaking ties with its `rng`.
- **State:** the shot record, the multiset of ship lengths still afloat (for example `[5, 4, 3, 3, 2]`, removing one entry per sinking), and the sampler settings such as the number of samples.
- **Purpose:** the strategy we expect to need the fewest shots on average.

### experiment.py

- `play(board, strategy)`: plays one single-player game and returns the number of shots needed to sink all ships.
- `Player` and `play_versus(p1, p2)`: a player pairs a ship placement with a guessing strategy, and two players take turns firing at each other's boards.
- The experiment runner (under `if __name__ == "__main__":`) generates a fixed set of seeded boards, runs every strategy on the same boards, and records shots needed per game.

## Running

```bash
python experiment.py
```

## Reproducibility notes

- Each board is built from its own seed, for example `Board(random.Random(seed))`, so board number `k` is identical across runs and across strategies. If no `rng` is passed, the board falls back to an unseeded generator, which is fine for the applet but should never be relied on in experiments.
- Strategies that use randomness should take their own seeded generator, separate from the board's.
- Create a new strategy object for every game so no information carries over between games.

## Status

- [x] `board.py`
- [ ] `strategies.py`
- [ ] `experiment.py`
- [ ] Baseline comparison and report
