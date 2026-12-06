<div align="center">

# Network Intrusion Pursuit

**An adversarial search game: A\*, Dijkstra and Minimax with Alpha-Beta pruning, evaluated with research-grade statistics.**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/GUI-Pygame-2E7D32)
![Tests](https://img.shields.io/badge/tests-45%20logic%20%2B%2022%20GUI-brightgreen)
![Experiments](https://img.shields.io/badge/experiments-8%20seeded-blue)
![Type](https://img.shields.io/badge/type-university%20AI%20project-orange)

<img src="docs/interface.png" alt="Network Intrusion Pursuit: grid with the attacker, the target and the planned A* path" width="420">

</div>

---

## Overview

A computer network is modelled as an **N x N grid**. Every node has a vulnerability cost from **1** (weak) to **5** (strong).

- The **attacker** moves from the top-left node to the target server and pays the cost of every node it enters. It can use **BFS, DFS, Dijkstra, A\* or greedy search**.
- The **defender** places a limited number of **firewalls** (blocked nodes) to make the intrusion more expensive. It uses **Minimax with Alpha-Beta pruning**. It may never cut the network completely.
- If the attacker's total cost exceeds **1.3 x the optimal cost**, the intrusion is detected and the **defender wins**. Otherwise the attacker wins.

Formally the defender solves a **shortest-path node interdiction** problem, which is NP-hard in general. The project therefore also contains an **exact brute-force solver** to measure how close the search gets to the true optimum.

## Highlights

- **Five attacker algorithms** and **weighted A\*** with the theoretical bound `w x optimal` verified in tests.
- **Minimax + Alpha-Beta defender** with a terminal-aware evaluation, evaluation cache, move ordering and optional iterative deepening.
- **Baselines**: a random defender, a Monte Carlo Tree Search (UCT) defender and the **exact optimum** on small grids.
- **Scientific rigor**: fixed seeds, **95% Wilson confidence intervals** on every win rate, **exact McNemar paired tests**, repeated timings (median of 5), ablation studies and a sensitivity analysis.
- **Interactive Pygame interface** with three modes (AI vs AI, human defender, human attacker).
- **Reproducible and tested**: 45 logic tests, 22 GUI tests, a 648-game stress test and one command that reruns every experiment.

## Key results

All numbers come from `python experiments.py` (fixed seeds). Counts and win rates are deterministic; running times depend on your machine.

| Finding | Evidence |
|---|---|
| Dijkstra and A\* always find the optimal path | cost / optimal = 1.00 in every run |
| Greedy search trades quality for speed | 17.8x fewer nodes than A\* on 50 x 50, but +54% cost |
| Weighted A\* gives a smooth trade-off | w = 2: 3.3x fewer nodes for only +1.9% cost |
| Alpha-Beta never changes a decision | same firewall as plain Minimax in 60 / 60 states; **-50.3% nodes** at depth 3 |
| Search is what makes the defender strong | vs A\*, 5 firewalls: **95%** (depth 3), 74% (depth 1), 9% (random); McNemar **p < 0.0001** |
| Depth 2 is equivalent to depth 1 | proved, tested and confirmed (identical results); real lookahead starts at depth 3 |
| The defender is close to the true optimum | **94.3% / 94.7%** of the exact optimum for 2 / 3 firewalls (8 x 8 grids) |
| Why A\* barely beats Dijkstra here | heuristic assumes 1 per step: A\* saves 90.2% of nodes when all costs are 1, only 5.8% with costs 1 to 5 |
| Conclusions do not depend on the 1.3 limit | Minimax beats random for every detection factor from 1.1 to 1.5 |

<table>
<tr>
<td align="center"><img src="results/exp5_defenders.png" alt="Defender strength with 95% confidence intervals" width="400"><br><sub>Defender strength (95% Wilson intervals)</sub></td>
<td align="center"><img src="results/exp7_optimality.png" alt="Distance from the exact optimum" width="400"><br><sub>Distance from the exact optimum</sub></td>
</tr>
<tr>
<td align="center"><img src="results/exp2_tradeoff.png" alt="Weighted A* speed versus quality" width="400"><br><sub>Weighted A*: speed vs solution quality</sub></td>
<td align="center"><img src="results/exp6_costrange.png" alt="A* advantage by cost range" width="400"><br><sub>A* advantage depends on the heuristic quality</sub></td>
</tr>
</table>

Every table and chart is in [`results/`](results/) (CSV + PNG).

## Quick start

```bash
git clone https://github.com/<your-username>/network-intrusion-pursuit.git
cd network-intrusion-pursuit

python -m venv .venv                # optional but recommended
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

Requires **Python 3.10+**. The game itself only needs `pygame`; `matplotlib` is used by the experiments and `pyinstaller` only to build the `.exe`.

### Controls

| Key / mouse | Action |
|---|---|
| `M` | Change mode: AI vs AI, human defender, human attacker |
| `1` `2` `3` `4` `5` | Attacker algorithm: BFS, DFS, Dijkstra, A\*, Greedy |
| `T` | Defender type: Minimax, Random, MCTS |
| `D` / `B` | Minimax depth (1 to 4) / Alpha-Beta on or off |
| `S` / `F` | Grid size / firewall budget |
| `N` / `R` | New network / restart the same network |
| `P` / `SPACE` | Autoplay on or off / single step (or pass as defender) |
| Mouse click | Place a firewall (human defender mode) |
| Arrow keys | Move (human attacker mode) |
| `H` / `ESC` | Show or hide help / quit |

## Testing

```bash
python run_all_checks.py          # everything: logic + GUI tests + stress test + quick experiments
python run_all_checks.py --fast   # logic + GUI tests only

python test_project.py            # 45 logic tests
python test_gui.py                # 22 GUI tests (keyboard and mouse are simulated, no window opens)
python stress_test.py             # 648 complete games, rules checked after every move
```

The test suite checks, among other things: A\* equals Dijkstra, weighted A\* respects its bound, Alpha-Beta returns the same value and firewall as Minimax, the cache never changes a decision, the exact solver is an upper bound for the defender, and illegal firewalls are rejected. The full list of manual and automatic cases is in [`TESTING.md`](TESTING.md).

## Reproduce the experiments

```bash
python experiments.py             # full run, about 10-20 minutes
python experiments.py --quick     # about 2 minutes, for a smoke test
python experiments.py --no-mcts   # skip the slow MCTS rows
```

| # | Experiment | Question |
|---|---|---|
| 1 | Attacker algorithms | Optimality, nodes and time of BFS, DFS, Dijkstra, A\*, Greedy |
| 2 | Weighted A\* | How much speed does a small loss of optimality buy? |
| 3 | Minimax vs Alpha-Beta | Effect of pruning, move ordering, cache and terminal evaluation |
| 4 | Complete games | Minimax depth 3 against every attacker and firewall budget |
| 5 | Defender strength | Random, depth 1 to 4 and MCTS, with intervals and paired tests |
| 6 | A\* study | Why is A\* only slightly better than Dijkstra? (tie-breaking, cost range) |
| 7 | Optimality gap | Minimax against the exact brute-force optimum |
| 8 | Sensitivity | Do the conclusions depend on the detection factor? |

Outputs go to `results/` together with `run_info.txt` (seeds, parameters, Python version).

## Build the Windows executable

```bat
build_exe.bat
```

This installs the requirements, runs PyInstaller and creates `dist\NetworkPursuit.exe`. If the program closes immediately, run `build_exe_debug.bat` to see error messages. The `dist/` folder is git-ignored: publish the `.exe` through **GitHub Releases** instead of committing it.

## Project structure

```text
.
├── main.py              Pygame interface (three play modes)
├── game.py              Rules, turns, detection limit, AI turns
├── network.py           Grid, node costs, firewalls, connectivity check
├── attacker.py          BFS, DFS, Dijkstra, A*, weighted A*, Greedy
├── defender.py          Minimax + Alpha-Beta, evaluation, cache, random defender
├── mcts.py              Monte Carlo Tree Search defender (comparison)
├── exact.py             Exact brute-force firewall placement (benchmark)
├── experiments.py       The 8 experiments -> results/
├── stress_test.py       Hundreds of full games, rules checked after every move
├── test_project.py      45 logic tests
├── test_gui.py          22 GUI tests (headless)
├── run_all_checks.py    All automatic checks in one command
├── build_exe.bat        Windows executable build
├── results/             CSV files and charts of the experiments
├── docs/                Screenshots
├── TESTING.md           All test cases (automatic and manual)
└── requirements.txt
```

## Design decisions and limitations

- **A firewall may not disconnect the network.** Otherwise two firewalls around the start corner would win immediately.
- **Candidate firewalls are limited to the attacker's cheapest path.** Blocking any other node cannot raise the shortest-path cost; a wider set gave no significant gain and was 2.3 to 2.6x slower.
- **Depth 2 equals depth 1** because a shortest-path evaluation is not changed by the attacker's best reply. Use depth 3 or more for real lookahead.
- The attacker replans every turn and knows all firewalls; the defender assumes the attacker follows a cheapest path, which is exactly right only for Dijkstra and A\*.
- The grid topology and the uniform random costs are artificial. The exact comparison for three firewalls uses only 10 networks (brute force is expensive).
- The MCTS results use 100 simulations and 30 games, so they compare methods at equal, small effort and are not a general statement about MCTS.
- Reported times come from one machine and are only comparable with each other.

## References

1. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2020.
2. P. E. Hart, N. J. Nilsson and B. Raphael, "A formal basis for the heuristic determination of minimum cost paths", *IEEE Trans. SSC*, 1968.
3. E. W. Dijkstra, "A note on two problems in connexion with graphs", *Numerische Mathematik*, 1959.
4. D. E. Knuth and R. W. Moore, "An analysis of alpha-beta pruning", *Artificial Intelligence*, 1975.
5. E. Israeli and R. K. Wood, "Shortest-path network interdiction", *Networks*, 2002.
6. L. Kocsis and C. Szepesvari, "Bandit based Monte-Carlo planning", *ECML*, 2006.
7. E. B. Wilson, "Probable inference, the law of succession, and statistical inference", *JASA*, 1927; Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages", *Psychometrika*, 1947.

## Author

**Othmane Khachini**, Computer Science student at China Jiliang University.
GitHub: [@OthmaneKhachini](https://github.com/OthmaneKhachini)

Built as the final project of the Artificial Intelligence course.