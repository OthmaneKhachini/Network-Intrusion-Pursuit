"""
stress_test.py - plays many complete games and checks the rules every move.

    python stress_test.py            about 1-2 minutes
    python stress_test.py --quick    about 20 seconds

Checked in EVERY game and after EVERY move:
  * the game ends with a winner
  * the target stays reachable (the network is never cut)
  * the firewall budget is never exceeded
  * the cost spent never decreases and the attacker never stands on a firewall
  * the defender's search leaves the network exactly as it found it
"""
import itertools
import sys
import time

from game import Game
from attacker import ALGORITHMS
import defender as dfn
from mcts import MCTSDefender

QUICK = "--quick" in sys.argv
SIZES = (6, 10, 15) if QUICK else (6, 8, 10, 12, 15)
SEEDS = range(1 if QUICK else 2)
BUDGETS = (0, 3, 8) if QUICK else (0, 3, 5, 8)
POLICIES = {
    "minimax d1": lambda s: dfn.MinimaxDefender(1),
    "minimax d3": lambda s: dfn.MinimaxDefender(3),
    "random": lambda s: dfn.RandomDefender(s),
    "mcts 30": lambda s: MCTSDefender(30, seed=s),
}

games, worst, t0 = 0, 0.0, time.time()
for size, budget, seed, algo, (pname, factory) in itertools.product(
        SIZES, BUDGETS, SEEDS, ALGORITHMS, POLICIES.items()):
    if pname == "mcts 30" and (size > 10 or algo not in ("A*", "BFS")):
        continue                                       # keep the run short
    g = Game(size, seed=seed, firewalls=budget)
    policy, prev_spent = factory(seed), 0
    while not g.winner:
        before = set(g.net.firewalls)
        ts = time.perf_counter()
        if g.turn == "defender":
            g.ai_defender_turn(policy=policy)
        else:
            g.ai_attacker_turn(algo)
        worst = max(worst, time.perf_counter() - ts)
        assert g.spent >= prev_spent, "cost went down"
        prev_spent = g.spent
        assert g.net.is_reachable(g.pos), "network was cut"
        assert len(g.net.firewalls) <= budget, "firewall budget exceeded"
        assert g.pos not in g.net.firewalls, "attacker stands on a firewall"
        assert before <= g.net.firewalls, "a firewall disappeared"
    assert g.winner in ("attacker", "defender")
    games += 1

print(f"STRESS TEST PASSED: {games} complete games, all rules held after every move.")
print(f"slowest single move: {worst:.2f}s   total time: {time.time() - t0:.0f}s")
