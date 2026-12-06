"""
game.py
Game rules and state. No graphics here, so the same class is used by the
GUI (main.py), by the tests and by the experiments.

Rules
  * The attacker starts at the top-left node and must reach the target
    server (bottom-right). Entering a node costs its vulnerability value.
  * The defender has a limited budget of firewalls (blocked nodes). A
    firewall may NOT disconnect the target completely (the business must
    keep running), and may not be put on the attacker, start or target.
  * Detection limit: if the attacker's total cost exceeds `limit`, the
    intrusion is detected and the DEFENDER wins.
  * If the attacker reaches the target with total cost <= limit, the
    ATTACKER wins.
  * Turn order: defender (place a firewall or pass), then attacker (one step).
"""
import math
import time

from network import Network
from attacker import ALGORITHMS, shortest_cost
import defender as dfn


class Game:
    def __init__(self, size=10, seed=None, firewalls=5, detect_factor=1.3):
        self.net = Network(size, seed)
        self.pos = self.net.start
        self.spent = 0
        self.steps = 0
        self.fw_left = firewalls
        self.fw_total = firewalls
        self.trail = [self.pos]
        self.turn = "defender"
        self.winner = None
        self.message = "Defender: place a firewall (or pass)."
        self.initial_cost = shortest_cost(self.net, self.pos)
        self.limit = math.ceil(self.initial_cost * detect_factor)
        # Safety net only: every step costs >= 1, so the detection limit always ends the
        # game first (limit < 3 N^2). It protects against future rule changes.
        self.max_steps = size * size * 3

    # ------------------------------------------------------------------
    # Defender actions
    # ------------------------------------------------------------------
    def can_place(self, cell):
        net = self.net
        if self.winner or self.turn != "defender" or self.fw_left <= 0:
            return False
        if not net.in_bounds(cell):
            return False
        if cell in net.firewalls or cell in (self.pos, net.start, net.target):
            return False
        net.firewalls.add(cell)
        ok = net.is_reachable(self.pos)
        net.firewalls.discard(cell)
        return ok

    def place_firewall(self, cell):
        if not self.can_place(cell):
            self.message = "Illegal firewall (blocked, occupied, or cuts the network)."
            return False
        self.net.firewalls.add(cell)
        self.fw_left -= 1
        self.turn = "attacker"
        self.message = f"Firewall placed at {cell}. Attacker's turn."
        return True

    def pass_defender(self):
        if self.winner or self.turn != "defender":
            return False
        self.turn = "attacker"
        self.message = "Defender passed. Attacker's turn."
        return True

    # ------------------------------------------------------------------
    # Attacker actions
    # ------------------------------------------------------------------
    def can_move(self, cell):
        return (not self.winner and self.turn == "attacker"
                and cell in set(self.net.neighbors(self.pos)))

    def move_attacker(self, cell):
        if not self.can_move(cell):
            self.message = "Illegal move."
            return False
        self.pos = cell
        self.spent += self.net.step_cost(cell)
        self.steps += 1
        self.trail.append(cell)
        self._check_winner()
        if not self.winner:
            self.turn = "defender"
            self.message = "Defender's turn."
        return True

    def _check_winner(self):
        if self.spent > self.limit:
            self.winner = "defender"
            self.message = "Intrusion DETECTED - defender wins!"
        elif self.pos == self.net.target:
            self.winner = "attacker"
            self.message = "Target compromised - attacker wins!"
        elif self.steps >= self.max_steps:
            self.winner = "defender"
            self.message = "Attacker ran out of time - defender wins!"

    # ------------------------------------------------------------------
    # AI turns
    # ------------------------------------------------------------------
    def ai_defender_turn(self, depth=2, use_ab=True, top_k=8, policy=None):
        """Defender AI acts (places a firewall or passes). Returns stats.
        `policy` = any object with choose(game) -> (cell or None, stats), e.g.
        MinimaxDefender, RandomDefender or MCTSDefender. Default: Minimax."""
        t0 = time.perf_counter()
        if policy is None:
            policy = dfn.MinimaxDefender(depth, use_ab, top_k)
        cell, stats = policy.choose(self)
        stats["time"] = time.perf_counter() - t0
        for key in ("nodes", "evals", "cache_hits", "pruned"):
            stats.setdefault(key, 0)
        if cell is None:
            self.pass_defender()
        else:
            self.place_firewall(cell)
        stats["cell"] = cell
        return stats

    def ai_attacker_turn(self, algo="A*"):
        """Attacker AI replans with the chosen algorithm and takes one step."""
        t0 = time.perf_counter()
        path, cost, expanded = ALGORITHMS[algo](self.net, self.pos)
        stats = {"time": time.perf_counter() - t0, "expanded": expanded,
                 "path": path, "cost": cost}
        if path and len(path) > 1:
            self.move_attacker(path[1])
        else:                                         # cannot happen (network stays connected)
            self.winner = "defender"
            self.message = "Attacker is stuck - defender wins!"
        return stats

    def play_ai_vs_ai(self, algo="A*", depth=2, use_ab=True, top_k=8, policy=None):
        """Run a whole game without graphics. Returns a result dictionary."""
        def_nodes = def_time = 0
        while not self.winner:
            if self.turn == "defender":
                s = self.ai_defender_turn(depth, use_ab, top_k, policy)
                def_nodes += s["nodes"]
                def_time += s["time"]
            else:
                self.ai_attacker_turn(algo)
        return {"winner": self.winner, "steps": self.steps, "spent": self.spent,
                "limit": self.limit, "initial_cost": self.initial_cost,
                "firewalls_used": self.fw_total - self.fw_left,
                "def_nodes": def_nodes, "def_time": def_time}


if __name__ == "__main__":
    g = Game(10, seed=1)
    print("limit:", g.limit, "initial optimal cost:", g.initial_cost)
    print(g.play_ai_vs_ai())
    print(g.net)
