"""
test_gui.py - automatic test of the graphical program (main.py).

It starts the real interface WITHOUT opening a window (pygame "dummy" video
driver) and then presses keys / clicks the mouse by code, exactly like a
person would, and checks the result.

Run:   python test_gui.py
All lines should say "ok" at the end:  OK
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")   # no window needed
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import unittest

import pygame

import main
from main import App, MODES, ALGO_NAMES, PANEL_W, GRID_PX, DEFENDERS

DEFENDERS_NAMES = DEFENDERS


class GuiTest(unittest.TestCase):
    def setUp(self):
        self.app = App()
        self.t = 1_000_000          # fake clock in milliseconds

    # ---------------------------------------------------------------- helpers
    def frames(self, n=1, step=1000):
        for _ in range(n):
            self.t += step
            self.app.update(self.t)
            self.app.draw()

    def key(self, k):
        self.app.handle_key(k)

    def click_cell(self, cell):
        a = self.app
        x = a.ox + cell[1] * a.cell + a.cell // 2
        y = cell[0] * a.cell + a.cell // 2
        a.handle_click((x, y))

    def set_mode(self, mode, seed=2):
        self.app.mode = mode
        self.app.new_game(seed)
        self.frames(1)

    def move_key(self, frm, to):
        d = (to[0] - frm[0], to[1] - frm[1])
        return {(-1, 0): pygame.K_UP, (1, 0): pygame.K_DOWN,
                (0, -1): pygame.K_LEFT, (0, 1): pygame.K_RIGHT}[d]

    # ---------------------------------------------------------- B. start-up
    def test_B1_startup_and_drawing(self):
        g = self.app.game
        self.assertEqual(g.turn, "defender")
        self.assertEqual(g.pos, g.net.start)
        self.assertIsNone(g.winner)
        self.frames(3)

    def test_B3_help_toggle(self):
        self.assertTrue(self.app.show_help)
        self.key(pygame.K_h)
        self.assertFalse(self.app.show_help)
        self.frames(1)
        self.key(pygame.K_h)
        self.assertTrue(self.app.show_help)

    def test_B4_size_cycle_fits_window(self):
        seen = []
        for _ in range(len(main.SIZES)):
            self.key(pygame.K_s)
            self.frames(1)
            seen.append(self.app.size)
            self.assertLessEqual(self.app.cell * self.app.size, GRID_PX)
            self.assertEqual(self.app.game.net.size, self.app.size)
        self.assertEqual(sorted(seen), sorted(main.SIZES))

    def test_B6_panel_text_never_cut_off(self):
        """Long panel texts are wrapped, so every line fits the panel."""
        a = self.app
        texts = [
            "Defender: Minimax, depth 3",
            "Alpha-Beta pruning: OFF",
            "Mouse click: place firewall (defender)",
            "Illegal firewall (blocked, occupied, or cuts the network).",
            "Mode: Human ATTACKER vs AI defender",
        ]
        for font in (a.f_med, a.f_small):
            for t in texts:
                for ln in main.wrap(t, font, PANEL_W - 28):
                    self.assertLessEqual(font.size(ln)[0], PANEL_W - 28, ln)
        for _ in range(3):                      # all modes draw without error
            self.key(pygame.K_m)
            self.frames(2)

    # --------------------------------------------------- C. reproducibility
    def test_C_new_network_and_restart(self):
        a = self.app
        seed0, cost0 = a.seed, [r[:] for r in a.game.net.cost]
        self.key(pygame.K_n)
        self.assertEqual(a.seed, seed0 + 1)
        self.assertNotEqual(a.game.net.cost, cost0)
        self.key(pygame.K_r)
        self.assertEqual(a.seed, seed0 + 1)
        cost1 = [r[:] for r in a.game.net.cost]
        self.key(pygame.K_r)
        self.assertEqual(a.game.net.cost, cost1)
        self.assertEqual(a.game.steps, 0)

    # ------------------------------------------------- D. attacker algorithms
    def test_D_algorithm_keys(self):
        keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5]
        for k, name in zip(keys, ALGO_NAMES):
            self.key(k)
            self.assertEqual(self.app.algo, name)
            self.frames(1)                       # planned path is redrawn
            path = self.app.plan()
            self.assertEqual(path[0], self.app.game.pos)
            self.assertEqual(path[-1], self.app.game.net.target)

    def test_D3_dijkstra_and_astar_same_cost(self):
        from attacker import path_cost
        self.key(pygame.K_3)
        c1 = path_cost(self.app.game.net, self.app.plan())
        self.key(pygame.K_4)
        c2 = path_cost(self.app.game.net, self.app.plan())
        self.assertEqual(c1, c2)

    def test_settings_keys(self):
        a = self.app
        self.assertEqual(a.depth, 3)
        self.key(pygame.K_d)
        self.assertEqual(a.depth, 4)
        self.key(pygame.K_d)
        self.assertEqual(a.depth, 1)
        self.assertTrue(a.use_ab)
        self.key(pygame.K_b)
        self.assertFalse(a.use_ab)
        self.frames(1)
        budgets = []
        for _ in range(len(main.BUDGETS)):
            self.key(pygame.K_f)
            budgets.append(a.game.fw_total)
        self.assertEqual(sorted(budgets), sorted(main.BUDGETS))

    # ------------------------------------------------- E. human defender mode
    def test_E_human_defender(self):
        self.set_mode(1)
        g = self.app.game
        self.assertEqual(g.turn, "defender")

        # E3/E4: illegal clicks are rejected and nothing changes
        for bad in (g.pos, g.net.start, g.net.target):
            self.click_cell(bad)
            self.assertEqual(g.fw_left, g.fw_total)
            self.assertEqual(g.turn, "defender")
        # click outside the grid (on the side panel) is ignored
        self.app.handle_click((GRID_PX + 50, 50))
        self.assertEqual(g.fw_left, g.fw_total)

        # E2: legal firewall on the attacker's path
        path = self.app.plan()
        cell = path[3]
        self.click_cell(cell)
        self.assertIn(cell, g.net.firewalls)
        self.assertEqual(g.fw_left, g.fw_total - 1)
        self.assertEqual(g.turn, "attacker")
        self.frames(2)                            # AI attacker answers
        self.assertEqual(g.steps, 1)
        self.assertEqual(g.turn, "defender")
        new_path = self.app.plan()
        self.assertNotIn(cell, new_path)          # path goes around the firewall

        # E4: clicking an existing firewall is rejected
        left = g.fw_left
        self.click_cell(cell)
        self.assertEqual(g.fw_left, left)

        # E6: SPACE = pass
        self.key(pygame.K_SPACE)
        self.assertEqual(g.turn, "attacker")
        self.frames(2)
        self.assertEqual(g.steps, 2)

    def test_E5_cannot_cut_the_network(self):
        self.set_mode(1)
        g = self.app.game
        g.net.firewalls.add((0, 1))
        self.click_cell((1, 0))                   # would wall the attacker in
        self.assertNotIn((1, 0), g.net.firewalls)
        self.assertEqual(g.fw_left, g.fw_total)

    def test_E7_budget_used_up_then_auto_pass(self):
        self.set_mode(1)
        g = self.app.game
        placed = 0
        for _ in range(200):
            if g.winner:
                break
            if g.turn == "defender" and g.fw_left > 0:
                for cell in self.app.plan()[1:-1]:
                    if g.can_place(cell):
                        self.click_cell(cell)
                        placed += 1
                        break
                else:
                    self.key(pygame.K_SPACE)
            self.frames(1)
        self.assertGreater(placed, 0)
        self.assertEqual(g.fw_left, g.fw_total - placed)
        self.assertIsNotNone(g.winner)            # game continues by itself and ends

    # ------------------------------------------------ F. human attacker mode
    def test_F_human_attacker(self):
        self.set_mode(2)                          # F1: AI defender plays first
        g = self.app.game
        self.assertEqual(g.turn, "attacker")
        self.assertEqual(g.fw_left, g.fw_total - 1 if g.net.firewalls else g.fw_total)

        # F3: illegal move (off the grid) and arrow keys during defender turn
        spent = g.spent
        self.key(pygame.K_UP)
        self.assertEqual(g.spent, spent)
        self.assertEqual(g.pos, g.net.start)

        # F2/F5: walk the planned path; AI defender reacts each turn
        for _ in range(300):
            if g.winner:
                break
            if g.turn == "attacker":
                path = self.app.plan()
                self.key(self.move_key(g.pos, path[1]))
            self.frames(1)
        self.assertIsNotNone(g.winner)

    def test_F4_keys_ignored_on_defender_turn(self):
        self.set_mode(2)
        g = self.app.game
        g.turn = "defender"
        self.app.next_action = 10 ** 12           # stop the AI from playing
        self.key(pygame.K_RIGHT)
        self.assertEqual(g.pos, g.net.start)

    def test_F6_human_attacker_loses_when_detected(self):
        self.set_mode(2)
        g = self.app.game
        for _ in range(500):
            if g.winner:
                break
            if g.turn == "attacker":
                moves = list(g.net.neighbors(g.pos))
                nxt = max(moves, key=lambda c: g.net.step_cost(c))   # most expensive
                self.key(self.move_key(g.pos, nxt))
            self.frames(1)
        self.assertEqual(g.winner, "defender")

    # ------------------------------------------------------- G. AI vs AI mode
    def test_G1_autoplay_finishes(self):
        self.set_mode(0)
        g = self.app.game
        self.frames(400)
        self.assertIsNotNone(g.winner)
        self.assertIn(g.winner, ("attacker", "defender"))
        steps = g.steps
        self.frames(5)                            # H1: game over, nothing moves
        self.assertEqual(g.steps, steps)

    def test_G2_autoplay_off_and_single_step(self):
        self.set_mode(0)
        g = self.app.game
        self.key(pygame.K_p)
        self.assertFalse(self.app.autoplay)
        before = (g.fw_left, g.steps, g.turn)
        self.frames(5)
        self.assertEqual((g.fw_left, g.steps, g.turn), before)
        self.key(pygame.K_SPACE)                  # exactly one move
        self.assertNotEqual((g.fw_left, g.steps, g.turn), before)
        after = (g.fw_left, g.steps, g.turn)
        self.frames(5)
        self.assertEqual((g.fw_left, g.steps, g.turn), after)

    def test_G3_more_firewalls_help_the_defender(self):
        """5 and 8 firewalls: defender wins at least as often as with 3."""
        wins = {}
        for budget in (3, 8):
            self.app.budget = budget
            wins[budget] = 0
            for seed in range(8):
                self.app.new_game(seed)
                self.app.algo = "A*"
                self.app.depth = 2
                self.frames(1)
                while not self.app.game.winner:
                    self.frames(1)
                wins[budget] += self.app.game.winner == "defender"
        self.assertGreaterEqual(wins[8], wins[3])

    def test_G5_alpha_beta_off_visits_more_nodes(self):
        self.set_mode(0)
        a = self.app
        a.depth = 3
        a.use_ab = True
        a.ai_step(self.t)
        nodes_ab = a.def_stats["nodes"]
        cell_ab = a.def_stats["cell"]
        a.new_game(a.seed)
        a.use_ab = False
        a.ai_step(self.t)
        self.assertGreaterEqual(a.def_stats["nodes"], nodes_ab)
        self.assertEqual(a.def_stats["pruned"], 0)
        self.assertEqual(a.def_stats["cell"], cell_ab)   # same decision

    # ------------------------------------------------------------------ H
    def test_H_mode_change_restarts(self):
        for expected in (1, 2, 0):
            self.key(pygame.K_m)
            self.assertEqual(self.app.mode, expected)
            self.assertEqual(self.app.game.steps, 0)
            self.frames(1)
        self.assertEqual(len(MODES), 3)

    def test_H3_replay_same_network_after_game_over(self):
        self.set_mode(0)
        self.frames(400)
        self.assertIsNotNone(self.app.game.winner)
        cost = [r[:] for r in self.app.game.net.cost]
        self.key(pygame.K_r)
        self.assertIsNone(self.app.game.winner)
        self.assertEqual(self.app.game.net.cost, cost)

    def test_T_defender_types_all_play_a_full_game(self):
        self.assertEqual(self.app.defender_kind, 0)
        for expected in (1, 2, 0):
            self.key(pygame.K_t)
            self.assertEqual(self.app.defender_kind, expected)
        for kind in (1, 2):
            self.app.defender_kind = kind
            self.app.new_game(5)
            for _ in range(400):
                if self.app.game.winner:
                    break
                self.frames(1)
            self.assertIsNotNone(self.app.game.winner, DEFENDERS_NAMES[kind])
            self.frames(1)

    def test_Z_escape_quits(self):
        with self.assertRaises(SystemExit):
            self.key(pygame.K_ESCAPE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
