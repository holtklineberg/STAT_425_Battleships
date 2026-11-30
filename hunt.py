import random


def play_hunt(board, rng=None):
    if rng is None:
        rng = random

    untried = {
        (row, col)
        for row in range(board.size)
        for col in range(board.size)
    }
    active_hits = set()
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    hits = 0

    while hits < 17:
        neighbors = set()
        line_ends = set()

        for row, col in active_hits:
            for dr, dc in directions:
                ahead = (row + dr, col + dc)
                behind = (row - dr, col - dc)

                if ahead in untried:
                    neighbors.add(ahead)
                    if behind in active_hits:
                        line_ends.add(ahead)

        if line_ends:
            choices = line_ends
        elif neighbors:
            choices = neighbors
        else:
            choices = untried

        shot = rng.choice(sorted(choices))
        untried.remove(shot)
        outcome, length = board.fire(*shot)

        if outcome == "miss":
            continue

        hits += 1
        active_hits.add(shot)

        if outcome == "sunk":
            clear_sunk_hits(active_hits, shot, length)

    return len(board.shots)


def clear_sunk_hits(active_hits, shot, length):
    """Retire hits that every possible placement of the sunk ship shares."""
    row, col = shot
    possible = []

    for dr, dc in [(0, 1), (1, 0)]:
        for offset in range(length):
            start_row = row - offset * dr
            start_col = col - offset * dc

            ship = {
                (start_row + i * dr, start_col + i * dc)
                for i in range(length)
            }

            if ship.issubset(active_hits):
                possible.append(ship)

    if possible:
        confirmed = set.intersection(*possible)
        active_hits.difference_update(confirmed)