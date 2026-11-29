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
if __name__ == "__main__":
    random.seed(425)

    # Hidden board: one vertical ship crosses B2, the other crosses B3.
    opponent = OpponentBoard([
        [(0, 1), (1, 1)],          # Length 2
        [(0, 2), (1, 2), (2, 2)]  # Length 3
    ])

    for cell in [(1, 1), (1, 2)]:  # B2, B3
        result = opponent.fire(*cell)
        print(f"Shot at {cell}: {result}")

    # The player's starting guess also explains both hits.
    # In this guess, the length-3 ship covers both B2 and B3.
    fleet = [
        [(4, 4), (4, 5)],
        [(1, 1), (1, 2), (1, 3)]
    ]

    assert matches_history(fleet, opponent.shots)
    print("\nStarting candidate fleet:", fleet)

    for sweep in range(1, 6):
        print(f"\n--- Sweep {sweep} ---")

        for ship_index in range(len(fleet)):
            before = fleet[ship_index].copy()
            gibbs_update(fleet, ship_index, opponent.shots)
            after = fleet[ship_index]

            print(f"Length {len(after)}: {before} -> {after}")
            assert matches_history(fleet, opponent.shots)

        for hit in opponent.shots:
            for ship in fleet:
                if hit in ship:
                    print(f"Hit {hit} is covered by the length-{len(ship)} ship")