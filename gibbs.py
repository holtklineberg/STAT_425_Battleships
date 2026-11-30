import random
from copy import deepcopy

from board import OpponentBoard, generate_ships


def legal_placements(length, other_ships, hits, misses):
    occupied = set()
    for ship in other_ships:
        occupied.update(ship)

    unexplained_hits = hits - occupied
    blocked = occupied | misses
    placements = []

    for row in range(10):
        for col in range(10):
            for dr, dc in [(0, 1), (1, 0)]:
                end_row = row + (length - 1) * dr
                end_col = col + (length - 1) * dc

                if end_row >= 10 or end_col >= 10:
                    continue

                ship = [
                    (row + i * dr, col + i * dc)
                    for i in range(length)
                ]

                if blocked.isdisjoint(ship) and unexplained_hits.issubset(ship):
                    placements.append(ship)

    return placements


def matches_history(candidate_ships, shots):
    candidate_board = OpponentBoard(candidate_ships)

    for (row, col), observed_result in shots.items():
        if candidate_board.fire(row, col) != observed_result:
            return False

    return True


def split_shots(shots):
    hits = set()
    misses = set()

    for cell, (outcome, _) in shots.items():
        if outcome == "miss":
            misses.add(cell)
        else:
            hits.add(cell)

    return hits, misses


def gibbs_update(fleet, ship_index, shots):
    other_ships = fleet[:ship_index] + fleet[ship_index + 1:]
    length = len(fleet[ship_index])
    hits, misses = split_shots(shots)

    options = legal_placements(length, other_ships, hits, misses)
    valid = []

    for ship in options:
        if matches_history(other_ships + [ship], shots):
            valid.append(ship)

    if not valid:
        raise ValueError("No valid placement for this ship.")

    index = int(random.random() * len(valid))
    fleet[ship_index] = valid[index]


def gibbs_pair_update(fleet, i, j, shots):
    other_ships = [
        ship for index, ship in enumerate(fleet)
        if index != i and index != j
    ]
    hits, misses = split_shots(shots)

    first_options = legal_placements(
        len(fleet[i]), other_ships, set(), misses
    )
    valid_pairs = []

    for first in first_options:
        fixed_ships = other_ships + [first]
        second_options = legal_placements(
            len(fleet[j]), fixed_ships, hits, misses
        )

        for second in second_options:
            if matches_history(fixed_ships + [second], shots):
                valid_pairs.append((first, second))

    if not valid_pairs:
        raise ValueError("No pair of placements explains the shots.")

    index = int(random.random() * len(valid_pairs))
    fleet[i], fleet[j] = valid_pairs[index]


def choose_gibbs_shot(
    fleet,
    shots,
    burn_in=5,
    samples=25,
    probabilities=None,
    example=None,
    joint_updates=1,
):
    if burn_in < 0 or samples < 1 or joint_updates < 0:
        raise ValueError(
            "Warm-up and joint updates must be nonnegative. "
            "Use at least one retained sample."
        )

    if not matches_history(fleet, shots):
        raise ValueError("The starting fleet must explain the observed shots.")

    counts = {}
    for row in range(10):
        for col in range(10):
            if (row, col) not in shots:
                counts[(row, col)] = 0

    for sweep in range(burn_in + samples):
        save_example = example is not None and sweep == burn_in

        if save_example:
            example["before"] = deepcopy(fleet)

        if len(fleet) == 2:
            # The two-ship demo samples the entire fleet in one update.
            gibbs_pair_update(fleet, 0, 1, shots)
        else:
            # In the full game, every sweep updates all five ships individually.
            for i in range(len(fleet)):
                gibbs_update(fleet, i, shots)

            # The experiment varies how many joint updates follow.
            if len(fleet) > 2:
                for _ in range(joint_updates):
                    i, j = random.sample(range(len(fleet)), 2)
                    gibbs_pair_update(fleet, i, j, shots)

        if save_example:
            example["after"] = deepcopy(fleet)

        # Count the fleet once per retained sweep.
        if sweep >= burn_in:
            for ship in fleet:
                for cell in ship:
                    if cell in counts:
                        counts[cell] += 1

    best_count = max(counts.values())
    best_cells = [cell for cell in counts if counts[cell] == best_count]

    index = int(random.random() * len(best_cells))
    chosen_shot = best_cells[index]

    if probabilities is not None:
        for cell, count in counts.items():
            probabilities[cell] = count / samples

    if example is not None:
        example["votes"] = counts

    return chosen_shot, best_count / samples


def find_starting_fleet(lengths, shots):
    hits, misses = split_shots(shots)
    shot_order = {cell: turn for turn, cell in enumerate(shots)}

    options = {}
    for length in sorted(set(lengths)):
        options[length] = []

        for ship in legal_placements(length, [], set(), misses):
            # A fully hit ship must sink on its last observed shot.
            expected_sink = None
            if hits.issuperset(ship):
                expected_sink = max(ship, key=shot_order.get)

            valid = True
            for cell in ship:
                if cell in hits:
                    if cell == expected_sink:
                        expected = ("sunk", length)
                    else:
                        expected = ("hit", None)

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


def play_gibbs(
    board,
    candidate_fleet,
    burn_in=5,
    samples=25,
    plot_turns=(),
    decision_turn=None,
    joint_updates=1,
    verbose=True,
):
    lengths = [len(ship) for ship in candidate_fleet]
    total_cells = sum(lengths)
    hits = 0
    snapshots = []

    while hits < total_cells:
        if not matches_history(candidate_fleet, board.shots):
            candidate_fleet = find_starting_fleet(lengths, board.shots)

        turn = len(board.shots) + 1
        capture_heatmap = turn in plot_turns
        capture_decision = turn == decision_turn

        probabilities = {} if capture_heatmap else None
        example = {} if capture_decision else None

        shot, probability = choose_gibbs_shot(
            candidate_fleet,
            board.shots,
            burn_in=burn_in,
            samples=samples,
            probabilities=probabilities,
            example=example,
            joint_updates=joint_updates,
        )

        # Capture what the player knew before firing.
        if capture_decision:
            from plots import plot_shot_decision

            plot_shot_decision(example, board.shots, shot, samples, turn)

        if capture_heatmap:
            history_before_shot = board.shots.copy()

        result = board.fire(*shot)
        outcome, length = result

        if outcome != "miss":
            hits += 1

        if verbose:
            feedback = f"sunk length {length}" if outcome == "sunk" else outcome
            print(
                f"Turn {turn}: {shot}, estimated {probability:.0%}, "
                f"result: {feedback} | Hits: {hits}/{total_cells}",
                flush=True,
            )

        if capture_heatmap:
            snapshots.append({
                "number": turn,
                "history": history_before_shot,
                "probabilities": probabilities,
                "shot": shot,
                "result": result,
            })

    if snapshots:
        from plots import plot_gibbs_heatmap

        plot_gibbs_heatmap(snapshots)

    return len(board.shots)


if __name__ == "__main__":
    random.seed(425)

    opponent = OpponentBoard(generate_ships())
    candidate_fleet = generate_ships()

    shots_taken = play_gibbs(
        opponent,
        candidate_fleet,
        burn_in=5,
        joint_updates=1,
        samples=25,
        plot_turns=(4, 7, 8),
        decision_turn=7,
        verbose=True,
    )

    print(f"\nAll ships sunk in {shots_taken} shots.")