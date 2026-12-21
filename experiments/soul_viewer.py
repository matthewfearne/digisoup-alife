"""Watch the v4 or v5 soul experiment live in pygame.

Each world runs the same code as soul_fullsim.py (v4) or soul_harsh.py (v5) and keeps its
own random stream, so a seed you watch here plays out exactly as it did in the experiment.

  python experiments/soul_viewer.py                          # v4, one world, condition 'parent'
  python experiments/soul_viewer.py --condition blank --seed 3
  python experiments/soul_viewer.py --compare blank parent   # side by side, same seed
  python experiments/soul_viewer.py --sim v5 --compare dead_10 stardust_100

Keys
  Space        pause / resume
  Up / Down    faster / slower
  M            colour critters by type, caution, fear, fear of the old spot, or energy
  J            jump ahead 250 ticks
  R            restart this seed        N   next seed
  C            next condition (single view)
  Click        a critter to see its soul
  Esc          quit
"""

import argparse
import math
import os
import random
import sys
import time
from collections import Counter

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import soul_fullsim as sf  # noqa: E402  (also puts the repo root on sys.path; --sim v5 swaps it)

TITLE = "DigiSoup v4: souls in the full sim"

W, H = 1500, 830
FPS = 30
BG = (16, 17, 22)
PANEL = (26, 28, 36)
TEXT = (226, 228, 234)
DIM = (150, 154, 166)
FAINT = (64, 68, 80)
FOOD = (196, 226, 160)
TOXIC_EDGE = (220, 96, 240)
OLD_EDGE = (246, 214, 90)
NEUTRAL = (46, 48, 58)
GOOD = (84, 214, 118)
BAD = (240, 70, 60)
BLIGHT_EDGE = (255, 140, 50)
ZONE_COLOURS = {"fertile": (32, 74, 44), "hot": (92, 46, 30), "cold": (30, 50, 92),
                "toxic": (108, 34, 122), "blight": (78, 84, 30)}
WORLD_COLOURS = [(120, 200, 255), (255, 170, 90)]
# Same colours as src/visualiser.py, so the critters look like they always have.
TYPE_COLOURS = {
    "proto": (0, 0, 255), "pred-like": (255, 0, 0), "giver": (0, 255, 0), "taker": (255, 255, 0),
    "balancer": (0, 255, 255), "hoarder": (128, 0, 128), "parasite": (255, 165, 0),
    "nomad": (128, 128, 128), "socialite": (255, 192, 203), "scavenger": (139, 69, 19),
    "defender": (0, 128, 0), "explorer": (75, 0, 130),
}
MODES = ["type", "caution", "fear", "old fear", "energy"]
MODE_HELP = {  # title, low end, high end
    "type": ("behaviour type", None, None),
    "caution": ("caution (rises with pain)", "calm", "wary"),
    "fear": ("fear of the toxic zone(s)", "none", "strong"),
    "old fear": ("fear of the old toxic spot", "none", "strong"),
    "energy": ("energy", "low", "full (300)"),
}
SPEEDS = [2, 5, 10, 20, 40, 80, 160]
DESCRIPTIONS = {
    "no_soul": "DigiSoup as it was: no souls, plain random walk",
    "blank": "souls on, but every critter starts blank",
    "parent": "children inherit their parent's soul",
    "tendency_only": "children inherit only their parent's caution",
    "reincarnated": "children get the soul of one recently dead critter",
    "reincarnated_many": "children get a blend of 5 recently dead souls",
    "other_world": "children get dead souls from a different world",
    "dead_1": "children get the soul of one recently dead critter",
    "dead_10": "children get a blend of 10 recently dead souls",
    "dead_100": "children get a blend of 100 recently dead souls",
    "strangers_100": "10 local dead souls + 90 from critters of another world",
    "stardust_100": "10 local dead souls + 90 star souls",
    "stars_100": "100 star souls: nothing that ever lived",
}
DONOR_CONDITIONS = {"other_world": "parent", "strangers_100": "blank"}


def toxics_of(w):
    return getattr(w, "toxics", [w.toxic])


def toxic_fear(c, w):
    zones = toxics_of(w)
    return sum(fear_of(c, z, w.scale) for z in zones) / len(zones)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def memory_colour(t):
    """t runs from -1 (strongest bad memory) to +1 (strongest good memory)."""
    m = abs(t) ** 0.6
    return lerp(NEUTRAL, GOOD, m) if t >= 0 else lerp(NEUTRAL, BAD, m)


def fear_of(c, zone, scale):
    m = c.mem
    return scale * (m[zone] - (sum(m) - m[zone]) / (sf.N_ZONES - 1))


def phase_label(t):
    if t < 500:
        return "settling in"
    if t < sf.CHANGE_AT:
        return "A: before the change"
    if t < 2000:
        return "B: just after the change"
    if t < sf.TOTAL_TICKS:
        return "C: late after the change"
    return "past the 3000 ticks"


def alive_in(c, world):
    return not (c.dead or c.energy <= 0 or c.age > c.max_age) and c in world.critters


class Run:
    """One world with its own random stream."""

    def __init__(self, seed, condition, donor=None):
        self.seed, self.condition = seed, condition
        self.world = sf.World(seed, condition, donor_snapshots=donor)
        self.state = random.getstate()
        self.avg_soul = None

    def step(self):
        random.setstate(self.state)
        self.world.step()
        self.state = random.getstate()

    def refresh_average_soul(self):
        w = self.world
        if not w.souls_on or not w.critters:
            self.avg_soul = None
            return
        total = [0.0] * sf.N_ZONES
        for c in w.critters:
            m = c.mem
            for z in range(sf.N_ZONES):
                total[z] += m[z]
        k = w.scale / len(w.critters)
        self.avg_soul = [v * k for v in total]


class Viewer:
    def __init__(self, args):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.fs = pygame.font.SysFont("consolas", 13)
        self.fm = pygame.font.SysFont("consolas", 15)
        self.fl = pygame.font.SysFont("segoeui", 20, bold=True)
        self.conditions = list(args.compare) if args.compare else [args.condition]
        self.compare = bool(args.compare)
        self.seed = args.seed
        self.speed_i = min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - args.speed))
        self.mode = MODES.index(args.mode)
        self.donors = {}
        self.paused = False
        self.selected = None          # (critter, run index)
        self.selected_death = None    # text once the selected critter dies
        self.banner = None
        self.banner_until = 0.0
        self.tps_ticks, self.tps_time, self.tps = 0, time.time(), 0.0
        self.frame = 0
        self.quit = False
        self.layout()
        self.restart()

    # --- setup -----------------------------------------------------------------
    def layout(self):
        if self.compare:
            self.maps = [pygame.Rect(15, 55, 520, 520), pygame.Rect(550, 55, 520, 520)]
            self.infos = [(15, 588, 520), (550, 588, 520)]
            self.px, self.pw = 1090, 395
        else:
            self.maps = [pygame.Rect(15, 55, 760, 760)]
            self.infos = [(795, 55, 690)]
            self.px, self.pw = 795, 690

    def donor_for(self, seed, cond):
        if seed not in self.donors:
            saved = random.getstate()
            donor = sf.World(seed + 500_000, DONOR_CONDITIONS[cond], record_snapshots=True)
            for t in range(sf.TOTAL_TICKS):
                donor.step()
                if t % 30 == 0:
                    self.pump_quit()
                    if self.quit:
                        break
                    self.overlay(f"Raising souls in another world for '{cond}'... "
                                 f"tick {t} / {sf.TOTAL_TICKS}", t / sf.TOTAL_TICKS)
            random.setstate(saved)
            self.donors[seed] = donor.snapshots
        return self.donors[seed]

    def restart(self):
        self.runs = []
        for cond in self.conditions:
            donor = self.donor_for(self.seed, cond) if cond in DONOR_CONDITIONS else None
            if self.quit:
                return
            self.runs.append(Run(self.seed, cond, donor))
        self.selected = self.selected_death = None
        self.announced_change = self.announced_end = self.blight_shown = False
        self.banner = None
        for r in self.runs:
            r.refresh_average_soul()

    # --- running ---------------------------------------------------------------
    def tick_all(self):
        for r in self.runs:
            r.step()
        self.tps_ticks += 1
        t = self.runs[0].world.tick
        if t >= sf.CHANGE_AT and not self.announced_change:
            self.announced_change = True
            self.show_banner("The world changed: a toxic zone moved, and its old spot "
                             "is now fertile ground.")
        elif getattr(self.runs[0].world, "blight_active", False) and not self.blight_shown:
            self.blight_shown = True
            self.show_banner("Blight! The blight zone turns deadly for 25 ticks.", 2.5)
        if not getattr(self.runs[0].world, "blight_active", False):
            self.blight_shown = False
        if t >= sf.TOTAL_TICKS and not self.announced_end:
            self.announced_end = True
            self.paused = True
            self.show_banner("That's the experiment's full 3000 ticks. Space keeps it going.")

    def jump(self, ticks):
        target = self.runs[0].world.tick + ticks
        while self.runs[0].world.tick < target and not self.quit:
            self.tick_all()
            if self.runs[0].world.tick % 25 == 0:
                self.pump_quit()
                left = target - self.runs[0].world.tick
                self.overlay(f"Jumping ahead... tick {self.runs[0].world.tick}", 1 - left / ticks)
        for r in self.runs:
            r.refresh_average_soul()

    def show_banner(self, text, seconds=6.0):
        self.banner, self.banner_until = text, time.time() + seconds

    def pump_quit(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                self.quit = True

    def overlay(self, text, frac):
        s = self.screen
        box = pygame.Rect(W // 2 - 330, H // 2 - 40, 660, 80)
        pygame.draw.rect(s, PANEL, box, border_radius=8)
        pygame.draw.rect(s, FAINT, box, 1, border_radius=8)
        s.blit(self.fm.render(text, True, TEXT), (box.x + 20, box.y + 14))
        bar = pygame.Rect(box.x + 20, box.y + 46, box.w - 40, 12)
        pygame.draw.rect(s, NEUTRAL, bar)
        pygame.draw.rect(s, WORLD_COLOURS[0], (bar.x, bar.y, int(bar.w * max(0, min(1, frac))), bar.h))
        pygame.display.flip()

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.quit = True
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.quit = True
            elif k == pygame.K_SPACE:
                self.paused = not self.paused
            elif k == pygame.K_UP:
                self.speed_i = min(len(SPEEDS) - 1, self.speed_i + 1)
            elif k == pygame.K_DOWN:
                self.speed_i = max(0, self.speed_i - 1)
            elif k == pygame.K_m:
                self.mode = (self.mode + 1) % len(MODES)
            elif k == pygame.K_j:
                self.jump(250)
                self.clock.tick()
            elif k == pygame.K_r:
                self.restart()
            elif k == pygame.K_n:
                self.seed += 1
                self.restart()
            elif k == pygame.K_c and not self.compare:
                i = sf.CONDITIONS.index(self.conditions[0])
                self.conditions = [sf.CONDITIONS[(i + 1) % len(sf.CONDITIONS)]]
                self.restart()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.select_at(e.pos)

    def select_at(self, pos):
        for i, rect in enumerate(self.maps):
            if rect.collidepoint(pos):
                k = rect.w / sf.WIDTH
                best, best_d = None, 12.0
                for c in self.runs[i].world.critters:
                    d = math.hypot(rect.x + c.x * k - pos[0], rect.y + c.y * k - pos[1])
                    if d < best_d:
                        best, best_d = c, d
                self.selected = (best, i) if best else None
                self.selected_death = None
                return

    # --- drawing ---------------------------------------------------------------
    def text(self, font, s, pos, colour=TEXT):
        img = font.render(s, True, colour)
        self.screen.blit(img, pos)
        return img.get_width()

    def critter_colour(self, c, w, mode):
        if mode == "type":
            return TYPE_COLOURS.get(c.type_, TEXT)
        if mode == "caution":
            return lerp((92, 96, 108), (255, 84, 60), c.caution / 0.5)
        if mode == "energy":
            return lerp((70, 30, 30), (90, 255, 120), c.energy / 300)
        if not w.souls_on or (mode == "old fear" and w.old_spot is None):
            return (92, 96, 108)
        fear = toxic_fear(c, w) if mode == "fear" else fear_of(c, w.old_spot, w.scale)
        return lerp((92, 96, 108), (255, 224, 70), -fear / 1.5)

    def dashed_rect(self, rect, colour, dash=8):
        x0, y0, x1, y1 = rect.left, rect.top, rect.right, rect.bottom
        for x in range(x0, x1, dash * 2):
            pygame.draw.line(self.screen, colour, (x, y0), (min(x + dash, x1), y0), 2)
            pygame.draw.line(self.screen, colour, (x, y1), (min(x + dash, x1), y1), 2)
        for y in range(y0, y1, dash * 2):
            pygame.draw.line(self.screen, colour, (x0, y), (x0, min(y + dash, y1)), 2)
            pygame.draw.line(self.screen, colour, (x1, y), (x1, min(y + dash, y1)), 2)

    def zone_rect(self, rect, z):
        zp = rect.w / sf.ZONE_COLS
        zy, zx = divmod(z, sf.ZONE_COLS)
        x0, y0 = round(rect.x + zx * zp), round(rect.y + zy * zp)
        return pygame.Rect(x0, y0, round(rect.x + (zx + 1) * zp) - x0, round(rect.y + (zy + 1) * zp) - y0)

    def draw_map(self, i):
        s, rect, run = self.screen, self.maps[i], self.runs[i]
        w, mode = run.world, MODES[self.mode]
        k = rect.w / sf.WIDTH
        for z in range(sf.N_ZONES):
            pygame.draw.rect(s, ZONE_COLOURS[w.zone_kind(z)], self.zone_rect(rect, z))
        for z in range(sf.N_ZONES):
            pygame.draw.rect(s, BG, self.zone_rect(rect, z), 1)
        for fx, fy in w.food_items():
            s.fill(FOOD, (int(rect.x + fx * k) - 1, int(rect.y + fy * k) - 1, 2, 2))
        for z in toxics_of(w):
            tr = self.zone_rect(rect, z)
            pygame.draw.rect(s, TOXIC_EDGE, tr, 3)
            self.text(self.fs, "TOXIC", (tr.x + 6, tr.y + 5), TOXIC_EDGE)
        if hasattr(w, "blight"):
            br = self.zone_rect(rect, w.blight)
            if w.blight_active:
                pygame.draw.rect(s, BAD, br, 4)
                self.text(self.fs, "BLIGHT!", (br.x + 6, br.y + 5), BAD)
            else:
                self.dashed_rect(br.inflate(-4, -4), BLIGHT_EDGE)
                self.text(self.fs, "blight (calm)", (br.x + 6, br.y + 5), BLIGHT_EDGE)
        if w.old_spot is not None:
            orr = self.zone_rect(rect, w.old_spot)
            self.dashed_rect(orr.inflate(-4, -4), OLD_EDGE)
            self.text(self.fs, "old toxic spot", (orr.x + 6, orr.y + 5), OLD_EDGE)
            self.text(self.fs, "(now food)", (orr.x + 6, orr.y + 19), OLD_EDGE)
        radius = 3 if rect.w >= 700 else 2
        for c in w.critters:
            pygame.draw.circle(s, self.critter_colour(c, w, mode),
                               (int(rect.x + c.x * k), int(rect.y + c.y * k)), radius)
        if self.selected and self.selected[1] == i and alive_in(self.selected[0], w):
            c = self.selected[0]
            pygame.draw.circle(s, TEXT, (int(rect.x + c.x * k), int(rect.y + c.y * k)), 9, 2)
        pygame.draw.rect(s, FAINT, rect, 1)
        label = f" {run.condition} "
        img = self.fm.render(label, True, WORLD_COLOURS[i] if self.compare else TEXT)
        bg = pygame.Surface((img.get_width() + 6, img.get_height() + 4), pygame.SRCALPHA)
        bg.fill((10, 10, 14, 200))
        s.blit(bg, (rect.right - bg.get_width() - 6, rect.bottom - bg.get_height() - 6))
        s.blit(img, (rect.right - bg.get_width() - 3, rect.bottom - bg.get_height() - 4))

    def heatmap(self, mem, x, y, cell, w, title):
        self.text(self.fs, title, (x, y), DIM)
        y += 18
        # Colours are scaled to this soul's strongest memory, so faint souls still show their shape.
        peak = max(0.05, max((abs(v) for v in mem), default=0.0)) if mem else 1.0
        for z in range(sf.N_ZONES):
            zy, zx = divmod(z, sf.ZONE_COLS)
            r = pygame.Rect(x + zx * cell, y + zy * cell, cell - 2, cell - 2)
            pygame.draw.rect(self.screen, memory_colour(mem[z] / peak) if mem else NEUTRAL, r)
            if z in toxics_of(w):
                pygame.draw.rect(self.screen, TOXIC_EDGE, r, 2)
            elif z == w.old_spot:
                pygame.draw.rect(self.screen, OLD_EDGE, r, 2)
            elif z == getattr(w, "blight", None):
                pygame.draw.rect(self.screen, BLIGHT_EDGE, r, 2)
        y += sf.ZONE_COLS * cell + 2
        pygame.draw.rect(self.screen, BAD, (x, y + 4, 9, 9))
        self.text(self.fs, "bad", (x + 13, y), DIM)
        pygame.draw.rect(self.screen, GOOD, (x + 50, y + 4, 9, 9))
        self.text(self.fs, "good", (x + 63, y), DIM)
        return y + 16

    def last_rate(self, run, key):
        rows = run.world.rows
        return rows[-1][key] if rows else None

    def draw_info(self, i):
        x, y, width = self.infos[i]
        run, w = self.runs[i], self.runs[i].world
        colour = WORLD_COLOURS[i] if self.compare else TEXT
        self.text(self.fl, run.condition, (x, y), colour)
        self.text(self.fs, f"seed {run.seed}", (x + width - 230, y + 8), DIM)
        y0 = y
        y += 30
        self.text(self.fs, DESCRIPTIONS.get(run.condition, ""), (x, y), DIM)
        y += 22
        n = len(w.critters)
        energy = sum(c.energy for c in w.critters) / n if n else 0
        types = Counter(c.type_ for c in w.critters)
        sharing = sum(types[t] for t in sf.SHARING_TYPES) / n if n else 0
        tox, old = self.last_rate(run, "toxic_rate"), self.last_rate(run, "old_rate")
        pct = (lambda v: "-" if v is None else f"{v:.2%}")
        lines = [
            (f"tick {w.tick} / {sf.TOTAL_TICKS}", TEXT),
            (phase_label(w.tick), DIM),
            (f"critters {n}  food {w.food_count}  energy {energy:.0f}", TEXT),
            (f"in toxic zone{'s' if len(toxics_of(w)) > 1 else ' '} {pct(tox)}", TEXT),
            (f"on old spot    {pct(old)}" if w.old_spot is not None
             else f"old spot: none until tick {sf.CHANGE_AT}", TEXT),
            ("(share of critter-time, last 100 ticks)", DIM),
            (f"sharing types {sharing:.0%}", TEXT),
        ]
        if hasattr(w, "blight"):
            lines.insert(6, ("blight: STRIKING NOW" if w.blight_active else "blight: calm", TEXT))
        if w.souls_on:
            caution = sum(c.caution for c in w.critters) / n if n else 0
            lines.append((f"pool {len(w.pool)} souls  caution {caution:.3f}", TEXT))
        else:
            lines.append(("no souls in this condition", DIM))
        for line, colour in lines:
            self.text(self.fm if colour is TEXT else self.fs, line, (x, y + (0 if colour is TEXT else 2)), colour)
            y += 20 if colour is TEXT else 17
        if w.souls_on:
            self.heatmap(run.avg_soul, x + width - 160, y0 + 26, 29, w, "average soul")

    def draw_legend(self, x, y, width):
        mode = MODES[self.mode]
        title, low, high = MODE_HELP[mode]
        self.text(self.fm, f"Colour (M): {title}", (x, y), TEXT)
        y += 24
        if mode == "type":
            cols = 4 if width > 500 else 3
            cw = width // cols
            for j, t in enumerate(sf.CRITTER_TYPES):
                cx, cy = x + (j % cols) * cw, y + (j // cols) * 17
                pygame.draw.circle(self.screen, TYPE_COLOURS[t], (cx + 6, cy + 8), 5)
                self.text(self.fs, t, (cx + 16, cy + 1), DIM)
            return y + ((len(sf.CRITTER_TYPES) + cols - 1) // cols) * 17 + 8
        lo, hi = {"caution": ((92, 96, 108), (255, 84, 60)), "energy": ((70, 30, 30), (90, 255, 120))}.get(
            mode, ((92, 96, 108), (255, 224, 70)))
        for j in range(200):
            pygame.draw.line(self.screen, lerp(lo, hi, j / 199), (x + j, y + 2), (x + j, y + 14))
        self.text(self.fs, low, (x, y + 18), DIM)
        hi_img = self.fs.render(high, True, DIM)
        self.screen.blit(hi_img, (x + 200 - hi_img.get_width(), y + 18))
        return y + 40

    def draw_graph(self, x, y, width, height):
        s = self.screen
        self.text(self.fs, "Share of critter-time per 100 ticks", (x, y), DIM)
        self.text(self.fs, "line = in the toxic zone, dots = on the old spot", (x, y + 15), DIM)
        y += 33
        box = pygame.Rect(x, y, width, height)
        pygame.draw.rect(s, PANEL, box)
        pygame.draw.rect(s, FAINT, box, 1)
        tmax = max(sf.TOTAL_TICKS, self.runs[0].world.tick)
        vmax = 0.02
        for r in self.runs:
            for row in r.world.rows:
                vmax = max(vmax, row["toxic_rate"], row["old_rate"])
        vmax *= 1.15

        def pt(t, v):
            return (box.x + 4 + (box.w - 8) * t / tmax, box.bottom - 4 - (box.h - 8) * v / vmax)

        cx = pt(sf.CHANGE_AT, 0)[0]
        for yy in range(box.y + 2, box.bottom - 2, 8):
            pygame.draw.line(s, FAINT, (cx, yy), (cx, yy + 4))
        self.text(self.fs, "world changes", (cx + 4, box.y + 4), DIM)
        self.text(self.fs, f"{vmax:.1%}", (box.right - 52, box.y + 4), DIM)
        for i, r in enumerate(self.runs):
            col = WORLD_COLOURS[i] if self.compare else WORLD_COLOURS[0]
            rows = r.world.rows
            pts = [pt(row["tick_end"] - sf.WINDOW / 2, row["toxic_rate"]) for row in rows]
            if len(pts) > 1:
                pygame.draw.lines(s, col, False, pts, 2)
            for row in rows:
                if row["tick_end"] > sf.CHANGE_AT:
                    pygame.draw.circle(s, col, pt(row["tick_end"] - sf.WINDOW / 2, row["old_rate"]), 3)
        y = box.bottom + 6
        if self.compare:
            xx = x
            for i, r in enumerate(self.runs):
                pygame.draw.line(s, WORLD_COLOURS[i], (xx, y + 8), (xx + 18, y + 8), 2)
                xx += 24 + self.text(self.fs, r.condition, (xx + 24, y + 1), DIM) + 20
            y += 20
        return y

    def draw_selected(self, x, y, width):
        self.text(self.fm, "Selected critter", (x, y), TEXT)
        y += 22
        if not self.selected:
            self.text(self.fs, "Click a critter on the map to see its soul.", (x, y), DIM)
            return
        c, i = self.selected
        run = self.runs[i]
        w = run.world
        alive = alive_in(c, w)
        if not alive and self.selected_death is None:
            cause = c.cause or ("eaten" if c.dead else "old age" if c.age > c.max_age else "starved")
            cause = {"age": "old age", "predation": "eaten"}.get(cause, cause)
            after = " Its soul went into the pool." if w.souls_on else ""
            self.selected_death = f"Died at tick {w.tick} ({cause}).{after}"
        where = f" in the {'left' if i == 0 else 'right'} world ({run.condition})" if self.compare else ""
        lines = [f"type {c.type_}{where}",
                 f"energy {c.energy:.0f}   age {c.age} of {c.max_age}"]
        if w.souls_on:
            lines.append(f"caution {c.caution:.3f}   {'hurt last tick' if c.hurt else 'not hurt'}")
            lines.append(f"fear of toxic zone{'s' if len(toxics_of(w)) > 1 else ''} {toxic_fear(c, w):+.2f}")
            if hasattr(w, "blight"):
                lines.append(f"fear of blight zone {fear_of(c, w.blight, w.scale):+.2f}")
            if w.old_spot is not None:
                lines.append(f"fear of old spot {fear_of(c, w.old_spot, w.scale):+.2f}")
        else:
            lines.append("no soul in this condition")
        if self.selected_death:
            lines.append(self.selected_death)
        for line in lines:
            self.text(self.fs, line, (x, y), OLD_EDGE if line == self.selected_death else TEXT)
            y += 18
        if w.souls_on:
            self.heatmap(c.soul()[0], x + width - 165, y - 18 * len(lines) - 22, 27, w, "its soul")

    def draw(self):
        s = self.screen
        s.fill(BG)
        self.text(self.fl, TITLE, (15, 14))
        state = "PAUSED" if self.paused else f"speed {SPEEDS[self.speed_i]} ticks/s (actual {self.tps:.0f})"
        self.text(self.fm, state, (430, 20), OLD_EDGE if self.paused else DIM)
        for i in range(len(self.runs)):
            self.draw_map(i)
        if self.compare:
            for i in range(len(self.runs)):
                self.draw_info(i)
        pygame.draw.rect(s, PANEL, (self.px - 8, 55, self.pw + 8, H - 70), border_radius=6)
        if self.compare:
            y = self.draw_legend(self.px, 63, self.pw)
        else:
            self.draw_info(0)
            y = self.draw_legend(self.px, 280, self.pw)
        y = self.draw_graph(self.px, y + 4, self.pw - 10, 170)
        self.draw_selected(self.px, y + 10, self.pw - 10)
        help_lines = ["Space pause   Up/Down speed   M colour   J jump 250 ticks",
                      "R restart   N next seed" + ("   C next condition" if not self.compare else "")
                      + "   click a critter   Esc quit"]
        for j, line in enumerate(help_lines):
            self.text(self.fs, line, (self.px, H - 50 + j * 17), DIM)
        if self.banner and time.time() < self.banner_until:
            img = self.fm.render(self.banner, True, BG)
            box = pygame.Rect(0, 0, img.get_width() + 30, img.get_height() + 16)
            box.midtop = (self.maps[-1].right // 2 + 8, 64)
            pygame.draw.rect(s, OLD_EDGE, box, border_radius=6)
            s.blit(img, (box.x + 15, box.y + 8))
        pygame.display.flip()

    # --- main loop ---------------------------------------------------------------
    def run(self, jump_to=0, frames=0, screenshot=None):
        if jump_to and not self.quit:
            self.jump(jump_to)
        self.clock.tick()
        acc = 0.0
        while not self.quit:
            dt = self.clock.tick(FPS) / 1000.0
            for e in pygame.event.get():
                self.handle(e)
            if not self.paused and not self.quit:
                # Never more ticks per frame than the chosen speed needs: if the sim can't keep
                # up, it runs slower rather than jumping ahead in big steps.
                cap = max(1, math.ceil(SPEEDS[self.speed_i] / FPS))
                acc += SPEEDS[self.speed_i] * dt
                n = min(int(acc), cap)
                acc = 0.0 if n == cap else acc - n
                for _ in range(n):
                    self.tick_all()
                    if self.paused:
                        break
            if self.frame % 5 == 0:
                for r in self.runs:
                    r.refresh_average_soul()
            now = time.time()
            if now - self.tps_time >= 1.0:
                self.tps = self.tps_ticks / (now - self.tps_time)
                self.tps_ticks, self.tps_time = 0, now
            if self.quit:
                break
            self.draw()
            self.frame += 1
            if frames and self.frame >= frames:
                if screenshot:
                    pygame.image.save(self.screen, screenshot)
                break
        pygame.quit()


def main():
    global sf, TITLE
    p = argparse.ArgumentParser(description="Watch the v4 or v5 soul experiment in pygame")
    p.add_argument("--sim", default="v4", choices=["v4", "v5"],
                   help="v4: the full DigiSoup sim; v5: the harsh, varied world with many souls")
    p.add_argument("--condition", default="parent")
    p.add_argument("--compare", nargs=2, metavar=("LEFT", "RIGHT"),
                   help="two conditions side by side on the same seed")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--speed", type=int, default=20, help="ticks per second to aim for")
    p.add_argument("--mode", default="type", choices=MODES, help="what critter colour shows")
    p.add_argument("--jump", type=int, default=0, help="start this many ticks in")
    p.add_argument("--frames", type=int, default=0, help="quit after this many frames (testing)")
    p.add_argument("--screenshot", default=None, help="save the last frame here (testing)")
    args = p.parse_args()
    if args.sim == "v5":
        import soul_harsh
        sf = soul_harsh
        TITLE = "DigiSoup v5: a harsh world, many souls"
    for cond in (args.compare or [args.condition]):
        if cond not in sf.CONDITIONS:
            p.error(f"unknown condition {cond} for {args.sim}; choose from {', '.join(sf.CONDITIONS)}")
    Viewer(args).run(jump_to=args.jump, frames=args.frames, screenshot=args.screenshot)


if __name__ == "__main__":
    main()
