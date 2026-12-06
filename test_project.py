"""
test_project.py - automatic tests for the logic (no graphics needed).

Run:   python test_project.py
All lines should say "ok" at the end:  OK
"""
import unittest

import random

from network import Network
from attacker import (bfs, dfs, dijkstra, astar, greedy, ALGORITHMS, path_cost,
                      astar_manhattan, weighted_astar, shortest_cost)
from defender import choose_firewall, MinimaxDefender, RandomDefender, WIN
from mcts import MCTSDefender
from exact import exact_interdiction
from game import Game


def cost_net(size, seed, lo, hi):
    """Network whose node costs are drawn from lo..hi."""
    net = Network(size, seed)
    rng = random.Random(seed * 7 + 1)
    m = [[rng.randint(lo, hi) for _ in range(size)] for _ in range(size)]
    m[0][0] = m[-1][-1] = lo
    net.set_costs(m)
    return net


class TestNetwork(unittest.TestCase):
    def test_same_seed_same_network(self):
        self.assertEqual(Network(10, 5).cost, Network(10, 5).cost)

    def test_different_seed_different_network(self):
        self.assertNotEqual(Network(10, 5).cost, Network(10, 6).cost)

    def test_costs_in_range(self):
        net = Network(12, 3)
        self.assertTrue(all(1 <= c <= 5 for row in net.cost for c in row))

    def test_firewall_blocks_neighbour(self):
        net = Network(5, 1)
        net.firewalls.add((0, 1))
        self.assertNotIn((0, 1), list(net.neighbors((0, 0))))

    def test_corner_has_two_neighbours(self):
        self.assertEqual(len(list(Network(5, 1).neighbors((0, 0)))), 2)


class TestAttackerAlgorithms(unittest.TestCase):
    def test_all_algorithms_reach_target(self):
        net = Network(10, 2)
        for name, algo in ALGORITHMS.items():
            path, cost, _ = algo(net)
            self.assertIsNotNone(path, name)
            self.assertEqual(path[0], net.start, name)
            self.assertEqual(path[-1], net.target, name)
            self.assertEqual(cost, path_cost(net, path), name)

    def test_paths_are_valid_steps(self):
        net = Network(10, 4)
        for name, algo in ALGORITHMS.items():
            path, _, _ = algo(net)
            for a, b in zip(path, path[1:]):
                self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1, name)

    def test_astar_equals_dijkstra_cost(self):
        for seed in range(30):
            net = Network(15, seed)
            self.assertEqual(astar(net)[1], dijkstra(net)[1])

    def test_astar_expands_not_more_than_dijkstra(self):
        total_a = total_d = 0
        for seed in range(30):
            net = Network(15, seed)
            total_a += astar(net)[2]
            total_d += dijkstra(net)[2]
        self.assertLessEqual(total_a, total_d)

    def test_dijkstra_is_cheapest(self):
        for seed in range(20):
            net = Network(10, seed)
            best = dijkstra(net)[1]
            for name, algo in ALGORITHMS.items():
                self.assertGreaterEqual(algo(net)[1], best, name)

    def test_bfs_fewest_steps(self):
        net = Network(10, 7)
        self.assertEqual(len(bfs(net)[0]) - 1, 18)   # 9 + 9 moves on a 10x10 grid

    def test_known_small_case(self):
        # 2x2 grid, start (0,0), target (1,1)
        net = Network(2, 0)
        net.cost = [[1, 5], [2, 1]]
        self.assertEqual(dijkstra(net)[0], [(0, 0), (1, 0), (1, 1)])
        self.assertEqual(dijkstra(net)[1], 3)

    def test_unreachable_returns_none(self):
        net = Network(5, 1)
        net.firewalls.update({(0, 1), (1, 0)})       # attacker walled in
        for name, algo in ALGORITHMS.items():
            path, cost, _ = algo(net)
            self.assertIsNone(path, name)
            self.assertIsNone(cost, name)


class TestDefender(unittest.TestCase):
    def test_alphabeta_same_value_as_minimax(self):
        for seed in range(10):
            for depth in (1, 2, 3):
                g = Game(10, seed=seed)
                _, s1 = choose_firewall(g.net, g.pos, 0, 5, depth, use_ab=False)
                _, s2 = choose_firewall(g.net, g.pos, 0, 5, depth, use_ab=True)
                self.assertEqual(s1["value"], s2["value"])

    def test_alphabeta_visits_fewer_nodes(self):
        n1 = n2 = 0
        for seed in range(10):
            g = Game(10, seed=seed)
            n1 += choose_firewall(g.net, g.pos, 0, 5, 3, use_ab=False)[1]["nodes"]
            n2 += choose_firewall(g.net, g.pos, 0, 5, 3, use_ab=True)[1]["nodes"]
        self.assertLess(n2, n1)

    def test_search_restores_firewalls(self):
        g = Game(10, seed=3)
        g.net.firewalls.add((4, 4))
        before = set(g.net.firewalls)
        choose_firewall(g.net, g.pos, 0, 5, 3)
        self.assertEqual(g.net.firewalls, before)

    def test_never_disconnects_network(self):
        for seed in range(10):
            g = Game(10, seed=seed)
            g.play_ai_vs_ai("A*", depth=2)
            self.assertTrue(g.net.is_reachable(g.net.start) or g.winner)

    def test_no_move_without_firewalls(self):
        g = Game(10, seed=1, firewalls=0)
        cell, _ = choose_firewall(g.net, g.pos, 0, 0, 2)
        self.assertIsNone(cell)


class TestGame(unittest.TestCase):
    def test_ai_vs_ai_terminates_with_winner(self):
        for seed in range(5):
            for algo in ALGORITHMS:
                r = Game(10, seed=seed).play_ai_vs_ai(algo, depth=2)
                self.assertIn(r["winner"], ("attacker", "defender"))

    def test_illegal_firewall_rejected(self):
        g = Game(10, seed=1)
        self.assertFalse(g.place_firewall(g.net.target))
        self.assertFalse(g.place_firewall(g.pos))
        self.assertFalse(g.place_firewall((50, 50)))

    def test_cannot_cut_network(self):
        g = Game(5, seed=1)
        g.net.firewalls.add((0, 1))
        self.assertFalse(g.place_firewall((1, 0)))   # would wall the attacker in

    def test_firewall_budget_used_up(self):
        g = Game(10, seed=1, firewalls=1)
        self.assertTrue(g.place_firewall((5, 5)))
        g.turn = "defender"
        self.assertFalse(g.place_firewall((6, 6)))

    def test_turn_order(self):
        g = Game(10, seed=1)
        self.assertEqual(g.turn, "defender")
        g.pass_defender()
        self.assertEqual(g.turn, "attacker")
        g.move_attacker((0, 1))
        self.assertEqual(g.turn, "defender")

    def test_detection_limit(self):
        g = Game(10, seed=1, detect_factor=0.5)      # impossible budget
        g.turn = "attacker"
        g.move_attacker(next(iter(g.net.neighbors(g.pos))))
        r = g.play_ai_vs_ai("A*", depth=1)
        self.assertEqual(r["winner"], "defender")

    def test_attacker_wins_with_no_defender_and_loose_limit(self):
        g = Game(10, seed=1, firewalls=0, detect_factor=1.5)
        self.assertEqual(g.play_ai_vs_ai("A*")["winner"], "attacker")


class TestNewAlgorithms(unittest.TestCase):
    def test_true_dfs_valid_and_expands_each_node_once(self):
        for seed in range(10):
            net = Network(12, seed)
            path, cost, expanded = dfs(net)
            self.assertEqual(path[0], net.start)
            self.assertEqual(path[-1], net.target)
            self.assertLessEqual(expanded, net.size ** 2)
            self.assertEqual(len(path), len(set(path)))          # no node twice

    def test_weighted_astar_respects_bound(self):
        for w in (1.0, 1.5, 2.0, 3.0, 5.0):
            for seed in range(15):
                net = Network(15, seed)
                opt = dijkstra(net)[1]
                cost = weighted_astar(net, None, w)[1]
                self.assertLessEqual(cost, w * opt + 1e-9, (w, seed))
                if w == 1.0:
                    self.assertEqual(cost, opt)

    def test_cmin_heuristic_is_admissible_and_stronger(self):
        total_d = total_a = 0
        for seed in range(20):
            net = cost_net(15, seed, 3, 5)                       # c_min = 3
            self.assertEqual(net.min_cost(), 3)
            d, a = dijkstra(net), astar(net)
            self.assertEqual(a[1], d[1])                         # still optimal
            total_d += d[2]
            total_a += a[2]
        self.assertLess(total_a, total_d)

    def test_tie_breaking_does_not_hurt(self):
        fifo = tie = 0
        for seed in range(30):
            net = Network(15, seed)
            fifo += astar_manhattan(net, None, "fifo")[2]
            tie += astar_manhattan(net, None, "h")[2]
            self.assertEqual(astar_manhattan(net, None, "h")[1], dijkstra(net)[1])
        self.assertLessEqual(tie, fifo)

    def test_uniform_costs_astar_is_much_better_than_dijkstra(self):
        net = cost_net(15, 1, 1, 1)
        self.assertLess(astar(net)[2] * 5, dijkstra(net)[2])

    def test_set_costs_resets_min_cost_cache(self):
        net = Network(6, 1)
        before = net.min_cost()
        net.set_costs([[4] * 6 for _ in range(6)])
        self.assertEqual(net.min_cost(), 4)
        self.assertNotEqual(before, 99)


class TestDefenderExtras(unittest.TestCase):
    def test_alphabeta_same_cell_as_minimax(self):
        for seed in range(20):
            for depth in (1, 2, 3):
                g = Game(10, seed=seed)
                c1, s1 = choose_firewall(g.net, g.pos, 0, 5, depth, use_ab=False)
                c2, s2 = choose_firewall(g.net, g.pos, 0, 5, depth, use_ab=True)
                self.assertEqual(c1, c2)
                self.assertEqual(s1["value"], s2["value"])

    def test_cache_does_not_change_the_decision(self):
        for seed in range(15):
            g = Game(10, seed=seed)
            a = choose_firewall(g.net, g.pos, 0, 5, 3, use_cache=True)
            b = choose_firewall(g.net, g.pos, 0, 5, 3, use_cache=False)
            self.assertEqual(a[0], b[0])
            self.assertEqual(a[1]["value"], b[1]["value"])
            self.assertLess(a[1]["evals"], b[1]["evals"])

    def test_depth1_and_depth2_are_equivalent(self):
        """Documented property: with a shortest-path evaluation the attacker's reply
        cannot change the value, so depth 2 gives the same decision as depth 1."""
        for seed in range(20):
            g = Game(10, seed=seed)
            c1, s1 = choose_firewall(g.net, g.pos, 0, 5, 1)
            c2, s2 = choose_firewall(g.net, g.pos, 0, 5, 2)
            self.assertEqual((c1, s1["value"]), (c2, s2["value"]))

    def test_terminal_value_means_projected_cost_over_limit(self):
        for seed in range(25):
            g = Game(10, seed=seed, detect_factor=1.15)
            cell, st = choose_firewall(g.net, g.pos, 0, 5, 1, limit=g.limit)
            g.net.firewalls.add(cell)
            projected = shortest_cost(g.net, g.pos)
            g.net.firewalls.discard(cell)
            self.assertEqual(st["value"] >= WIN, projected > g.limit, seed)

    def test_iterative_deepening(self):
        g = Game(10, seed=3)
        before = set(g.net.firewalls)
        cell, st = choose_firewall(g.net, g.pos, 0, 5, 3, time_limit=30)
        self.assertEqual(st["depth"], 3)
        self.assertEqual(g.net.firewalls, before)
        quick, st0 = choose_firewall(g.net, g.pos, 0, 5, 3, time_limit=0.0)
        self.assertGreaterEqual(st0["depth"], 1)
        self.assertEqual(g.net.firewalls, before)
        self.assertEqual(quick, choose_firewall(g.net, g.pos, 0, 5, st0["depth"])[0])

    def test_candidates_are_on_the_attackers_path(self):
        g = Game(10, seed=2)
        path = astar(g.net, g.pos)[0]
        from defender import _Ctx, candidate_firewalls
        ctx = _Ctx(g.net, None, True, 8, "path", True, True, True)
        for c in candidate_firewalls(ctx, g.pos):
            self.assertIn(c, path)

    def test_random_defender_is_legal_and_reproducible(self):
        results = []
        for _ in range(2):
            g = Game(10, seed=4)
            r = g.play_ai_vs_ai("A*", policy=RandomDefender(7))
            results.append((r["winner"], r["spent"], tuple(sorted(g.net.firewalls))))
            self.assertTrue(g.net.is_reachable(g.net.start) or g.winner)
        self.assertEqual(results[0], results[1])

    def test_mcts_legal_and_leaves_network_untouched(self):
        for seed in range(4):
            g = Game(10, seed=seed)
            g.net.firewalls.add((3, 3)) if g.net.is_reachable(g.pos) else None
            before = set(g.net.firewalls)
            cell, st = MCTSDefender(30, seed=seed).choose(g)
            self.assertEqual(g.net.firewalls, before)
            self.assertTrue(cell is None or g.can_place(cell))

    def test_mcts_plays_complete_games(self):
        r = Game(10, seed=1).play_ai_vs_ai("A*", policy=MCTSDefender(30, seed=1))
        self.assertIn(r["winner"], ("attacker", "defender"))

    def test_minimax_beats_random_defender(self):
        wins_mm = wins_rnd = 0
        for seed in range(30):
            wins_mm += Game(10, seed=seed).play_ai_vs_ai("A*", policy=MinimaxDefender(3))["winner"] == "defender"
            wins_rnd += Game(10, seed=seed).play_ai_vs_ai("A*", policy=RandomDefender(seed))["winner"] == "defender"
        self.assertGreater(wins_mm, wins_rnd)


class TestExact(unittest.TestCase):
    def test_exact_k1_equals_manual_search(self):
        net = Network(6, 2)
        base = shortest_cost(net, net.start)
        manual = base
        for r in range(6):
            for c in range(6):
                if (r, c) in (net.start, net.target):
                    continue
                net.firewalls = {(r, c)}
                if net.is_reachable(net.start):
                    manual = max(manual, shortest_cost(net, net.start))
        net.firewalls = set()
        self.assertEqual(exact_interdiction(net, 1)[0], manual)

    def test_exact_is_an_upper_bound_for_the_defender(self):
        for seed in range(6):
            net = Network(6, seed)
            best, cells = exact_interdiction(net, 2)
            self.assertEqual(net.firewalls, set())               # restored
            for depth in (1, 3):
                net.firewalls = set()
                for left in (2, 1):
                    cell, _ = choose_firewall(net, net.start, 0, left, depth)
                    if cell:
                        net.firewalls.add(cell)
                got = shortest_cost(net, net.start)
                net.firewalls = set()
                self.assertLessEqual(got, best)
            if cells:                                            # the optimum is reachable
                net.firewalls = set(cells)
                self.assertEqual(shortest_cost(net, net.start), best)
                net.firewalls = set()


class TestGameExtras(unittest.TestCase):
    def test_defender_stats_have_all_keys(self):
        g = Game(10, seed=1)
        st = g.ai_defender_turn(2)
        for key in ("nodes", "evals", "cache_hits", "pruned", "time", "cell"):
            self.assertIn(key, st)

    def test_game_with_policy_objects(self):
        for pol in (RandomDefender(1), MinimaxDefender(2)):
            r = Game(10, seed=2).play_ai_vs_ai("Dijkstra", policy=pol)
            self.assertIn(r["winner"], ("attacker", "defender"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
