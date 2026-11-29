import random


class OpponentBoard:
    def __init__(self, ships, size=10):
        self.size = size
        self.ships = [tuple(ship) for ship in ships]
        self.shots = {}

    def fire(self, row, col):
        cell = (row, col)

        if not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError("Shot is outside the board.")
        if cell in self.shots:
            raise ValueError("You already fired at this cell.")

        result = ("miss", None)

        for ship in self.ships:
            if cell in ship:
                other_cells = set(ship) - {cell}

                if other_cells.issubset(self.shots):
                    result = ("sunk", len(ship))
                else:
                    result = ("hit", None)
                break

        self.shots[cell] = result
        return result

    def report_board(self, reveal=False):
        grid = [["." for col in range(self.size)] for row in range(self.size)]

        if reveal:
            for ship in self.ships:
                for row, col in ship:
                    grid[row][col] = "S"

        for (row, col), (outcome, _) in self.shots.items():
            grid[row][col] = "o" if outcome == "miss" else "X"

        return grid


def generate_ships():
    lengths = (5, 4, 3, 3, 2)

    while True:
        ships = []
        occupied = set()

        for length in lengths:
            starts = 10 - length + 1
            u_direction = random.random()
            u_row = random.random()
            u_col = random.random()

            if u_direction < 0.5:
                row = int(10 * u_row)
                col = int(starts * u_col)
                ship = [(row, col + i) for i in range(length)]
            else:
                row = int(starts * u_row)
                col = int(10 * u_col)
                ship = [(row + i, col) for i in range(length)]

            if occupied.intersection(ship):
                break

            ships.append(ship)
            occupied.update(ship)

        if len(ships) == len(lengths):
            return ships


def play_random(board):
    cells = [(row, col) for row in range(10) for col in range(10)]
    random.shuffle(cells)

    hits = 0
    for shots, (row, col) in enumerate(cells, start=1):
        outcome, _ = board.fire(row, col)

        if outcome in ("hit", "sunk"):
            hits += 1
            if hits == 17:
                return shots


if __name__ == "__main__":
    random.seed(425)

    total_shots = 0
    for game in range(1000):
        board = OpponentBoard(generate_ships())
        total_shots += play_random(board)

    print("Average shots over 1000 games:", total_shots / 1000)