"""
experiments.py
Runs ALL experiments of the report WITHOUT the graphical interface and saves
CSV files + charts (PNG) + run_info.txt in the folder  results/

    python experiments.py              full run  (about 10-15 minutes)
    python experiments.py --quick      small run (about 1-2 minutes, for testing)
    python experiments.py --no-mcts    skip the (slow) MCTS rows

Experiments
    1  attacker algorithms (BFS, DFS, Dijkstra, A*, Greedy)        nodes, time, optimality, std
    2  weighted A*: speed versus optimality (theoretical bound w x optimal)
    3  Minimax versus Alpha-Beta (+ ablations: ordering, cache, terminal-aware eval)
    4  complete games: Minimax depth 3 against every attacker algorithm
    5  defender strength: random, Minimax depth 1-4, MCTS (win rate + 95% CI + paired test)
    6  why is A* only slightly better than Dijkstra?  tie-breaking and cost range
    7  optimality gap: Minimax versus the EXACT best firewall placement (8x8 grids)
    8  sensitivity to the detection limit factor
"""
import csv
import math
import os
import platform
import random
import statistics
import sys
import time

import matplotlib
matplotlib.use("Agg")                    # no window needed, just save files
import matplotlib.pyplot as plt

from network import Network
from attacker import (ALGORITHMS, astar, astar_manhattan, dijkstra,
                      shortest_cost, weighted_astar)
from game import Game
from exact import exact_interdiction
import defender as dfn
import mcts

OUT = "results"
QUICK = "--quick" in sys.argv
NO_MCTS = "--no-mcts" in sys.argv
os.makedirs(OUT, exist_ok=True)

SEEDS = 10 if QUICK else 50                    # experiments 1, 2, 6
SIZES = [10, 20, 30] if QUICK else [10, 20, 30, 50]
GAMES = 20 if QUICK else 100                   # complete games (experiments 4, 5, 8)
GAMES_D4 = 10 if QUICK else 50                 # depth-4 defender is slower
GAMES_MCTS = 10 if QUICK else 30
STATES = 8 if QUICK else 30                    # experiment 3: networks (2 states each)
REPEATS = 1 if QUICK else 5                    # timing repeats (median is used)
GAP_NETS = {1: 5, 2: 5, 3: 0} if QUICK else {1: 30, 2: 30, 3: 10}
DEFAULT_FACTOR = 1.3


# ---------------------------------------------------------------- helpers
def save_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def wilson(k, n, z=1.96):
    """95% Wilson confidence interval (in %) for k successes out of n."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, 100 * (c - a) / d), min(100.0, 100 * (c + a) / d)


def mcnemar_p(only_a, only_b):
    """Exact two-sided McNemar p-value for paired win/loss outcomes."""
    n = only_a + only_b
    if n == 0:
        return 1.0
    k = min(only_a, only_b)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def std(xs):
    return statistics.pstdev(xs) if len(xs) > 1 else 0.0


def random_network(size, seed, wall_ratio=0.15):
    """Network with some random blocked nodes (so paths are not trivial)."""
    net = Network(size, seed)
    rng = random.Random(seed + 999)
    cells = [(r, c) for r in range(size) for c in range(size)
             if (r, c) not in (net.start, net.target)]
    for cell in rng.sample(cells, int(len(cells) * wall_ratio)):
        net.firewalls.add(cell)
    return net


def bar(title, labels, values, ylabel, fname, color="#4C78A8", errors=None):
    plt.figure(figsize=(6, 4))
    plt.bar(labels, values, color=color, yerr=errors, capsize=4 if errors else 0)
    plt.title(title)
    plt.ylabel(ylabel)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, fname), dpi=150)
    plt.close()


def play(seed, budget, algo="A*", policy=None, factor=DEFAULT_FACTOR):
    g = Game(10, seed=seed, firewalls=budget, detect_factor=factor)
    r = g.play_ai_vs_ai(algo, policy=policy)
    r["cost_ratio"] = r["spent"] / r["initial_cost"]
    return r


def timed(fn, *args):
    """Run fn REPEATS times, return (result, median time in ms)."""
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        res = fn(*args)
        times.append((time.perf_counter() - t0) * 1000)
    return res, statistics.median(times)


# ----------------------------------------------------------------------
def experiment1():
    print("Experiment 1: attacker algorithms ...", flush=True)
    rows, summary = [], {}
    for size in SIZES:
        for name, algo in ALGORITHMS.items():
            exp_l, time_l, gap_l, ok = [], [], [], 0
            for seed in range(SEEDS):
                net = random_network(size, seed)
                opt = dijkstra(net)[1]
                (path, cost, expanded), ms = timed(algo, net)
                if path:
                    ok += 1
                    exp_l.append(expanded)
                    time_l.append(ms)
                    gap_l.append(cost / opt)
            row = (size, name, round(mean(exp_l), 1), round(std(exp_l), 1),
                   round(mean(time_l), 3), round(mean(gap_l), 3), round(std(gap_l), 3),
                   round(100 * ok / SEEDS, 1))
            rows.append(row)
            summary[(size, name)] = row
            print("  ", row, flush=True)
    save_csv("exp1_algorithms.csv",
             ["size", "algorithm", "avg_nodes_expanded", "std_nodes", "avg_time_ms",
              "avg_cost_vs_optimal", "std_cost_vs_optimal", "networks_with_path_%"], rows)
    ref = 20 if 20 in SIZES else SIZES[0]
    names = list(ALGORITHMS)
    bar(f"Nodes expanded ({ref}x{ref} network, mean +/- std)", names,
        [summary[(ref, n)][2] for n in names], "avg nodes expanded", "exp1_nodes.png",
        errors=[summary[(ref, n)][3] for n in names])
    bar(f"Path cost relative to optimal ({ref}x{ref}, mean +/- std)", names,
        [summary[(ref, n)][5] for n in names], "cost / optimal cost (1.0 = optimal)",
        "exp1_optimality.png", "#F58518", errors=[summary[(ref, n)][6] for n in names])
    plt.figure(figsize=(6, 4))
    for n in names:
        plt.plot(SIZES, [summary[(s, n)][4] for s in SIZES], marker="o", label=n)
    plt.title(f"Runtime vs network size (median of {REPEATS} runs)")
    plt.xlabel("grid size N (N x N)")
    plt.ylabel("avg runtime (ms)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp1_runtime.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def experiment2():
    print("Experiment 2: weighted A* (speed vs optimality) ...", flush=True)
    size = 20
    variants = [("Dijkstra (h=0)", dijkstra, 1.0)]
    for w in (1.0, 1.5, 2.0, 3.0, 5.0):
        variants.append((f"A* w={w:g}", (lambda net, w=w: weighted_astar(net, None, w)), w))
    rows = []
    for name, algo, bound in variants:
        exp_l, ratios, opt_hits = [], [], 0
        for seed in range(SEEDS):
            net = Network(size, seed)
            opt = dijkstra(net)[1]
            _, cost, expanded = algo(net)
            exp_l.append(expanded)
            ratios.append(cost / opt)
            opt_hits += (cost == opt)
        rows.append((name, round(mean(exp_l), 1), round(mean(ratios), 3),
                     round(max(ratios), 3), round(100 * opt_hits / SEEDS, 1),
                     "yes" if max(ratios) <= bound + 1e-9 else "NO"))
        print("  ", rows[-1], flush=True)
    save_csv("exp2_heuristics.csv",
             ["variant", "avg_nodes_expanded", "avg_cost_vs_optimal", "max_cost_vs_optimal",
              "optimal_paths_%", "within_bound_w_x_optimal"], rows)
    labels = [r[0].replace("A* ", "A*\n") for r in rows]
    bar("Weighted A*: nodes expanded (20x20)", labels, [r[1] for r in rows],
        "avg nodes expanded", "exp2_nodes.png", "#54A24B")
    bar("Weighted A*: optimal paths found (%)", labels, [r[4] for r in rows],
        "% of runs with optimal cost", "exp2_optimal.png", "#E45756")
    plt.figure(figsize=(6, 4))
    plt.plot([r[1] for r in rows], [r[2] for r in rows], marker="o")
    for r in rows:
        plt.annotate(r[0].replace("A* ", ""), (r[1], r[2]), textcoords="offset points",
                     xytext=(5, 5), fontsize=8)
    plt.xlabel("avg nodes expanded")
    plt.ylabel("avg cost / optimal")
    plt.title("Weighted A*: speed vs solution quality")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp2_tradeoff.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def make_states():
    """Defender decision states: the start of a game and a mid-game state."""
    states = []
    for seed in range(STATES):
        for phase in ("start", "mid"):
            g = Game(10, seed=seed)
            if phase == "mid":
                for _ in range(2):
                    if g.winner:
                        break
                    g.ai_defender_turn(1)
                    if not g.winner:
                        g.ai_attacker_turn("A*")
            if not g.winner and g.fw_left > 0:
                states.append(g)
    return states


def experiment3():
    print("Experiment 3: Minimax vs Alpha-Beta (+ ablations) ...", flush=True)
    states = make_states()
    variants = [("Minimax", dict(use_ab=False)),
                ("Alpha-Beta", dict(use_ab=True)),
                ("Alpha-Beta, unordered", dict(use_ab=True, ordering=False)),
                ("Alpha-Beta, no cache", dict(use_ab=True, use_cache=False)),
                ("Alpha-Beta + terminal eval", dict(use_ab=True, use_limit=True))]
    rows = []
    for depth in (1, 2, 3):
        base = {}
        for vname, opt in variants:
            nodes, evals, hits, tms, same_v, same_c = [], [], [], [], [], []
            for i, g in enumerate(states):
                kw = {k: v for k, v in opt.items() if k != "use_limit"}
                limit = g.limit if opt.get("use_limit") else None
                t0 = time.perf_counter()
                cell, st = dfn.choose_firewall(g.net, g.pos, g.spent, g.fw_left, depth,
                                               limit=limit, **kw)
                tms.append((time.perf_counter() - t0) * 1000)
                nodes.append(st["nodes"])
                evals.append(st["evals"])
                hits.append(st["cache_hits"])
                if vname == "Minimax":
                    base[i] = (cell, st.get("value"))
                same_c.append(cell == base[i][0])
                if limit is None:
                    same_v.append(st.get("value") == base[i][1])
            rows.append((depth, vname, round(mean(nodes), 1), round(mean(evals), 1),
                         round(mean(hits), 1), round(mean(tms), 2),
                         round(100 * mean(same_v), 1) if same_v else "n/a",
                         round(100 * mean(same_c), 1)))
            print("  ", rows[-1], flush=True)
    save_csv("exp3_minimax.csv",
             ["depth", "variant", "avg_nodes", "avg_shortest_path_evals", "avg_cache_hits",
              "avg_ms", "same_value_as_minimax_%", "same_cell_as_minimax_%"], rows)
    by = {(r[0], r[1]): r for r in rows}
    x = range(3)
    plt.figure(figsize=(6, 4))
    plt.bar([i - 0.2 for i in x], [by[(d, "Minimax")][2] for d in (1, 2, 3)], 0.4, label="Minimax")
    plt.bar([i + 0.2 for i in x], [by[(d, "Alpha-Beta")][2] for d in (1, 2, 3)], 0.4, label="Alpha-Beta")
    plt.xticks(list(x), [f"depth {d}" for d in (1, 2, 3)])
    plt.ylabel("avg nodes visited per decision")
    plt.title("Minimax vs Alpha-Beta pruning")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp3_minimax.png"), dpi=150)
    plt.close()
    names = [v[0] for v in variants]
    bar("Ablation at depth 3: time per decision", [n.replace(", ", "\n").replace(" + ", "\n+ ") for n in names],
        [by[(3, n)][5] for n in names], "avg ms per decision", "exp3_ablation.png", "#B279A2")


# ----------------------------------------------------------------------
def experiment4():
    print("Experiment 4: complete games, Minimax depth 3 vs every attacker ...", flush=True)
    budgets = (0, 3, 5, 8)
    rows, table = [], {}
    for fw in budgets:
        for name in ALGORITHMS:
            wins, steps, ratios = 0, [], []
            for seed in range(GAMES):
                pol = dfn.MinimaxDefender(3) if fw else None
                r = play(seed, fw, name, pol)
                wins += (r["winner"] == "defender")
                steps.append(r["steps"])
                ratios.append(r["cost_ratio"])
            lo, hi = wilson(wins, GAMES)
            row = (fw, name, round(100 * wins / GAMES, 1), round(lo, 1), round(hi, 1),
                   round(mean(steps), 1), round(mean(ratios), 3))
            rows.append(row)
            table[(fw, name)] = row
            print("  ", row, flush=True)
    save_csv("exp4_games.csv",
             ["firewall_budget", "attacker_algorithm", "defender_win_rate_%", "ci95_low_%",
              "ci95_high_%", "avg_steps", "avg_attacker_cost_vs_optimal"], rows)
    names = list(ALGORITHMS)
    for fname, idx, ylabel, title in (
            ("exp4_winrate.png", 2, "defender win rate (%)", "Defender (Minimax depth 3) vs attacker algorithms"),
            ("exp4_costratio.png", 6, "attacker final cost / optimal cost", "Cost the attacker finally pays (1.0 = optimal)")):
        plt.figure(figsize=(7.5, 4))
        w = 0.2
        for i, fw in enumerate(budgets):
            vals = [table[(fw, n)][idx] for n in names]
            err = None
            if idx == 2:
                err = [[table[(fw, n)][2] - table[(fw, n)][3] for n in names],
                       [table[(fw, n)][4] - table[(fw, n)][2] for n in names]]
            plt.bar([k + (i - 1.5) * w for k in range(len(names))], vals, w, yerr=err,
                    capsize=2, label=(f"{fw} firewalls" if fw else "no defender"))
        plt.xticks(range(len(names)), names)
        plt.ylabel(ylabel)
        plt.title(title)
        if idx == 2:
            plt.ylim(0, 125)
        plt.legend(ncol=4, loc="upper center", fontsize=8)
        plt.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(OUT, fname), dpi=150)
        plt.close()


# ----------------------------------------------------------------------
def experiment5():
    print("Experiment 5: defender strength vs A* attacker ...", flush=True)
    defenders = [
        ("Random", lambda s: dfn.RandomDefender(s), GAMES),
        ("Minimax d1", lambda s: dfn.MinimaxDefender(1), GAMES),
        ("Minimax d2", lambda s: dfn.MinimaxDefender(2), GAMES),
        ("Minimax d3", lambda s: dfn.MinimaxDefender(3), GAMES),
        ("Minimax d4", lambda s: dfn.MinimaxDefender(4), GAMES_D4),
        ("Minimax d3 (path+neighbours)", lambda s: dfn.MinimaxDefender(3, mode="path+neighbors"), GAMES),
    ]
    if not NO_MCTS:
        defenders.append(("MCTS 100", lambda s: mcts.MCTSDefender(100, seed=s), GAMES_MCTS))
    rows, outcome = [], {}
    for fw in (3, 5, 8):
        for name, factory, n in defenders:
            wins, ratios, tms = [], [], []
            for seed in range(n):
                r = play(seed, fw, "A*", factory(seed))
                wins.append(1 if r["winner"] == "defender" else 0)
                ratios.append(r["cost_ratio"])
                tms.append(r["def_time"] * 1000)
            outcome[(fw, name)] = wins
            lo, hi = wilson(sum(wins), n)
            rows.append((fw, name, n, round(100 * sum(wins) / n, 1), round(lo, 1), round(hi, 1),
                         round(mean(ratios), 3), round(mean(tms), 1)))
            print("  ", rows[-1], flush=True)
    save_csv("exp5_defenders.csv",
             ["firewall_budget", "defender", "games", "defender_win_rate_%", "ci95_low_%",
              "ci95_high_%", "avg_attacker_cost_vs_optimal", "avg_defender_ms_per_game"], rows)

    # paired comparisons on the SAME networks (exact McNemar test)
    pairs = [("Minimax d3", "Minimax d1"), ("Minimax d1", "Random"),
             ("Minimax d4", "Minimax d3"), ("Minimax d3 (path+neighbours)", "Minimax d3")]
    prow = []
    for fw in (3, 5, 8):
        for a, b in pairs:
            n = min(len(outcome[(fw, a)]), len(outcome[(fw, b)]))
            oa = sum(1 for i in range(n) if outcome[(fw, a)][i] and not outcome[(fw, b)][i])
            ob = sum(1 for i in range(n) if outcome[(fw, b)][i] and not outcome[(fw, a)][i])
            prow.append((fw, a, b, n, oa, ob, round(mcnemar_p(oa, ob), 4)))
    save_csv("exp5_paired_tests.csv",
             ["firewall_budget", "defender_A", "defender_B", "paired_games",
              "only_A_wins", "only_B_wins", "mcnemar_p_value"], prow)
    for r in prow:
        print("   paired:", r, flush=True)

    names = [d[0] for d in defenders]
    plt.figure(figsize=(8, 4.2))
    w = 0.26
    for i, fw in enumerate((3, 5, 8)):
        sub = {r[1]: r for r in rows if r[0] == fw}
        vals = [sub[n][3] for n in names]
        err = [[sub[n][3] - sub[n][4] for n in names], [sub[n][5] - sub[n][3] for n in names]]
        plt.bar([k + (i - 1) * w for k in range(len(names))], vals, w, yerr=err, capsize=2,
                label=f"{fw} firewalls")
    plt.xticks(range(len(names)), [n.replace(" (", "\n(") for n in names], fontsize=7)
    plt.ylabel("defender win rate vs A* (%)")
    plt.title("Defender strength (95% confidence intervals)")
    plt.ylim(0, 125)
    plt.legend(ncol=3, loc="upper center")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp5_defenders.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def make_cost_net(size, seed, lo, hi):
    net = Network(size, seed)
    rng = random.Random(seed * 7 + 1)
    m = [[rng.randint(lo, hi) for _ in range(size)] for _ in range(size)]
    m[0][0] = m[-1][-1] = lo
    net.set_costs(m)
    return net


def experiment6():
    print("Experiment 6: why is A* only slightly better than Dijkstra? ...", flush=True)
    variants = [("Dijkstra", dijkstra),
                ("A* Manhattan, FIFO ties (v1)", lambda n: astar_manhattan(n, None, "fifo")),
                ("A* Manhattan, h tie-break", lambda n: astar_manhattan(n, None, "h")),
                ("A* c_min x Manhattan (final)", astar)]
    ranges = [(1, 1), (1, 2), (1, 3), (1, 5), (3, 5)]
    rows = []
    for lo, hi in ranges:
        nodes = {v[0]: [] for v in variants}
        optimal = {v[0]: True for v in variants}
        for seed in range(SEEDS):
            net = make_cost_net(20, seed, lo, hi)
            opt = dijkstra(net)[1]
            for name, fn in variants:
                _, cost, exp = fn(net)
                nodes[name].append(exp)
                optimal[name] &= (cost == opt)
        dij = mean(nodes["Dijkstra"])
        for name, _ in variants:
            m = mean(nodes[name])
            rows.append((f"{lo}-{hi}", name, round(m, 1), round(100 * (dij - m) / dij, 1),
                         "yes" if optimal[name] else "NO"))
            print("  ", rows[-1], flush=True)
    save_csv("exp6_costrange.csv",
             ["node_cost_range", "variant", "avg_nodes_expanded", "saving_vs_dijkstra_%",
              "always_optimal"], rows)
    plt.figure(figsize=(6.5, 4))
    labels = [f"{lo}-{hi}" for lo, hi in ranges]
    for name, _ in variants[1:]:
        plt.plot(labels, [r[3] for r in rows if r[1] == name], marker="o", label=name)
    plt.xlabel("node cost range")
    plt.ylabel("nodes saved vs Dijkstra (%)")
    plt.title("A* advantage depends on the heuristic quality")
    plt.legend(fontsize=7)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp6_costrange.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def static_random(net, k, rng):
    placed = 0
    while placed < k:
        path = astar(net, net.start)[0] or []
        cells = []
        for c in path[1:-1]:
            net.firewalls.add(c)
            if net.is_reachable(net.start):
                cells.append(c)
            net.firewalls.discard(c)
        if not cells:
            break
        net.firewalls.add(rng.choice(cells))
        placed += 1


def static_minimax(net, k, depth):
    for left in range(k, 0, -1):
        cell, _ = dfn.choose_firewall(net, net.start, 0, left, depth)
        if cell is None:
            break
        net.firewalls.add(cell)


def experiment7():
    print("Experiment 7: optimality gap vs the EXACT best placement (8x8) ...", flush=True)
    rows = []
    for k, n in GAP_NETS.items():
        if n == 0:
            continue
        gain = {"exact": [], "Random": [], "Minimax d1": [], "Minimax d3": []}
        hits = {"Random": 0, "Minimax d1": 0, "Minimax d3": 0}
        t0 = time.time()
        for seed in range(n):
            net = Network(8, seed)
            base = shortest_cost(net, net.start)
            best, _ = exact_interdiction(net, k)
            gain["exact"].append(best - base)
            for name in ("Random", "Minimax d1", "Minimax d3"):
                net.firewalls = set()
                if name == "Random":
                    static_random(net, k, random.Random(seed))
                else:
                    static_minimax(net, k, 1 if name.endswith("d1") else 3)
                cost = shortest_cost(net, net.start)
                net.firewalls = set()
                gain[name].append(cost - base)
                hits[name] += (cost == best)
        total = sum(gain["exact"])
        for name in ("Random", "Minimax d1", "Minimax d3"):
            rows.append((k, name, n, round(mean(gain["exact"]), 2), round(mean(gain[name]), 2),
                         round(100 * sum(gain[name]) / total, 1) if total else 100.0,
                         f"{hits[name]}/{n}"))
            print("  ", rows[-1], f"({time.time() - t0:.0f}s)", flush=True)
    save_csv("exp7_optimality.csv",
             ["k_firewalls", "defender", "networks", "avg_optimal_added_cost",
              "avg_achieved_added_cost", "pct_of_optimal_added_cost", "reaches_exact_optimum"], rows)
    plt.figure(figsize=(6.5, 4))
    ks = sorted({r[0] for r in rows})
    w = 0.26
    for i, name in enumerate(("Random", "Minimax d1", "Minimax d3")):
        plt.bar([j + (i - 1) * w for j in range(len(ks))],
                [next(r[5] for r in rows if r[0] == k and r[1] == name) for k in ks], w, label=name)
    plt.xticks(range(len(ks)), [f"k = {k}" for k in ks])
    plt.axhline(100, color="k", linewidth=0.8, linestyle="--")
    plt.ylabel("% of the optimal added cost")
    plt.title("Optimality gap on 8x8 grids (exact = 100%)")
    plt.ylim(0, 125)
    plt.legend(ncol=3, loc="upper center")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp7_optimality.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def experiment8():
    print("Experiment 8: sensitivity to the detection limit factor ...", flush=True)
    factors = (1.1, 1.2, 1.3, 1.4, 1.5)
    rows = []
    for f in factors:
        for name, factory in (("Random", lambda s: dfn.RandomDefender(s)),
                              ("Minimax d3", lambda s: dfn.MinimaxDefender(3))):
            wins = sum(play(s, 5, "A*", factory(s), f)["winner"] == "defender" for s in range(GAMES))
            lo, hi = wilson(wins, GAMES)
            rows.append((f, name, GAMES, round(100 * wins / GAMES, 1), round(lo, 1), round(hi, 1)))
            print("  ", rows[-1], flush=True)
    save_csv("exp8_sensitivity.csv",
             ["detection_factor", "defender", "games", "defender_win_rate_%", "ci95_low_%",
              "ci95_high_%"], rows)
    plt.figure(figsize=(6, 4))
    for name in ("Random", "Minimax d3"):
        sub = [r for r in rows if r[1] == name]
        plt.errorbar([r[0] for r in sub], [r[3] for r in sub],
                     yerr=[[r[3] - r[4] for r in sub], [r[5] - r[3] for r in sub]],
                     marker="o", capsize=3, label=name)
    plt.xlabel("detection limit = factor x optimal cost")
    plt.ylabel("defender win rate vs A* (%)")
    plt.title("Sensitivity to the detection limit (5 firewalls)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "exp8_sensitivity.png"), dpi=150)
    plt.close()


# ----------------------------------------------------------------------
def write_run_info(seconds):
    with open(os.path.join(OUT, "run_info.txt"), "w") as f:
        f.write("Network Intrusion Pursuit - experiment run\n")
        f.write(f"date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"mode: {'quick' if QUICK else 'full'}   mcts: {'no' if NO_MCTS else 'yes'}\n")
        f.write(f"python: {platform.python_version()}   platform: {platform.platform()}\n")
        f.write(f"seeds (networks): 0..{SEEDS - 1}   sizes: {SIZES}   games per case: {GAMES}\n")
        f.write(f"depth-4 games: {GAMES_D4}   MCTS games: {GAMES_MCTS}   timing repeats: {REPEATS}\n")
        f.write(f"detection factor: {DEFAULT_FACTOR}   exact-gap networks per k: {GAP_NETS}\n")
        f.write(f"total time: {seconds:.0f} s\n")


if __name__ == "__main__":
    t = time.time()
    for exp in (experiment1, experiment2, experiment3, experiment4, experiment5,
                experiment6, experiment7, experiment8):
        exp()
    write_run_info(time.time() - t)
    print(f"Done in {time.time() - t:.0f}s. Files are in the '{OUT}' folder.")
