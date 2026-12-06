"""
main.py  -  Network Intrusion Pursuit (graphical interface, Pygame)

Run:    python main.py

Modes (press M to change):
    1. AI vs AI                      (watch the algorithms play)
    2. Human DEFENDER vs AI attacker (you click nodes to place firewalls)
    3. Human ATTACKER vs AI defender (you move with the arrow keys)

All game logic is in game.py / network.py / attacker.py / defender.py.
This file only draws things and reads the keyboard and mouse.
"""
import sys

import pygame

from game import Game
from attacker import ALGORITHMS
import defender as dfn
from mcts import MCTSDefender

GRID_PX = 640          # size of the grid area in pixels
PANEL_W = 340          # width of the info panel on the right
WIN_W, WIN_H = GRID_PX + PANEL_W, GRID_PX

MODES = ["AI vs AI", "Human DEFENDER vs AI attacker", "Human ATTACKER vs AI defender"]
ALGO_NAMES = list(ALGORITHMS)            # BFS, DFS, Dijkstra, A*, Greedy
SIZES = [6, 8, 10, 12, 15]
BUDGETS = [3, 5, 8]
DEFENDERS = ["Minimax", "Random", "MCTS"]

# colours
BG = (24, 26, 33)
PANEL_BG = (34, 37, 47)
WHITE = (240, 240, 245)
GREY = (150, 155, 170)
GOLD = (255, 205, 40)
RED = (230, 60, 60)
BLUE = (50, 90, 200)
CYAN = (90, 220, 240)
ORANGE = (255, 150, 60)


def cost_color(c):
    """1 (weak) = green ... 5 (strong) = red."""
    t = (c - 1) / 4.0
    if t < 0.5:
        a, b, k = (70, 170, 95), (225, 200, 75), t / 0.5
    else:
        a, b, k = (225, 200, 75), (205, 75, 65), (t - 0.5) / 0.5
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def wrap(text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.size(test)[0] <= width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Network Intrusion Pursuit - AI Project")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()
        self.f_big = pygame.font.Font(None, 56)
        self.f_med = pygame.font.Font(None, 26)
        self.f_small = pygame.font.Font(None, 21)

        # settings
        self.mode = 0
        self.algo = "A*"
        self.depth = 3
        self.use_ab = True
        self.defender_kind = 0                 # 0 Minimax, 1 Random, 2 MCTS
        self.size = 10
        self.budget = 5
        self.autoplay = True
        self.seed = 1
        self.show_help = True

        self.new_game(self.seed)

    # ------------------------------------------------------------ game control
    def new_game(self, seed):
        self.seed = seed
        self.game = Game(self.size, seed=seed, firewalls=self.budget)
        self.att_stats = None
        self.def_stats = None
        self.next_action = 0
        self._plan_key = None
        self._plan = None
        self.cell = GRID_PX // self.size
        self.ox = (GRID_PX - self.cell * self.size) // 2

    def ai_step(self, now):
        g = self.game
        if g.turn == "defender":
            seed = self.seed * 1000 + g.steps
            policy = (None, dfn.RandomDefender(seed), MCTSDefender(100, seed=seed))[self.defender_kind]
            self.def_stats = g.ai_defender_turn(self.depth, self.use_ab, policy=policy)
        else:
            self.att_stats = g.ai_attacker_turn(self.algo)
        self.next_action = now + (250 if self.mode == 0 else 350)

    def update(self, now):
        g = self.game
        if g.winner or now < self.next_action:
            return
        if self.mode == 0:
            if self.autoplay:
                self.ai_step(now)
        elif self.mode == 1:                       # human defender
            if g.turn == "defender" and g.fw_left == 0:
                g.pass_defender()                  # nothing left to place
            elif g.turn == "attacker":
                self.ai_step(now)
        else:                                      # human attacker
            if g.turn == "defender":
                self.ai_step(now)

    # ------------------------------------------------------------------ input
    def cell_at(self, pos):
        x, y = pos
        c = (x - self.ox) // self.cell
        r = y // self.cell
        if 0 <= r < self.size and 0 <= c < self.size and x < GRID_PX:
            return (r, c)
        return None

    def handle_key(self, key):
        g = self.game
        now = pygame.time.get_ticks()
        if key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()
        elif key == pygame.K_m:
            self.mode = (self.mode + 1) % len(MODES)
            self.new_game(self.seed)
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
            self.algo = ALGO_NAMES[key - pygame.K_1]
        elif key == pygame.K_d:
            self.depth = self.depth % 4 + 1
        elif key == pygame.K_b:
            self.use_ab = not self.use_ab
        elif key == pygame.K_t:
            self.defender_kind = (self.defender_kind + 1) % len(DEFENDERS)
        elif key == pygame.K_s:
            self.size = SIZES[(SIZES.index(self.size) + 1) % len(SIZES)]
            self.new_game(self.seed)
        elif key == pygame.K_f:
            self.budget = BUDGETS[(BUDGETS.index(self.budget) + 1) % len(BUDGETS)]
            self.new_game(self.seed)
        elif key == pygame.K_n:
            self.new_game(self.seed + 1)
        elif key == pygame.K_r:
            self.new_game(self.seed)
        elif key == pygame.K_p:
            self.autoplay = not self.autoplay
        elif key == pygame.K_h:
            self.show_help = not self.show_help
        elif key == pygame.K_SPACE:
            if self.mode == 0 and not g.winner:
                self.ai_step(now)                  # single step
            elif self.mode == 1 and g.turn == "defender":
                g.pass_defender()
        elif self.mode == 2 and g.turn == "attacker":
            moves = {pygame.K_UP: (-1, 0), pygame.K_DOWN: (1, 0),
                     pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1)}
            if key in moves:
                d = moves[key]
                g.move_attacker((g.pos[0] + d[0], g.pos[1] + d[1]))
                self.next_action = now + 250

    def handle_click(self, pos):
        if self.mode == 1 and not self.game.winner:
            cell = self.cell_at(pos)
            if cell is not None:
                self.game.place_firewall(cell)
                self.next_action = pygame.time.get_ticks() + 300

    # ---------------------------------------------------------------- drawing
    def center(self, pos):
        return (self.ox + pos[1] * self.cell + self.cell // 2,
                pos[0] * self.cell + self.cell // 2)

    def plan(self):
        """Path the selected algorithm would take from the attacker's node."""
        g = self.game
        key = (g.pos, frozenset(g.net.firewalls), self.algo)
        if key != self._plan_key:
            self._plan_key = key
            self._plan = ALGORITHMS[self.algo](g.net, g.pos)
        return self._plan[0]

    def draw_grid(self):
        g, net, cs = self.game, self.game.net, self.cell
        pygame.draw.rect(self.screen, BG, (0, 0, GRID_PX, GRID_PX))
        for r in range(net.size):
            for c in range(net.size):
                rect = pygame.Rect(self.ox + c * cs, r * cs, cs - 2, cs - 2)
                p = (r, c)
                if p in net.firewalls:
                    pygame.draw.rect(self.screen, BLUE, rect, border_radius=4)
                    pygame.draw.line(self.screen, WHITE, rect.topleft, rect.bottomright, 3)
                    pygame.draw.line(self.screen, WHITE, rect.topright, rect.bottomleft, 3)
                else:
                    pygame.draw.rect(self.screen, cost_color(net.step_cost(p)), rect,
                                     border_radius=4)
                    if cs >= 34:
                        t = self.f_small.render(str(net.step_cost(p)), True, (20, 20, 25))
                        self.screen.blit(t, (rect.x + 4, rect.y + 3))

        # target (gold) and start marker
        tr = pygame.Rect(self.ox + net.target[1] * cs, net.target[0] * cs, cs - 2, cs - 2)
        pygame.draw.rect(self.screen, GOLD, tr, 4, border_radius=4)
        t = self.f_med.render("T", True, GOLD)
        self.screen.blit(t, t.get_rect(center=tr.center))
        sr = pygame.Rect(self.ox + net.start[1] * cs, net.start[0] * cs, cs - 2, cs - 2)
        pygame.draw.rect(self.screen, GREY, sr, 3, border_radius=4)

        # trail (where the attacker has been)
        if len(g.trail) > 1:
            pygame.draw.lines(self.screen, ORANGE, False,
                              [self.center(p) for p in g.trail], 3)

        # planned path of the selected algorithm
        if not g.winner:
            path = self.plan()
            if path and len(path) > 1:
                pts = [self.center(p) for p in path]
                pygame.draw.lines(self.screen, CYAN, False, pts, 2)
                for pt in pts[1:-1]:
                    pygame.draw.circle(self.screen, CYAN, pt, 3)

        # attacker
        pygame.draw.circle(self.screen, RED, self.center(g.pos), max(6, int(cs * 0.32)))
        pygame.draw.circle(self.screen, WHITE, self.center(g.pos), max(6, int(cs * 0.32)), 2)

        # hover highlight for the human defender
        if self.mode == 1 and not g.winner and g.turn == "defender":
            cell = self.cell_at(pygame.mouse.get_pos())
            if cell is not None:
                ok = g.can_place(cell)
                col = (120, 255, 140) if ok else (255, 90, 90)
                pygame.draw.rect(self.screen, col,
                                 (self.ox + cell[1] * cs, cell[0] * cs, cs - 2, cs - 2), 3,
                                 border_radius=4)

        # game over overlay
        if g.winner:
            overlay = pygame.Surface((GRID_PX, 150), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 190))
            self.screen.blit(overlay, (0, GRID_PX // 2 - 75))
            color = RED if g.winner == "attacker" else (110, 170, 255)
            title = "ATTACKER WINS" if g.winner == "attacker" else "DEFENDER WINS"
            t = self.f_big.render(title, True, color)
            self.screen.blit(t, t.get_rect(center=(GRID_PX // 2, GRID_PX // 2 - 25)))
            for i, line in enumerate(("Press N for a new network, R to replay this one",)):
                s = self.f_med.render(line, True, WHITE)
                self.screen.blit(s, s.get_rect(center=(GRID_PX // 2, GRID_PX // 2 + 30 + i * 26)))

    def draw_panel(self):
        g = self.game
        x0 = GRID_PX + 14
        pygame.draw.rect(self.screen, PANEL_BG, (GRID_PX, 0, PANEL_W, WIN_H))
        y = 12

        max_w = PANEL_W - 28                      # text must stay inside the panel

        def line(text, color=WHITE, font=None, gap=3):
            nonlocal y
            font = font or self.f_med
            parts = wrap(text, font, max_w) or [""]   # long text is wrapped, never cut off
            for part in parts:
                self.screen.blit(font.render(part, True, color), (x0, y))
                y += font.get_height() + (gap if part is parts[-1] else 1)

        line("NETWORK INTRUSION PURSUIT", GOLD, gap=8)
        line("Mode: " + MODES[self.mode], CYAN, self.f_small, 6)
        line(f"Attacker algorithm: {self.algo}")
        kind = DEFENDERS[self.defender_kind]
        if kind == "Minimax":
            line(f"Defender: Minimax, depth {self.depth}")
            line("Alpha-Beta pruning: " + ("ON" if self.use_ab else "OFF"),
                 (110, 230, 130) if self.use_ab else (255, 120, 110))
        elif kind == "MCTS":
            line("Defender: Monte Carlo Tree Search (100 simulations)")
        else:
            line("Defender: Random (baseline)")
        line(f"Network {self.size}x{self.size}   seed {self.seed}", GREY, self.f_small, 8)

        line(f"Turn: {g.turn.upper()}", RED if g.turn == "attacker" else (110, 170, 255))
        line(f"Cost spent: {g.spent} / detection limit {g.limit}")
        ratio = min(1.0, g.spent / g.limit) if g.limit else 1.0
        pygame.draw.rect(self.screen, (60, 64, 78), (x0, y, PANEL_W - 28, 12))
        pygame.draw.rect(self.screen, ORANGE if ratio < 0.85 else RED,
                         (x0, y, int((PANEL_W - 28) * ratio), 12))
        y += 20
        line(f"Steps: {g.steps}    Firewalls left: {g.fw_left}/{g.fw_total}")
        line(f"Optimal cost (no defence): {g.initial_cost}", GREY, self.f_small, 8)

        if self.att_stats:
            s = self.att_stats
            line(f"Attacker search: {s['expanded']} nodes, {s['time'] * 1000:.2f} ms",
                 WHITE, self.f_small)
            line(f"Planned path cost: {s['cost']}", WHITE, self.f_small)
        if self.def_stats:
            s = self.def_stats
            line(f"Defender search: {s['nodes']} nodes, {s['time'] * 1000:.0f} ms",
                 WHITE, self.f_small)
            line(f"Pruned branches: {s['pruned']}", WHITE, self.f_small, 8)
        y += 4
        for ln in wrap(g.message, self.f_small, PANEL_W - 28):
            line(ln, GOLD, self.f_small, 1)
        y += 8

        if self.show_help:
            help_lines = [
                "KEYS", "M mode   N new network   R restart",
                "1 BFS  2 DFS  3 Dijkstra  4 A*  5 Greedy",
                "D depth   B alpha-beta   T defender type   S size   F firewalls",
                "P autoplay   SPACE step / pass   H help",
                "Mouse click: place firewall (defender)",
                "Arrow keys: move (attacker)   ESC quit",
            ]
            for i, h in enumerate(help_lines):
                line(h, GOLD if i == 0 else GREY, self.f_small, 1)

    def draw(self):
        self.screen.fill(BG)
        self.draw_grid()
        self.draw_panel()
        pygame.display.flip()

    # -------------------------------------------------------------- main loop
    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)
            self.update(pygame.time.get_ticks())
            self.draw()
            self.clock.tick(30)


if __name__ == "__main__":
    App().run()
