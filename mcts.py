"""
mcts.py
A Monte Carlo Tree Search (UCT) defender, used as a COMPARISON for Minimax.

Because the attacker (an A*-type searcher that replans every turn) is deterministic,
the search tree only contains the defender's decisions:
    node  = (attacker position, firewalls, firewalls left, cost spent)
    edge  = place firewall on a cell of the attacker's cheapest path, or pass,
            followed by one attacker step
Reward (0..1): 1.0 if the defender wins (cost spent > detection limit), otherwise
the fraction spent/limit, which gives the search a gradient.
Rollouts place the remaining firewalls at random on the attacker's current path
(without moving the attacker) and score the projected total cost.
"""
import math
import random

from attacker import astar, shortest_cost


class _Node:
    __slots__ = ("pos", "fw", "fw_left", "spent", "parent", "action",
                 "children", "untried", "visits", "reward", "final")

    def __init__(self, pos, fw, fw_left, spent, parent=None, action=None):
        self.pos, self.fw, self.fw_left, self.spent = pos, fw, fw_left, spent
        self.parent, self.action = parent, action
        self.children, self.untried = [], None
        self.visits, self.reward, self.final = 0, 0.0, None


def _reward(total, limit):
    return 1.0 if total > limit else total / limit


def _legal_path_cells(net, pos):
    path = astar(net, pos)[0] or []
    cells = []
    for c in path[1:-1]:
        if c in net.firewalls or c == net.start:
            continue
        net.firewalls.add(c)
        ok = net.is_reachable(pos)
        net.firewalls.discard(c)
        if ok:
            cells.append(c)
    return cells


class MCTSDefender:
    def __init__(self, simulations=100, c=0.7, seed=0):
        self.simulations, self.c = simulations, c
        self.rng = random.Random(seed)
        self.name = f"MCTS {simulations}"

    # one step of the game: defender action, then the attacker replans and moves
    def _advance(self, sim, node, action, limit):
        fw = node.fw | {action} if action is not None else node.fw
        fw_left = node.fw_left - (1 if action is not None else 0)
        sim.firewalls = set(fw)
        path = astar(sim, node.pos)[0]
        pos, spent = node.pos, node.spent
        if path and len(path) > 1:
            pos = path[1]
            spent += sim.step_cost(pos)
        child = _Node(pos, fw, fw_left, spent, node, action)
        if spent > limit:
            child.final = 1.0
        elif pos == sim.target:
            child.final = min(0.99, spent / limit)
        return child

    def _rollout(self, sim, node, limit):
        sim.firewalls = set(node.fw)
        for _ in range(node.fw_left):
            cells = _legal_path_cells(sim, node.pos)
            if not cells:
                break
            sim.firewalls.add(self.rng.choice(cells))
        rem = shortest_cost(sim, node.pos)
        return 1.0 if rem is None else _reward(node.spent + rem, limit)

    def choose(self, game):
        stats = {"nodes": 0, "evals": 0, "cache_hits": 0, "pruned": 0}
        if game.fw_left <= 0:
            return None, stats
        sim = game.net.copy()
        limit = game.limit
        root = _Node(game.pos, frozenset(game.net.firewalls), game.fw_left, game.spent)
        for _ in range(self.simulations):
            node = root
            # 1. selection
            while node.final is None and node.untried is not None and not node.untried and node.children:
                parent_n = math.log(node.visits + 1)
                node = max(node.children, key=lambda ch: ch.reward / ch.visits
                           + self.c * math.sqrt(parent_n / ch.visits))
            # 2. expansion
            if node.final is None:
                if node.untried is None:
                    sim.firewalls = set(node.fw)
                    node.untried = ([None] + _legal_path_cells(sim, node.pos)
                                    if node.fw_left > 0 else [None])
                    self.rng.shuffle(node.untried)
                if node.untried:
                    action = node.untried.pop()
                    child = self._advance(sim, node, action, limit)
                    node.children.append(child)
                    node = child
            # 3. rollout / terminal value
            if node.final is not None:
                value = node.final
            elif node.fw_left == 0:                    # no firewall left: exact value
                sim.firewalls = set(node.fw)
                rem = shortest_cost(sim, node.pos)
                value = 1.0 if rem is None else _reward(node.spent + rem, limit)
            else:
                value = self._rollout(sim, node, limit)
            # 4. back-propagation
            while node is not None:
                node.visits += 1
                node.reward += value
                node = node.parent
            stats["nodes"] += 1
        best = max(root.children, key=lambda ch: ch.visits)
        stats["value"] = best.reward / best.visits
        return best.action, stats
