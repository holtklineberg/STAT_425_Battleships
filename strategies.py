import random

class Strategy:
    """
    Battleship guessing strategies parent class.
    """

    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()

    def next_shot(self, shots):
        """
        Return the next (row, col) not already in shots to fire at
        """
        raise NotImplementedError #in case next_shot isn't defined in child class

    def observe(self, row, col, hit, sunk_length):
        """
        :)
        """
        pass


class RandomStrategy(Strategy):
    """
    Uniform randomly chosen shots.
    """

    def next_shot(self, shots):
        unshot = []
        for r in range(10):
            for c in range(10):
                if (r, c) not in shots:
                    unshot.append((r, c))
        return self.rng.choice(unshot)
