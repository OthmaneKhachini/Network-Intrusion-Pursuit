"""
network.py
The computer network, modelled as an N x N grid.
Every node (cell) has a vulnerability cost from 1 to 5:
    1 = weakly protected server  (fast for the attacker to break into)
    5 = strongly protected server (slow to break into)
The attacker pays the cost of every node it ENTERS.
Firewalls placed by the defender are blocked nodes.
"""
import random
from collections import deque


class Network:
    def __init__(self, size=10, seed=None):
        self.size = size
        self.seed = seed
        rng = random.Random(seed)          # own generator -> same seed = same grid
        self.cost = [[rng.randint(1, 5) for _ in range(size)] for _ in range(size)]
        self.start = (0, 0)                # where the attacker enters the network
        self.target = (size - 1, size - 1)  # the "crown jewels" server
        self.cost[self.start[0]][self.start[1]] = 1
        self.cost[self.target[0]][self.target[1]] = 1
        self.firewalls = set()
        self._cmin = None                  # cache for min_cost()

    # ------------------------------------------------------------------
    def in_bounds(self, pos):
        return 0 <= pos[0] < self.size and 0 <= pos[1] < self.size

    def neighbors(self, pos):
        """Free (non-firewall) neighbours in 4 directions."""
        r, c = pos
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nxt = (r + dr, c + dc)
            if self.in_bounds(nxt) and nxt not in self.firewalls:
                yield nxt

    def step_cost(self, pos):
        """Cost for the attacker to enter node pos."""
        return self.cost[pos[0]][pos[1]]

    def set_costs(self, matrix):
        """Replace the cost matrix (used by experiments with other cost ranges)."""
        self.cost = [row[:] for row in matrix]
        self._cmin = None

    def min_cost(self):
        """Smallest cost of any node that can be entered (the start node is never
        entered). Every step costs at least this much, so c_min x Manhattan distance
        is an admissible AND consistent heuristic."""
        if self._cmin is None:
            self._cmin = min(self.cost[r][c] for r in range(self.size)
                             for c in range(self.size) if (r, c) != self.start)
        return self._cmin

    def is_reachable(self, src, dst=None):
        """True if dst (default: target) can be reached from src (plain BFS)."""
        dst = dst or self.target
        if src in self.firewalls:
            return False
        seen = {src}
        queue = deque([src])
        while queue:
            cur = queue.popleft()
            if cur == dst:
                return True
            for nxt in self.neighbors(cur):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return False

    def copy(self):
        """Independent copy (same costs, own firewall set)."""
        other = Network.__new__(Network)
        other.size = self.size
        other.seed = self.seed
        other.cost = self.cost          # costs never change, safe to share
        other._cmin = self._cmin
        other.start = self.start
        other.target = self.target
        other.firewalls = set(self.firewalls)
        return other

    def __str__(self):
        rows = []
        for r in range(self.size):
            row = []
            for c in range(self.size):
                if (r, c) == self.start:
                    row.append(" A")
                elif (r, c) == self.target:
                    row.append(" T")
                elif (r, c) in self.firewalls:
                    row.append(" #")
                else:
                    row.append(f" {self.cost[r][c]}")
            rows.append("".join(row))
        return "\n".join(rows)


if __name__ == "__main__":
    print(Network(8, seed=1))
