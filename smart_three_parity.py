import random

def target_queue(board,rng=None):
    """Decides the initial grids to target. Adds elements a row at a time then shuffles them."""
    if rng is None:
        rng = random
    start = rng.randint(0,2) #Decides column of starting grid in first row
    U = rng.random() #U(0,1) to decide direction of diagonals when building out grid
    row = 0
    setA = set() # "Red" Cells/Grids to shoot at
    setB = set() # "Black" Cells/Grids to shoot at
    if U<0.5: #Move top left -> bottom right
        while row < board.size:
            col = start
            while col < board.size:
                if (row+col)%2 == 0:
                    setA.add((row,col))
                else:
                    setB.add((row,col))
                col +=3
            row +=1
            if start == 2:
                start = 0
            else:
                start +=1
    else: #move bottom right -> top left if U >=.5
        while row < board.size:
            col = start
            while col < board.size:
                if (row + col)%2 == 0:
                    setA.add((row,col))
                else:
                    setB.add((row,col))
                col +=3
            row +=1
            if start == 0:
                start = 2
            else:
                start -=1
    return setA, setB #shots should be randomized according to article. Moving in a pattern is predictable

def play_three_parity(board,rng = None):
    """Implements/Plays the Smart 3-Parity Strategy to completion.
    This is a near-optimal and intuitive strategy for players to learn"""
    from hunt import clear_sunk_hits #uses similar strategy to chase hits when they occur
    if rng is None:
        rng = random
    setA, setB = target_queue(board, rng)
    untried = {
            (row, col)
            for row in range(board.size)
            for col in range(board.size)
        }
    unsunk_ships = [5,4,3,3,2]
    active_hits = set()
    
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    first_sink_U = rng.random()
    first_sink_jump = (first_sink_U<=(1/3)) #After first three is sunk, jump to other set with 1/3 prob
    first_three_sunk = False

    starting_set_U = rng.random()
    start_A = starting_set_U<=0.5
    a_queue = list(setA)
    b_queue = list(setB)
    rng.shuffle(a_queue)
    rng.shuffle(b_queue)
    set_shot_counts = [0,0] #Claude helped organize this logic better. Whatever set has [1,1] will be first element

    hits = 0
    sets_k = { #used for final (sometimes necessary step) to get last ships
        (k, direction, offset): [
            (r, c) for r in range(board.size) for c in range(board.size)
            if ((c - r) if direction == 0 else (c + r)) % k == offset
        ]
        for k in (3, 4, 5)
        for direction in (0, 1)
        for offset in range(k)
    } #k-dimensional sets defined by Claude. All possible configs in both directions (topleft-bottom right and vice versa)
    big_set = None #cells of diagonal set being swept

    while hits <17:
        neighbors = set()
        line_ends = set()
        if active_hits:#used whenever we have a hit to chase, otherwise resort to hunting with 3-parity
            for row,col in active_hits:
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

        #hunting with 3-parity
        elif 3 in unsunk_ships:
            first, second = (a_queue, b_queue) if start_A else (b_queue, a_queue) #prioritize queues based on start_A variable
            shot = None
            for queue in (first, second):
                while queue: #make sure queues aren't lenght 0
                    cell = queue.pop()
                    if cell in untried and check_feasibility(cell, untried,3):
                        shot = cell
                        break
                if shot is not None:
                    break
            if shot is None:
                shot = rng.choice(sorted(untried)) #safety net

        #all 3s sank, hunt for the two on the color shot at more. break ties randomly
        elif 2 in unsunk_ships:
            if set_shot_counts[0] == set_shot_counts[1]:
                color = 0 if rng.random() <= .5 else 1 #U(0,1) decides which set to use when tiebreaker necessary
            else:
                color = 0 if set_shot_counts[0] > set_shot_counts[1] else 1 #pick set/color with more shots
            candidates = [cell for cell in untried
                          if (cell[0] + cell[1]) % 2 == color and check_two_feasibility(cell, untried)]#feasible grids in each region
            shot = rng.choice(sorted(candidates or untried))

        
                #only 4s and 5s are left: sweep the diagonal set with the fewest live cells
        else:
            smallest = min(unsunk_ships) #smallest remaining ship size
            def live(cell, length): #live cells are feasible for a ship with desired length to pass through
                return cell in untried and check_feasibility(cell, untried, length)
            if big_set is not None and not any(live(c, smallest) for c in big_set):
                big_set = None #finished this set, pick a new one

            if big_set is None:
                min_live = float('inf')
                best_sets = []
                for (k, direction, offset), cells in sets_k.items():
                    if k > smallest:
                        continue
                    count = sum(live(c, smallest) for c in cells)
                    if count == 0:
                        continue
                    if count < min_live:
                        min_live, best_sets = count, [cells]
                    elif count == min_live:
                        best_sets.append(cells)
                if best_sets:
                    rng.shuffle(best_sets)
                    big_set = best_sets.pop()

            candidates = [c for c in big_set if live(c, smallest)] if big_set else []
            if 4 in unsunk_ships and 5 in unsunk_ships: #include cells that could have either the 4 or the 5
                fives = [c for c in candidates if live(c, 5)]
                candidates = fives or candidates
            shot = rng.choice(sorted(candidates or untried))#fallback/safety if candidates empty


        if shot not in untried:
            continue
        #increment shot set counters for 2 shot strategy
        r,c = shot
        set_shot_counts[(r+c)%2] +=1
        untried.remove(shot)
        outcome, length = board.fire(*shot)
        if outcome=="miss":
            continue
        hits+=1
        active_hits.add(shot)
        if outcome=="sunk":
            clear_sunk_hits(active_hits,shot,length)
            unsunk_ships.remove(length)
            if length==3 and not first_three_sunk: #adjustments after first three-length sunk
                first_three_sunk = True
                if first_sink_jump:
                    start_A = not start_A
                

    return len(board.shots)

def check_feasibility(shot, untried,window_length):
    """Helps decide whether or not to fire at a grid. 
    Won't fire at grid on diagonal if a ship with length >=3 won't fit"""
    feasibility = False
    row,col = shot
    directions = range(-(window_length-1),1)
    for dr, dc in [(0,1),(1,0)]: #had help from Claude simplifying this function
        for start_pos in directions: #shift the start position of the ship
            window = [(row + (start_pos + j) * dr, col + (start_pos + j) * dc) for j in range(window_length)]
            if all(cell in untried for cell in window if cell != shot):
                feasibility = True
    return feasibility

def check_two_feasibility(shot,untried):
    """Checks if it makes sense to fire at a cell when looking for length-2 ship"""
    feasibile = False
    row,col = shot
    directions = [-1,0]
    for dr,dc in [(0,1),(1,0)]:
        for start_pos in directions:
            window = [(row + (start_pos + j) * dr, col + (start_pos + j) * dc) for j in range(2)]
            if all(cell in untried for cell in window if cell != shot):
                feasibile = True
    return feasibile

            
        





