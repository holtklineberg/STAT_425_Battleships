import random

class OpponentBoard:
    def __init__(self, ships, size=10):
        self.size = size
        self.ships = [tuple(ship) for ship in ships]
        self.occupied = set()
        self.shots = {}

        for ship in self.ships:
            for row, col in ship:
                if not (0 <= row < size and 0 <= col < size):
                    raise ValueError(f"Ship cell {(row, col)} is outside the board.")
                if (row, col) in self.occupied:
                    raise ValueError(f"Ship cell {(row, col)} is used twice.")
                self.occupied.add((row, col))

    def fire(self, row, col):
        cell = (row, col)

        if not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError("Shot is outside the board.")
        if cell in self.shots:
            raise ValueError("You already fired at this cell.")

        result = "hit" if cell in self.occupied else "miss"
        self.shots[cell] = result
        return result

    def report_board(self, reveal=False):
        grid = [["." for col in range(self.size)] for row in range(self.size)]

        if reveal:
            for row, col in self.occupied:
                grid[row][col] = "S"

        for (row, col), result in self.shots.items():
            grid[row][col] = "X" if result == "hit" else "o"

        return grid
import random


def generate_ships():
    lengths = (5, 4, 3, 3, 2)

    while True:
        ships = []
        occupied = set()

        for length in lengths:
            starts = 10 - length + 1 # Calculate the number of starting positions for the ship
            u_direction = random.random() # Randomly choose horizontal or vertical
            u_row = random.random() # Randomly choose a row
            u_col = random.random() # Randomly choose a column

            if u_direction < 0.5:  # Horizontal
                row = int(10 * u_row)
                col = int(starts * u_col)
                ship = [(row, col + i) for i in range(length)]
            else:  # Vertical
                row = int(starts * u_row)
                col = int(10 * u_col)
                ship = [(row + i, col) for i in range(length)]

            if occupied.intersection(ship):
                break

            ships.append(ship)
            occupied.update(ship)

        if len(ships) == len(lengths):
            return ships