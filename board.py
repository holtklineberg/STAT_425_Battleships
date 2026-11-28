import random

SHIP_SIZES = [5, 4, 3, 3, 2]
EDGE_WEIGHTS = [2, 2, 1, 1, 1, 1, 1, 1, 2, 2] 
#EDGE_WEIGHTS are weights for rows and columns to favor edge placements in first/last 2 rows/columns. 
#They'll be twice as likely to be chosen compared to the middle rows/columns.
    

class Board:
    """
    Representing the Game Board for Battleship.
    Will have ships of length 5, 4, 3, 3, and 2.
    """   

    def __init__(self, rng=random.Random(), edge_placement=False):
        """
        Constuctor for the Batlleship Board. It initializes the ships and shot tracker.
        rng: random number generator used for ship placement. This allows for reproducibility in tests.
        edge_placement: if True, ships will be placed with a bias towards the edges of the board. If False, ships will be placed randomly.
        """
        if edge_placement:
            self.ships = self.edge_placement(rng)
        else:
            self.ships = self.random_placement(rng)
        self.shots = {} #hashmap. Key: (row, col), Value: (hit/miss, sunk_length). 
        #sunk_length is 0 in self.shots if not sunk, otherwise it's the length of the ship that was sunk.

    @staticmethod
    def place_ships(self, rng, row_weights=None, col_weights=None):
        """
        Places ships on the board based on the given weights for rows and columns.
        rng: random number generator used for ship placement.
        row_weights: weights for each row (0-9) to influence ship placement. If None, all rows are equally likely.
        col_weights: weights for each column (0-9) to influence ship placement. If None, all columns are equally likely.
        Returns a list of ships, where each ship is represented as a dictionary with its coordinates, remaining cells, hit cells, length, and sunk status.
        """
        
        occupied = set() #set tracking all cells that are occupied by ships
        ships = []
        for size in SHIP_SIZES:
            while True:
                if rng.random() < 0.5:    # horizontal
                    row = rng.choices(range(10), weights=row_weights)[0]
                    col = rng.randint(0, 10 - size) #starting col must be such that the ship fits in the 10x10 grid
                    cells = [(row, col + i) for i in range(size)]
                else:                      # vertical
                    row = rng.randint(0, 10 - size) #same logic as above, but for rows when a ship is placed vertically
                    col = rng.choices(range(10), weights=col_weights)[0]
                    cells = [(row + i, col) for i in range(size)]
                if occupied.isdisjoint(cells):
                    occupied.update(cells) #add the cells of the ship to the occupied set
                    ships.append({
                        "remaining": set(cells), #remaining cells of the ship that haven't been hit yet
                        "hit": set(), #cells of the ship that have been hit. initially empty
                        "length": size,
                        "sunk": False,
                    })
                    break
        return ships

    @staticmethod
    def random_placement(rng):
        """
        Places ships randomly on the board without any bias towards edges or center.
        rng: random number generator used for ship placement.
        Calls on place_ships to handle the actual placement logic."""
        return Board.place_ships(rng)

    @staticmethod
    def edge_placement(rng):
        """
        Places ships with a bias towards the edges of the board.
        rng: random number generator used for ship placement.
        Calls on place_ships to handle the actual placement logic, but provides weights that favor edge placements.
        """
        return Board.place_ships(rng, EDGE_WEIGHTS, EDGE_WEIGHTS)

    def fire(self, row, col):
        """
        Fires a shot at the specified coordinates (row, col).
        Returns a tuple (hit, sunk_length):
            Tells if a ship was hit, and indicates if a ship was sunk by outputting its length (0 if no ship was sunk).
        Raises an assertion error if the shot has already been fired at the specified coordinates.
        """
        assert (row, col) not in self.shots, "repeat shot" #can't fire at the same cell twice. Should be accounted for in bayesian prediction logic, but this is a safeguard.
        hit = False
        sunk_length = 0 #sunk_length is 0 if no ship was sunk, otherwise it's the length of the ship that was sunk.
        for ship in self.ships:
            if (row, col) in ship["remaining"]:
                hit = True
                ship["remaining"].remove((row, col))
                ship["hit"].add((row, col))
                if not ship["remaining"]: #if the ship has no remaining cells, it has been sunk
                    ship["sunk"] = True
                    sunk_length = ship["length"]
                break                    # a cell belongs to at most one ship
        self.shots[(row, col)] = (hit, sunk_length)
        return hit, sunk_length

    
    def all_ships_sunk(self):
        """
        Checks if all ships have been sunk.
        A ship is sunk if all its coordinates have been hit.
        """
        for ship in self.ships: #check each ship
            if not ship["sunk"]: #if any ship is not sunk, return False
                return False
        return True #if all ships are sunk, return True
