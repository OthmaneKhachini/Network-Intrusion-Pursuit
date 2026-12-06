# How to test the whole project

## Step 1 - one command for all automatic checks
    pip install pygame matplotlib
    python run_all_checks.py

It runs: logic tests (45), GUI tests (22, keyboard and mouse are simulated, no window opens),
a quick stress test (hundreds of full games) and the quick experiments. Everything must say PASS. (Use `--fast` to skip the experiments.)

## Step 2 - things only your eyes can check (about 10 minutes)
Run `python main.py` and check the "Manual" cases below.

## Step 3 - the executable (part I) - do it once on your own PC and once on another PC.

---

## All cases  (Auto = already tested by run_all_checks.py, Manual = you look at the screen)

### A. Automatic programs
| # | Command | Expected |
|---|---|---|
| A1 | python test_project.py | 45 tests, OK |
| A2 | python test_gui.py | 22 tests, OK |
| A3 | python stress_test.py | "STRESS TEST PASSED: 648 complete games" |
| A4 | python experiments.py --quick | ends with "Done in ...s" (about 2 min), files appear in results/ |
| A5 | python experiments.py | full run (about 10-20 min): 8 CSV files + paired tests + 15 PNG charts + run_info.txt |

### B. Start-up and display
| # | Action | Expected | Type |
|---|---|---|---|
| B1 | python main.py | window opens: grid, red attacker top-left, gold T bottom-right, panel on the right | Auto + Manual |
| B2 | look at the colours | cost 1 green, 3 yellow, 5 red, numbers in the corners | Manual |
| B3 | press H twice | key help hides then shows | Auto |
| B4 | press S repeatedly | size 6, 8, 10, 12, 15; grid always fits the window | Auto |
| B5 | ESC or close window | program exits | Auto |
| B6 | read the panel in every mode | no text is cut off at the right edge (long texts wrap), "Alpha-Beta pruning: ON/OFF" is fully visible | Auto + Manual |

### C. Reproducibility
| # | Action | Expected | Type |
|---|---|---|---|
| C1 | press N | different network, seed + 1 | Auto |
| C2 | press R | same network again, game reset | Auto |
| C3 | N, then R, then R | same grid every time | Auto |

### D. Attacker algorithms (cyan line = planned path)
| # | Action | Expected | Type |
|---|---|---|---|
| D1 | press 1 (BFS) | path with fewest steps, cost often higher | Manual |
| D2 | press 2 (DFS) | long wandering path, high cost | Manual |
| D3 | press 3 then 4 | Dijkstra and A* give the same path cost | Auto |
| D4 | press 5 (Greedy) | few nodes, cost usually not optimal | Manual |
| D5 | change algorithm during a game | line updates immediately, no restart | Auto |

### E. Human DEFENDER mode (M until "Human DEFENDER")
| # | Action | Expected | Type |
|---|---|---|---|
| E1 | move the mouse | green outline on legal cells, red on illegal | Manual |
| E2 | click a cell on the cyan path | blue X block, firewalls left -1, attacker moves, path goes around | Auto |
| E3 | click attacker, start or T cell | rejected, message shown, count unchanged | Auto |
| E4 | click an existing firewall | rejected | Auto |
| E5 | wall in the attacker (cut the network) | rejected | Auto |
| E6 | press SPACE | pass, attacker moves | Auto |
| E7 | use all firewalls | turns pass automatically, game ends | Auto |
| E8 | click outside the grid (right panel) | ignored | Auto |

### F. Human ATTACKER mode (M until "Human ATTACKER")
| # | Action | Expected | Type |
|---|---|---|---|
| F1 | wait | AI defender plays first | Auto |
| F2 | arrow key to a free cell | attacker moves, cost spent goes up, orange trail | Auto + Manual |
| F3 | arrow off the grid or into a firewall | "Illegal move", nothing changes | Auto |
| F4 | arrows during defender's turn | ignored | Auto |
| F5 | follow the cyan path to T | "ATTACKER WINS" (if within the limit) | Auto |
| F6 | walk on expensive cells / in circles | "DEFENDER WINS" when cost passes the limit | Auto |

### G. AI vs AI mode
| # | Action | Expected | Type |
|---|---|---|---|
| G1 | watch | plays by itself until a winner | Auto |
| G2 | P, then SPACE | autoplay stops; each SPACE = exactly one move | Auto |
| G3 | F (3, 5, 8 firewalls) | more firewalls -> defender wins more often | Auto |
| G4 | D (depth 1-4) | defender search takes longer at higher depth (depth 4 about 1 s) | Manual |
| G5 | B (alpha-beta OFF) | more nodes visited, pruned = 0, same firewall chosen | Auto |
| G6 | DFS or Greedy as attacker | defender wins most games | Manual |
| G7 | press T (Minimax, Random, MCTS) and play a game with each | all three finish; Random loses most often against A* | Auto + Manual |

### H. Game over and reset
| # | Action | Expected | Type |
|---|---|---|---|
| H1 | finish a game | banner "ATTACKER WINS" (red) or "DEFENDER WINS" (blue), moves stop | Auto + Manual |
| H2 | press N | new network and new game | Auto |
| H3 | press R | same network, game reset | Auto |
| H4 | press M | mode changes, game restarts | Auto |

### I. Executable (.exe)  -  Windows
| # | Action | Expected |
|---|---|---|
| I1 | double-click build_exe.bat (needs internet the first time) | at the end: SUCCESS and the file dist\NetworkPursuit.exe |
| I2 | double-click dist\NetworkPursuit.exe | window opens (no black console window), same look as python main.py |
| I3 | repeat cases B1, B6, E2, F2, G1 inside the exe | same behaviour as in Python |
| I4 | copy ONLY the .exe to another PC without Python and run it | still works |
| I5 | close the exe, open it again | works again |

If the exe closes immediately or shows nothing: double-click build_exe_debug.bat, then run
dist\NetworkPursuit_debug.exe from Command Prompt (cmd) and read the error text.
If antivirus blocks it, choose "allow" / add an exception (typical for PyInstaller files),
and write this in the "Problems encountered and solutions" part of the report.
