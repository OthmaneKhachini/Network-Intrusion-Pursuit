"""
attacker.py
Search algorithms the ATTACKER can use to find a path to the target.
Every function has the same interface:

        path, cost, expanded = algorithm(net, start=None)

path     : list of positions from start to target (None if unreachable)
cost     : total vulnerability cost of the path (None if unreachable)
expanded : number of nodes expanded (used in the experiments)

Neighbour order (used by BFS, DFS and for tie-breaking): up, down, left, right.
"""
import heapq
from collections import deque


# ----------------------------------------------------------------------
# Heuristics
# ----------------------------------------------------------------------
def manhattan(a, b):
    """Number of remaining steps (at best). Admissible when every step costs >= 1."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def path_cost(net, path):
    if not path:
        return None
    return sum(net.step_cost(p) for p in path[1:])


def _rebuild(came_from, cur):
    path = []
    while cur is not None:
        path.append(cur)
        cur = came_from[cur]
    return path[::-1]


# ----------------------------------------------------------------------
# 1. Breadth-First Search (ignores costs, fewest steps)
# ----------------------------------------------------------------------
def bfs(net, start=None):
    start = start or net.start
    frontier = deque([start])
    came_from = {start: None}
    expanded = 0
    while frontier:
        cur = frontier.popleft()
        expanded += 1
        if cur == net.target:
            path = _rebuild(came_from, cur)
            return path, path_cost(net, path), expanded
        for nxt in net.neighbors(cur):
            if nxt not in came_from:
                came_from[nxt] = cur
                frontier.append(nxt)
    return None, None, expanded


# ----------------------------------------------------------------------
# 2. Depth-First Search (textbook version: a node is marked visited when it is
#    EXPANDED, neighbours are explored in the order up, down, left, right)
# ----------------------------------------------------------------------
def dfs(net, start=None):
    start = start or net.start
    stack = [(start, None)]
    came_from = {}
    expanded = 0
    while stack:
        cur, parent = stack.pop()
        if cur in came_from:                     # already expanded
            continue
        came_from[cur] = parent
        expanded += 1
        if cur == net.target:
            path = _rebuild(came_from, cur)
            return path, path_cost(net, path), expanded
        # push in reverse so that the FIRST neighbour is expanded first
        for nxt in reversed(list(net.neighbors(cur))):
            if nxt not in came_from:
                stack.append((nxt, cur))
    return None, None, expanded


# ----------------------------------------------------------------------
# 3-5. Best-first family: Dijkstra, A*, weighted A*, Greedy
#      priority = g(n) + w * h(n)          (greedy: h(n) only)
#      tie = "fifo" : equal priorities leave the heap in insertion order
#      tie = "h"    : equal priorities prefer the node with the smaller h
#                     (nodes closer to the target) - this makes A* much
#                     more effective when many nodes have the same f value
# ----------------------------------------------------------------------
def _best_first(net, start, use_g, weight, hfun, tie):
    start = start or net.start
    target = net.target
    counter = 0
    h0 = hfun(start, target)
    frontier = [(weight * h0, h0 if tie == "h" else 0, counter, 0, start)]
    came_from = {start: None}
    best_g = {start: 0}
    closed = set()
    expanded = 0
    while frontier:
        _, _, _, g, cur = heapq.heappop(frontier)
        if cur in closed:
            continue
        closed.add(cur)
        expanded += 1
        if cur == target:
            path = _rebuild(came_from, cur)
            return path, path_cost(net, path), expanded
        for nxt in net.neighbors(cur):
            if nxt in closed:
                continue
            new_g = g + net.step_cost(nxt)
            if not use_g and nxt in came_from:      # greedy: first discovery only
                continue
            if nxt not in best_g or new_g < best_g[nxt]:
                best_g[nxt] = new_g
                came_from[nxt] = cur
                counter += 1
                h = hfun(nxt, target)
                prio = (new_g if use_g else 0) + weight * h
                heapq.heappush(frontier, (prio, h if tie == "h" else 0, counter, new_g, nxt))
    return None, None, expanded


def dijkstra(net, start=None):
    """Uniform-cost search: cheapest path, no heuristic (h = 0)."""
    return _best_first(net, start, True, 0, manhattan, "fifo")


def astar(net, start=None):
    """A*: cheapest path with heuristic h = c_min x Manhattan distance, where c_min
    is the cheapest node of the network (admissible and consistent). Ties are
    broken in favour of nodes that are closer to the target."""
    c = net.min_cost()
    return _best_first(net, start, True, 1, lambda a, b: c * manhattan(a, b), "h")


def astar_manhattan(net, start=None, tie="h"):
    """A* with the plain Manhattan distance (c_min = 1). tie='fifo' reproduces the
    first version of this project (used in the tie-breaking experiment)."""
    return _best_first(net, start, True, 1, manhattan, tie)


def weighted_astar(net, start=None, w=1.0):
    """Weighted A*: f = g + w*h. With a consistent h the cost is at most w x optimal;
    w > 1 is faster but no longer optimal (inadmissible heuristic)."""
    return _best_first(net, start, True, w, manhattan, "h")


def astar_x3(net, start=None):
    """Kept for compatibility: weighted A* with w = 3."""
    return weighted_astar(net, start, 3.0)


def greedy(net, start=None):
    """Greedy best-first: follows the heuristic only, fast but not optimal."""
    return _best_first(net, start, False, 1, manhattan, "fifo")


# name -> function, used by the GUI and the experiments
ALGORITHMS = {
    "BFS": bfs,
    "DFS": dfs,
    "Dijkstra": dijkstra,
    "A*": astar,
    "Greedy": greedy,
}


def shortest_cost(net, start):
    """Cheapest cost from start to target (None if unreachable)."""
    _, cost, _ = astar(net, start)
    return cost
