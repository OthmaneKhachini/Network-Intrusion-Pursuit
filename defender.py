"""
defender.py
The DEFENDER AI: Minimax with optional Alpha-Beta pruning.

Game model (turn based)
    defender turn : place ONE firewall (a blocked node), or pass
    attacker turn : move ONE step to a neighbouring free node

Evaluation function (seen from the defender)
    projected(state) = cost already paid by the attacker (spent)
                     + cheapest remaining path cost to the target (A*)
    The defender is MAX (wants the attacker's projected total cost to be high),
    the attacker is MIN (wants it to be low).

    Terminal-aware evaluation: when the detection limit is known, a state whose
    projected cost is already ABOVE the limit is a proven win for the defender
    (a rational attacker cannot get cheaper than the shortest path), so it gets the
    constant value WIN and the search stops looking for anything better.

Search improvements
    * candidate firewalls: only cells on the attacker's cheapest path (blocking any
      other cell cannot raise the shortest-path cost); the best `top_k` by a
      one-ply evaluation are kept, best first (move ordering)
    * evaluation cache: the shortest-path cost of the same (position, firewalls)
      state is computed only once per decision
    * optional iterative deepening with a time limit
"""
import random
import time

from attacker import astar, shortest_cost

INF = 10 ** 6          # "unreachable"
WIN = 10 ** 5          # proven win for the defender (projected cost > detection limit)
_MISSING = object()


class SearchTimeout(Exception):
    pass


class _Ctx:
    """Everything one search needs (settings + caches + counters)."""

    def __init__(self, net, limit, use_ab, top_k, mode, ordering, use_cache,
                 use_terminal):
        self.net = net
        self.limit = limit
        self.use_ab = use_ab
        self.top_k = top_k
        self.mode = mode
        self.ordering = ordering
        self.use_cache = use_cache
        self.use_terminal = use_terminal and limit is not None
        self.deadline = None
        self.sp_cache = {}
        self.cand_cache = {}
        self.stats = {"nodes": 0, "evals": 0, "cache_hits": 0, "pruned": 0}


def remaining_cost(ctx, pos):
    """Cheapest remaining cost from pos to the target (None if unreachable)."""
    if ctx.use_cache:
        key = (pos, frozenset(ctx.net.firewalls))
        hit = ctx.sp_cache.get(key, _MISSING)
        if hit is not _MISSING:
            ctx.stats["cache_hits"] += 1
            return hit
    ctx.stats["evals"] += 1
    cost = shortest_cost(ctx.net, pos)
    if ctx.use_cache:
        ctx.sp_cache[key] = cost
    return cost


def evaluate(ctx, pos, spent):
    rem = remaining_cost(ctx, pos)
    if rem is None:
        return INF
    total = spent + rem
    if ctx.use_terminal and total > ctx.limit:
        return WIN
    return total


def candidate_firewalls(ctx, pos):
    """Legal firewall cells that can matter, best first (cached per state)."""
    net = ctx.net
    key = (pos, frozenset(net.firewalls))
    if ctx.use_cache and key in ctx.cand_cache:
        return ctx.cand_cache[key]
    ctx.stats["evals"] += 1
    path, _, _ = astar(net, pos)
    if not path:
        return []
    cells = set(path[1:-1])
    if ctx.mode == "path+neighbors":                 # first version of the project
        for p in path[1:-1]:
            cells.update(net.neighbors(p))
    cells.discard(pos)
    cells.discard(net.target)
    cells.discard(net.start)

    scored = []
    for c in sorted(cells):
        if c in net.firewalls:
            continue
        net.firewalls.add(c)
        if net.is_reachable(pos):                    # the network must stay connected
            scored.append((remaining_cost(ctx, pos), c))
        net.firewalls.discard(c)
    scored.sort(key=lambda t: (-t[0], t[1]))         # most damaging first
    result = [c for _, c in scored[:ctx.top_k]]
    if not ctx.ordering:                             # ablation: same set, no ordering
        result.sort()
    if ctx.use_cache:
        ctx.cand_cache[key] = result
    return result


def _attacker_moves(net, pos):
    """Attacker moves ordered by promise (cheap and close to target first)."""
    moves = list(net.neighbors(pos))
    moves.sort(key=lambda n: (net.step_cost(n) + abs(n[0] - net.target[0]) + abs(n[1] - net.target[1]), n))
    return moves


def minimax(ctx, pos, spent, fw_left, depth, is_max, alpha, beta):
    """Value of a state. net.firewalls is changed temporarily and always restored."""
    if ctx.deadline is not None and time.perf_counter() > ctx.deadline:
        raise SearchTimeout()
    net = ctx.net
    ctx.stats["nodes"] += 1
    if depth == 0 or pos == net.target:
        return evaluate(ctx, pos, spent)

    if is_max:                                        # defender: place a firewall
        moves = candidate_firewalls(ctx, pos) if fw_left > 0 else []
        if not moves:                                 # nothing to place -> pass
            return minimax(ctx, pos, spent, fw_left, depth - 1, False, alpha, beta)
        value = -INF * 10
        for cell in moves:
            net.firewalls.add(cell)
            try:
                v = minimax(ctx, pos, spent, fw_left - 1, depth - 1, False, alpha, beta)
            finally:
                net.firewalls.discard(cell)
            value = max(value, v)
            if ctx.use_terminal and value >= WIN:     # proven win: nothing is better
                break
            if ctx.use_ab:
                alpha = max(alpha, value)
                if alpha >= beta:
                    ctx.stats["pruned"] += 1
                    break
        return value

    moves = _attacker_moves(net, pos)                 # attacker: move one step
    if not moves:
        return INF
    value = INF * 10
    for nxt in moves:
        v = minimax(ctx, nxt, spent + net.step_cost(nxt), fw_left, depth - 1, True, alpha, beta)
        value = min(value, v)
        if ctx.use_ab:
            beta = min(beta, value)
            if alpha >= beta:
                ctx.stats["pruned"] += 1
                break
    return value


def _search_root(ctx, pos, spent, fw_left, depth, first=None):
    net = ctx.net
    moves = candidate_firewalls(ctx, pos)
    if not moves:
        return None, None
    if first in moves:                                # principal variation first
        moves = [first] + [m for m in moves if m != first]
    best_cell, best_val = None, -INF * 10
    alpha, beta = -INF * 10, INF * 10
    for cell in moves:
        net.firewalls.add(cell)
        try:
            v = minimax(ctx, pos, spent, fw_left - 1, depth - 1, False, alpha, beta)
        finally:
            net.firewalls.discard(cell)
        if v > best_val:
            best_val, best_cell = v, cell
        if ctx.use_terminal and best_val >= WIN:
            break
        if ctx.use_ab:
            alpha = max(alpha, best_val)
    return best_cell, best_val


def choose_firewall(net, pos, spent, fw_left, depth=2, use_ab=True, top_k=8,
                    limit=None, mode="path", ordering=True, use_cache=True,
                    use_terminal=True, time_limit=None):
    """Root of the search. Returns (best_cell or None, stats).
    depth      = number of plies (1 = my firewall; 2 = + attacker reply; 3 = + 2nd firewall)
    limit      = detection limit (enables the terminal-aware evaluation)
    time_limit = seconds; if given, iterative deepening 1..depth is used and the
                 result of the deepest COMPLETED depth is returned."""
    ctx = _Ctx(net, limit, use_ab, top_k, mode, ordering, use_cache, use_terminal)
    stats = ctx.stats
    stats["depth"] = 0
    if fw_left <= 0:
        return None, stats
    saved = set(net.firewalls)

    if time_limit is None:
        cell, val = _search_root(ctx, pos, spent, fw_left, depth)
        stats["depth"] = depth
        if val is not None:
            stats["value"] = val
        return cell, stats

    start = time.perf_counter()
    best_cell, best_val = None, None
    for d in range(1, depth + 1):
        ctx.deadline = None if d == 1 else start + time_limit
        try:
            cell, val = _search_root(ctx, pos, spent, fw_left, d, first=best_cell)
        except SearchTimeout:
            net.firewalls.clear()
            net.firewalls.update(saved)
            break
        best_cell, best_val = cell, val
        stats["depth"] = d
        if time.perf_counter() - start > time_limit:
            break
    if best_val is not None:
        stats["value"] = best_val
    return best_cell, stats


# ----------------------------------------------------------------------
# Defender "policies": objects with  choose(game) -> (cell or None, stats)
# ----------------------------------------------------------------------
def _blank_stats():
    return {"nodes": 0, "evals": 0, "cache_hits": 0, "pruned": 0}


class MinimaxDefender:
    def __init__(self, depth=3, use_ab=True, top_k=8, **options):
        self.depth, self.use_ab, self.top_k, self.options = depth, use_ab, top_k, options
        self.name = f"Minimax d{depth}"

    def choose(self, game):
        return choose_firewall(game.net, game.pos, game.spent, game.fw_left,
                               self.depth, self.use_ab, self.top_k,
                               limit=game.limit, **self.options)


class RandomDefender:
    """Baseline: a random legal cell on the attacker's current cheapest path."""

    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.name = "Random"

    def choose(self, game):
        stats = _blank_stats()
        if game.fw_left <= 0:
            return None, stats
        path = astar(game.net, game.pos)[0] or []
        cells = [c for c in path[1:-1] if game.can_place(c)]
        return (self.rng.choice(cells) if cells else None), stats
