import random
from board import OpponentBoard


def legal_placements(length, other_ships, hits, misses):
    occupied = set()
    for ship in other_ships:
        occupied.update(ship)

    unexplained_hits = hits - occupied
    blocked = occupied | misses
    placements = []

    for row in range(10):
        for col in range(10):
            for dr, dc in [(0, 1), (1, 0)]:  # Right or down
                end_row = row + (length - 1) * dr
                end_col = col + (length - 1) * dc

                if end_row >= 10 or end_col >= 10:
                    continue

                ship = [(row + i * dr, col + i * dc) for i in range(length)]

                if blocked.isdisjoint(ship) and unexplained_hits.issubset(ship):
                    placements.append(ship)

    return placements


def matches_history(candidate_ships, shots):
    candidate_board = OpponentBoard(candidate_ships)

    for (row, col), observed_result in shots.items():
        if candidate_board.fire(row, col) != observed_result:
            return False

    return True


def gibbs_update(fleet, ship_index, shots):
    """Update one ship in the player's candidate fleet in place."""
    other_ships = fleet[:ship_index] + fleet[ship_index + 1:]
    length = len(fleet[ship_index])

    hits = set()
    misses = set()

    for cell, (outcome, _) in shots.items():
        if outcome == "miss":
            misses.add(cell)
        else:
            hits.add(cell)

    options = legal_placements(length, other_ships, hits, misses)
    valid = []

    for ship in options:
        if matches_history(other_ships + [ship], shots):
            valid.append(ship)

    if not valid:
        raise ValueError("No valid placement for this ship given the shot history.")

    index = int(random.random() * len(valid))
    fleet[ship_index] = valid[index]

def gibbs_pair_update(fleet, i, j, shots):
    other_ships = [
        ship for index, ship in enumerate(fleet)
        if index != i and index != j
    ]

    hits = set()
    misses = set()
    for cell, (outcome, _) in shots.items():
        if outcome == "miss":
            misses.add(cell)
        else:
            hits.add(cell)

    valid_pairs = []
    first_options = legal_placements(len(fleet[i]), other_ships, set(), misses)

    for first in first_options:
        fixed = other_ships + [first]
        second_options = legal_placements(len(fleet[j]), fixed, hits, misses)

        for second in second_options:
            if matches_history(fixed + [second], shots):
                valid_pairs.append((first, second))

    if not valid_pairs:
        raise ValueError("No pair of placements explains the shot history.")

    index = int(random.random() * len(valid_pairs))
    fleet[i], fleet[j] = valid_pairs[index]

def choose_gibbs_shot(fleet, shots, burn_in=5, samples=25,probabilities = None):
    if samples < 1 or burn_in < 0:
        raise ValueError("Use at least one sample and nonnegative burn-in.")
    if not matches_history(fleet, shots):
        raise ValueError("The starting fleet must explain the observed shots.")

    counts = {}
    for row in range(10):
        for col in range(10):
            if (row, col) not in shots:
                counts[(row, col)] = 0

    for sweep in range(burn_in + samples):
        if len(fleet) == 2:
            # Updating this pair redraws the entire two-ship fleet.
            gibbs_pair_update(fleet, 0, 1, shots)
        else:
            for i in range(len(fleet)):
                gibbs_update(fleet, i, shots)

            if len(fleet) > 2:
                i, j = random.sample(range(len(fleet)), 2)
                gibbs_pair_update(fleet, i, j, shots)

        if sweep >= burn_in:
            for ship in fleet:
                for cell in ship:
                    if cell in counts:
                        counts[cell] += 1

    best_count = max(counts.values())
    best_cells = [cell for cell in counts if counts[cell] == best_count]
    index = int(random.random() * len(best_cells))
    if probabilities is not None:
        for cell, count in counts.items():
            probabilities[cell] = count / samples

    return best_cells[index], best_count / samples


def find_starting_fleet(lengths, shots):
    hits = {cell for cell, (result, _) in shots.items() if result != "miss"}
    misses = set(shots) - hits
    shot_order = {cell: turn for turn, cell in enumerate(shots)}

    options = {}
    for length in sorted(set(lengths)):
        options[length] = []

        for ship in legal_placements(length, [], set(), misses):
            # If every cell was hit, the last shot on this ship must say "sunk".
            expected_sink = None
            if hits.issuperset(ship):
                expected_sink = max(ship, key=shot_order.get)

            valid = True
            for cell in ship:
                if cell in hits:
                    expected = ("sunk", length) if cell == expected_sink else ("hit", None)
                    if shots[cell] != expected:
                        valid = False
                        break

            if valid:
                options[length].append(ship)

    def search(remaining, occupied):
        uncovered = hits - occupied

        if not remaining:
            return [] if not uncovered else None

        if len(uncovered) > sum(remaining):
            return None

        # Explain a known hit first. Once all hits are covered, place
        # the remaining ships in the order supplied.
        target = min(uncovered) if uncovered else None
        choices = sorted(set(remaining)) if uncovered else [remaining[0]]

        for length in choices:
            rest = remaining.copy()
            rest.remove(length)

            for ship in options[length]:
                if target is not None and target not in ship:
                    continue
                if not occupied.isdisjoint(ship):
                    continue

                result = search(rest, occupied.union(ship))
                if result is not None:
                    return [ship] + result

        return None

    fleet = search(list(lengths), set())
    if fleet is None:
        raise ValueError("No fleet explains the observed shots.")

    return fleet
def play_gibbs(board, candidate_fleet, burn_in=5, samples=25, plot_turns=()):
    lengths = [len(ship) for ship in candidate_fleet]
    total_cells = sum(lengths)
    hits = 0
    snapshots = []

    while hits < total_cells:
        if not matches_history(candidate_fleet, board.shots):
            candidate_fleet = find_starting_fleet(lengths, board.shots)

        turn = len(board.shots) + 1
        capture = turn in plot_turns
        probabilities = {} if capture else None

        shot, probability = choose_gibbs_shot(
            candidate_fleet, board.shots, burn_in, samples,
            probabilities=probabilities
        )

        # Copy before firing so the heatmap shows only what the player knew.
        if capture:
            history = board.shots.copy()

        result = board.fire(*shot)
        outcome, length = result
        if outcome != "miss":
            hits += 1

        feedback = f"sunk length {length}" if outcome == "sunk" else outcome
        print(
            f"Turn {turn}: {shot}, estimated {probability:.0%}, "
            f"result: {feedback} | Hits: {hits}/{total_cells}"
        )

        if capture:
            snapshots.append({
                "number": turn,
                "history": history,
                "probabilities": probabilities,
                "shot": shot,
                "result": result
            })

    if snapshots:
        from plots import plot_gibbs_heatmap
        plot_gibbs_heatmap(snapshots)

    return len(board.shots)


if __name__ == "__main__":
    from board import generate_ships

    random.seed(22)

    opponent = OpponentBoard(generate_ships())
    candidate_fleet = generate_ships()  # Independent guess for the player

    shots_taken = play_gibbs(opponent, candidate_fleet, plot_turns=(14, 22, 29, 43))
    print(f"\nAll ships sunk in {shots_taken} shots.")