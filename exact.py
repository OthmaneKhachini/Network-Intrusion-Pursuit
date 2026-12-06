"""
exact.py
EXACT solution of the defender's static problem ("shortest-path node interdiction"):
choose k nodes to block so that the attacker's cheapest path becomes as expensive
as possible, while the target stays reachable. The problem is NP-hard in general,
so we only solve it by brute force on small grids. It is used as a benchmark to
measure how far the Minimax defender is from the true optimum.
"""
from itertools import combinations

from attacker import shortest_cost


def exact_interdiction(net, k, pos=None):
    """Returns (best_cost, best_cells) over all sets of k legal cells."""
    pos = pos or net.start
    saved = set(net.firewalls)
    cells = [(r, c) for r in range(net.size) for c in range(net.size)
             if (r, c) not in (pos, net.start, net.target) and (r, c) not in saved]
    best_cost, best_set = shortest_cost(net, pos), ()
    for combo in combinations(cells, k):
        net.firewalls = saved | set(combo)
        if not net.is_reachable(pos):
            continue
        cost = shortest_cost(net, pos)
        if cost > best_cost:
            best_cost, best_set = cost, combo
    net.firewalls = saved
    return best_cost, best_set
