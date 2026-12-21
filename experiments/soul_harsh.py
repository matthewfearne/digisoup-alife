"""Soul inheritance experiment, v5: a harsh, varied DigiSoup world, and souls made of many sources.

Builds on v4 (soul_fullsim.py): the full DigiSoup sim, extended by subclassing, with
src/ unchanged. Design and predictions are in PREDICTIONS_v5.md, written before any run.

Harsher:
  - living costs UPKEEP_MULT times more (energy_cost and the hot-zone cost)
  - sharing moves energy instead of creating it (DigiSoup's gift sizes, giver pays them)
  - a child starts with CHILD_ENERGY, paid by the parent
More varied:
  - two toxic zones, and a blight zone: a food zone that turns deadly for BLIGHT_FOR ticks
    every BLIGHT_EVERY ticks
  - at CHANGE_AT the first toxic zone turns fertile (the old spot) and a new one appears
Many souls:
  - blends of 1, 10 or 100 recently dead local souls
  - 10 local souls blended with 90 souls of critters from a different world (strangers)
  - 10 local souls blended with 90 star souls, and a soul made of 100 star souls
A star soul is a pattern no living thing learned: where energy is born in some other world
(+STAR_GLOW for its food zones, 0 elsewhere), with zero caution.

Run:
  python experiments/soul_harsh.py                 # explore seeds 0-29
  python experiments/soul_harsh.py --confirm       # held-out seeds 1000-1059, once
  python experiments/soul_viewer.py --sim v5       # watch it
"""

import argparse
import csv
import math
import multiprocessing
import os
import random
import statistics
import sys
import time
from collections import Counter, deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import soul_fullsim as v4  # noqa: E402  (also puts the repo root on sys.path)
from soul_fullsim import (CELLS, CRITTER_TYPES, N_ZONES, SHARING_TYPES, ZONE_COLS,  # noqa: E402
                          ZONE_NEIGHBOURS, ZONE_PX, blend, cell_of, paired_diff, relative_fear,
                          zone_centre, zone_of)
from src.critter import HEIGHT, WIDTH  # noqa: E402

# --- carried over from DigiSoup and v4 -------------------------------------------
START_CRITTERS, START_FOOD = v4.START_CRITTERS, v4.START_FOOD
FOOD_SPAWN_CHANCE, FOOD_SPAWN_TRIES = v4.FOOD_SPAWN_CHANCE, v4.FOOD_SPAWN_TRIES
SPAWN_CHANCE, TYPE_EVERY = v4.SPAWN_CHANCE, v4.TYPE_EVERY
LEARN_RATE, FORGET = v4.LEARN_RATE, v4.FORGET
BASE_STEER, CAUTION_STEER, FLINCH_JUMP = v4.BASE_STEER, v4.CAUTION_STEER, v4.FLINCH_JUMP
CAUTION_GAIN, CAUTION_DECAY = v4.CAUTION_GAIN, v4.CAUTION_DECAY
POOL_SIZE, WINDOW = v4.POOL_SIZE, v4.WINDOW
TOTAL_TICKS, CHANGE_AT, PHASES = v4.TOTAL_TICKS, v4.CHANGE_AT, v4.PHASES

# --- v5: harsher ---------------------------------------------------------------------
UPKEEP_MULT = 10.0
CHILD_ENERGY = 150.0         # DigiSoup's newborn energy, but now paid by the parent
REPRO_RESERVE = 100.0        # the parent keeps at least DigiSoup's predation line after paying
GIFTS = {"giver": 10.0, "taker": 2.0}
DEFAULT_GIFT = 5.0
PAIN = -2.0

# --- v5: more varied -------------------------------------------------------------------
TOXIC_DAMAGE = 3.0
BLIGHT_DAMAGE = 8.0
BLIGHT_START, BLIGHT_EVERY, BLIGHT_FOR = 125, 250, 25
FOOD_KINDS = ("fertile", "blight")

# --- v5: many souls and stars ---------------------------------------------------------
GALAXY_SIZE = 1000
STAR_GLOW = 1.0
LOCAL_IN_MIX = 10
FOREIGN_IN_MIX = 90

CONDITIONS = ["no_soul", "blank", "parent", "dead_1", "dead_10", "dead_100",
              "strangers_100", "stardust_100", "stars_100"]
STAR_CONDITIONS = {"stardust_100", "stars_100"}
EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(1000, 1060)


def blight_active(t):
    return t >= BLIGHT_START and (t - BLIGHT_START) % BLIGHT_EVERY < BLIGHT_FOR


def star_soul(rng):
    """Where energy is born in a random other world, felt by nothing: no caution."""
    kinds = [rng.choice(["hot", "cold", "fertile"]) for _ in range(N_ZONES)]
    a, b, c = rng.sample(range(N_ZONES), 3)
    kinds[a] = kinds[b] = "toxic"
    kinds[c] = "blight"
    return [STAR_GLOW if k in FOOD_KINDS else 0.0 for k in kinds], 0.0


class HarshCritter(v4.SoulCritter):
    """v4's SoulCritter in the harsh world: dearer living, conserved sharing and births."""

    def move(self, zones):
        if self.dead:
            return
        w = self.world
        start_energy = self.energy
        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])

        if w.souls_on and self.hurt and random.random() < self.caution:
            angle = random.uniform(0, 2 * math.pi)           # flinch
            self.x += math.cos(angle) * move_dist * FLINCH_JUMP
            self.y += math.sin(angle) * move_dist * FLINCH_JUMP
        elif w.souls_on and random.random() < BASE_STEER + CAUTION_STEER * self.caution:
            here = zone_of(self.x, self.y)                   # steer by memory
            options = [here] + ZONE_NEIGHBOURS[here]
            best = max(self.mem[z] for z in options)
            target = random.choice([z for z in options if self.mem[z] == best])
            if target == here:
                self._random_step(move_dist)
            else:
                tx, ty = zone_centre(target)
                dx, dy = tx - self.x, ty - self.y
                norm = math.hypot(dx, dy) or 1.0
                self.x += dx / norm * move_dist
                self.y += dy / norm * move_dist
        else:
            self._random_step(move_dist)                     # DigiSoup's random walk

        self.x = max(0, min(WIDTH, self.x))
        self.y = max(0, min(HEIGHT, self.y))
        distance = ((self.x - old_x) ** 2 + (self.y - old_y) ** 2) ** 0.5
        self.move_history.append(distance)
        if len(self.move_history) > 10:
            self.move_history.pop(0)

        # DigiSoup's zone costs, ten times dearer, plus toxic and blight damage.
        zone = self.get_zone(zones)
        cost = self.genome["energy_cost"] * UPKEEP_MULT
        if zone == "hot":
            self.energy -= cost * (1.5 - self.genome["temp_tol"])
        elif zone == "cold":
            self.genome["repro_chance"] = 0.05 * self.genome["temp_tol"]
        else:
            self.energy -= cost
        if zone == "toxic":
            self.energy -= TOXIC_DAMAGE
        elif zone == "blight" and w.blight_active:
            self.energy -= BLIGHT_DAMAGE
        self.energy = max(0, self.energy)
        self.gain = self.energy - start_energy

    def learn(self, delta):
        s = self.world.scale
        z = zone_of(self.x, self.y)
        m = self.mem[z] * s
        m += LEARN_RATE * (delta - m)
        self.mem[z] = m / s
        self.hurt = delta < PAIN
        if self.hurt:
            self.caution += CAUTION_GAIN * (1 - self.caution)
        else:
            self.caution *= CAUTION_DECAY

    def interact(self, critters, food, logger=None, grid=None, per_ud_events=None, ud=None):
        """DigiSoup's interact(), except that sharing moves energy instead of creating it."""
        if self.dead:
            return
        gx, gy = self.get_grid_pos()
        max_cols, max_rows = len(grid[0]), len(grid)
        reach = self.genome["interact_range"]
        interactions = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                cx, cy = gx + dx, gy + dy
                if not (0 <= cx < max_cols and 0 <= cy < max_rows):
                    continue
                for c in list(grid[cy][cx]):
                    if c is self or c.dead:
                        continue
                    if abs(c.x - self.x) < reach and abs(c.y - self.y) < reach:
                        interactions += 1
                        if self.energy < 100:                 # predation, as in DigiSoup
                            c.dead = True
                            c.energy = 0
                            self.energy += 40
                            self.eat_history.append(1)
                            self.share_history.append(0)
                            continue
                        if self.energy > 200:                 # sharing, conserved
                            gift = GIFTS.get(self.type_, DEFAULT_GIFT)
                            c.energy += gift
                            self.energy -= gift
                            self.eat_history.append(0)
                            self.share_history.append(1)
                        else:
                            self.eat_history.append(0)
                            self.share_history.append(0)
        self.interaction_history.append(interactions)
        if len(self.interaction_history) > 10:
            self.interaction_history.pop(0)
        self.energy = min(300, self.energy)
        self.energy_history.append(self.energy)
        if len(self.energy_history) > 10:
            self.energy_history.pop(0)

    def reproduce(self, critters, per_ud_events=None, ud=None):
        if self.dead or len(critters) > 600:
            return
        if self.energy > REPRO_RESERVE + CHILD_ENERGY and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution = self.world.child_soul(self)
            child = HarshCritter(cx, cy, child_genome, self.world, memory, caution)
            child.energy = CHILD_ENERGY
            self.energy -= CHILD_ENERGY
            critters.append(child)
            self.world.win["births"] += 1


class World:
    """One run of the harsh world under one condition. Call step() once per tick."""

    def __init__(self, seed, condition, donor_snapshots=None, record_snapshots=False):
        random.seed(seed)  # DigiSoup's Critter uses the global random module
        self.seed = seed
        self.condition = condition
        self.souls_on = condition != "no_soul"
        self.donor_snapshots = donor_snapshots or {}
        self.record_snapshots = record_snapshots
        self.snapshots = {}
        self.tick = 0
        self.scale = 1.0
        self.keep = 1.0 - FORGET
        self.blight_active = False

        self.zones = [[random.choice(["hot", "cold", "fertile"]) for _ in range(ZONE_COLS)]
                      for _ in range(ZONE_COLS)]
        placement = random.Random(seed * 7_919 + 17)
        a, b, blight, nxt = placement.sample(range(N_ZONES), 4)
        self.toxics = [a, b]
        self.toxic = a                 # the toxic zone that moves at the change
        self.blight = blight
        self.next_toxic = nxt
        self.old_spot = None
        for z in self.toxics:
            self._set_zone(z, "toxic")
        self._set_zone(self.blight, "blight")

        self.grid = [[[] for _ in range(CELLS)] for _ in range(CELLS)]
        self.food = [[[] for _ in range(CELLS)] for _ in range(CELLS)]
        self.food_count = 0
        self.critters = [HarshCritter(random.randint(0, WIDTH), random.randint(0, HEIGHT), None, self)
                         for _ in range(START_CRITTERS)]
        for _ in range(START_FOOD):
            self.add_food(random.randint(0, WIDTH), random.randint(0, HEIGHT))
        for z in self.toxics:
            self._rot_food(z)

        if condition in STAR_CONDITIONS:
            sky = random.Random(seed * 31 + 7)
            self.galaxy = [star_soul(sky) for _ in range(GALAXY_SIZE)]
        else:
            self.galaxy = []
        self.pool = deque(maxlen=POOL_SIZE)
        self.rows = []
        self.win = Counter()

    # --- world helpers ---
    def _set_zone(self, z, kind):
        zy, zx = divmod(z, ZONE_COLS)
        self.zones[zy][zx] = kind

    def zone_kind(self, z):
        zy, zx = divmod(z, ZONE_COLS)
        return self.zones[zy][zx]

    def add_food(self, x, y):
        self.food[cell_of(y)][cell_of(x)].append((x, y))
        self.food_count += 1

    def _rot_food(self, z):
        for row in self.food:
            for cx, cell in enumerate(row):
                kept = [f for f in cell if zone_of(f[0], f[1]) != z]
                self.food_count -= len(cell) - len(kept)
                row[cx] = kept

    def food_items(self):
        for row in self.food:
            for cell in row:
                yield from cell

    def change_world(self):
        self._set_zone(self.toxic, "fertile")
        self.old_spot = self.toxic
        self.toxic = self.next_toxic
        self.toxics = [self.toxic, self.toxics[1]]
        self._set_zone(self.toxic, "toxic")
        self._rot_food(self.toxic)

    # --- souls ---
    def _local(self, k):
        if not self.pool:
            return []
        picks = random.sample(range(len(self.pool)), min(k, len(self.pool)))
        return [self.pool[i] for i in picks]

    def child_soul(self, parent):
        c = self.condition
        if c in ("no_soul", "blank"):
            return None, 0.0
        if c == "parent":
            return parent.soul()
        if c == "dead_1":
            souls = self._local(1)
        elif c == "dead_10":
            souls = self._local(10)
        elif c == "dead_100":
            souls = self._local(100)
        elif c == "strangers_100":
            snapshot = self.donor_snapshots.get(self.tick // WINDOW) or []
            souls = self._local(LOCAL_IN_MIX) + random.sample(snapshot, min(FOREIGN_IN_MIX, len(snapshot)))
        elif c == "stardust_100":
            souls = self._local(LOCAL_IN_MIX) + random.sample(self.galaxy, FOREIGN_IN_MIX)
        elif c == "stars_100":
            souls = random.sample(self.galaxy, LOCAL_IN_MIX + FOREIGN_IN_MIX)
        else:
            raise ValueError(c)
        return blend(souls) if souls else (None, 0.0)

    # --- the tick ---
    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
        self.blight_active = active = blight_active(t)
        if self.record_snapshots and t % WINDOW == 0:
            self.snapshots[t // WINDOW] = list(self.pool)

        for row in self.grid:
            for cell in row:
                cell.clear()
        for c in self.critters:
            gx, gy = c.get_grid_pos()
            self.grid[gy][gx].append(c)

        if random.random() < FOOD_SPAWN_CHANCE:
            for _ in range(FOOD_SPAWN_TRIES):
                zx, zy = random.randint(0, ZONE_COLS - 1), random.randint(0, ZONE_COLS - 1)
                if self.zones[zy][zx] in FOOD_KINDS:
                    fx = random.randint(zx * ZONE_PX, (zx + 1) * ZONE_PX - 1)
                    fy = random.randint(zy * ZONE_PX, (zy + 1) * ZONE_PX - 1)
                    self.add_food(fx, fy)

        if random.random() < SPAWN_CHANCE and self.food_count > 100:
            self.critters.append(HarshCritter(random.randint(0, WIDTH), random.randint(0, HEIGHT),
                                              None, self))
            self.win["spawns"] += 1

        toxics, old, blight = self.toxics, self.old_spot, self.blight
        win = self.win
        for c in self.critters[:]:
            if c.dead:
                continue
            if not c.update():
                c.dead = True
                c.cause = "age" if c.age > c.max_age else "starved"
                continue
            c.move(self.zones)
            c.eat(self.food)
            if self.souls_on:
                c.learn(c.gain)
            c.interact(self.critters, None, None, self.grid, None, None)
            c.reproduce(self.critters)
            if t % TYPE_EVERY == 0:
                c.assign_type()
            z = zone_of(c.x, c.y)
            win["critter_ticks"] += 1
            kind = self.zones[z // ZONE_COLS][z % ZONE_COLS]
            if kind == "cold":
                win["cold_ticks"] += 1
            elif kind == "hot":
                win["hot_ticks"] += 1
            if z in toxics:
                win["toxic_ticks"] += 1
            if old is not None and z == old:
                win["old_ticks"] += 1
            if active:
                win["active_ticks"] += 1
                if z == blight:
                    win["blight_hit"] += 1
            else:
                win["calm_ticks"] += 1
                if z == blight:
                    win["blight_calm"] += 1

        alive = []
        for c in self.critters:
            if c.dead or c.energy <= 0 or c.age > c.max_age:
                if c.cause:
                    cause = c.cause
                elif c.dead:
                    cause = "predation"
                elif c.age > c.max_age:
                    cause = "age"
                else:
                    kind = self.zone_kind(zone_of(c.x, c.y))
                    cause = "danger" if kind == "toxic" or (kind == "blight" and active) else "starved"
                win["deaths_" + cause] += 1
                if self.souls_on:
                    self.pool.append(c.soul())
            else:
                alive.append(c)
        self.critters = alive
        win["population_sum"] += len(alive)

        self.scale *= self.keep
        self.tick += 1
        if self.tick % WINDOW == 0:
            self._close_window()

    def _close_window(self):
        win, critters = self.win, self.critters
        ct = win["critter_ticks"] or 1
        types = Counter(c.type_ for c in critters)
        n = len(critters)
        row = {
            "seed": self.seed, "condition": self.condition,
            "window": self.tick // WINDOW - 1, "tick_end": self.tick,
            "population": win["population_sum"] / WINDOW,
            "energy": statistics.mean(c.energy for c in critters) if critters else 0.0,
            "food": self.food_count,
            "births": win["births"], "spawns": win["spawns"],
            "deaths_predation": win["deaths_predation"], "deaths_starved": win["deaths_starved"],
            "deaths_danger": win["deaths_danger"], "deaths_age": win["deaths_age"],
            "toxic_rate": win["toxic_ticks"] / ct,
            "old_rate": win["old_ticks"] / ct,
            "cold_rate": win["cold_ticks"] / ct,
            "hot_rate": win["hot_ticks"] / ct,
            "blight_hit_rate": win["blight_hit"] / win["active_ticks"] if win["active_ticks"] else "",
            "blight_calm_rate": win["blight_calm"] / win["calm_ticks"] if win["calm_ticks"] else "",
            "sharing_share": sum(types[t] for t in SHARING_TYPES) / n if n else 0.0,
        }
        for t in CRITTER_TYPES:
            row["type_" + t] = types[t]
        if self.souls_on and critters:
            souls = [c.soul()[0] for c in critters]
            row["fear_toxic"] = statistics.mean(
                (relative_fear(m, self.toxics[0]) + relative_fear(m, self.toxics[1])) / 2 for m in souls)
            row["fear_blight"] = statistics.mean(relative_fear(m, self.blight) for m in souls)
            row["fear_old"] = (statistics.mean(relative_fear(m, self.old_spot) for m in souls)
                               if self.old_spot is not None else "")
            row["caution"] = statistics.mean(c.caution for c in critters)
        else:
            row["fear_toxic"] = row["fear_blight"] = row["fear_old"] = row["caution"] = ""
        self.rows.append(row)
        self.win = Counter()


# --- experiment ----------------------------------------------------------------------

def run_donor(seed, ticks=TOTAL_TICKS):
    """A blank-soul run in a different world, recording its dead-soul pool (for strangers)."""
    donor = World(seed + 500_000, "blank", record_snapshots=True)
    for _ in range(ticks):
        donor.step()
    return donor.snapshots


def run_seed(job):
    seed, conditions = job
    snapshots = run_donor(seed) if "strangers_100" in conditions else None
    rows = []
    for condition in conditions:
        world = World(seed, condition, donor_snapshots=snapshots if condition == "strangers_100" else None)
        for _ in range(TOTAL_TICKS):
            world.step()
        rows.extend(world.rows)
    return rows


def phase_means(rows, metric, phase):
    lo, hi = PHASES[phase]
    out = {}
    for r in rows:
        if lo <= r["tick_end"] - WINDOW < hi and r[metric] != "":
            out.setdefault((r["seed"], r["condition"]), []).append(float(r[metric]))
    return {k: statistics.mean(v) for k, v in out.items()}


PREDICTIONS = [
    ("P1", "parent - blank, population, phase A", "population", "A", "parent", "blank", "gt"),
    ("P2", "dead_100 - dead_1, population, phase A", "population", "A", "dead_100", "dead_1", "gt"),
    ("P3", "dead_100 - blank, blight-hit rate, phase A", "blight_hit_rate", "A", "dead_100", "blank", "lt"),
    ("P4", "dead_100 - blank, old-spot rate, phase C", "old_rate", "C", "dead_100", "blank", "lt"),
    ("P5", "stardust_100 - dead_10, caution, phase A", "caution", "A", "stardust_100", "dead_10", "lt"),
    ("P6", "stardust_100 - dead_10, toxic rate, phase A", "toxic_rate", "A", "stardust_100", "dead_10", "gt"),
    ("P7", "strangers_100 - stardust_100, caution, phase A", "caution", "A", "strangers_100",
     "stardust_100", "gt"),
    ("P8", "stars_100 - blank, toxic rate, phase A", "toxic_rate", "A", "stars_100", "blank", "gt"),
]

# Added after the explore run (logged in PREDICTIONS_v5.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions.
OBSERVATIONS = [
    ("O1", "blank - no_soul, cold-zone share, phase A", "cold_rate", "A", "blank", "no_soul", "gt"),
    ("O2", "dead_100 - blank, cold-zone share, phase A", "cold_rate", "A", "dead_100", "blank", "gt"),
    ("O3", "blank - no_soul, population, phase A", "population", "A", "blank", "no_soul", "lt"),
    ("O4", "dead_100 - blank, predation deaths, phase A", "deaths_predation", "A", "dead_100", "blank", "lt"),
    ("O5", "dead_100 - blank, blight calm-time rate, phase A", "blight_calm_rate", "A", "dead_100", "blank", "lt"),
    ("O6", "stars_100 - blank, caution, phase A", "caution", "A", "stars_100", "blank", "gt"),
    ("O7", "stars_100 - blank, danger deaths, phase A", "deaths_danger", "A", "stars_100", "blank", "gt"),
    ("O8", "stars_100 - blank, hot-zone share, phase A", "hot_rate", "A", "stars_100", "blank", "gt"),
    ("O9", "stars_100 - blank, population, phase A", "population", "A", "stars_100", "blank", "gt"),
    ("O10", "strangers_100 - dead_10, toxic rate, phase A", "toxic_rate", "A", "strangers_100", "dead_10", "gt"),
]

EXPLORATORY = [
    ("blank - no_soul, population, phase A", "population", "A", "blank", "no_soul"),
    ("blank - no_soul, toxic rate, phase A", "toxic_rate", "A", "blank", "no_soul"),
    ("blank - no_soul, danger deaths, phase A", "deaths_danger", "A", "blank", "no_soul"),
    ("blank - no_soul, predation deaths, phase A", "deaths_predation", "A", "blank", "no_soul"),
    ("parent - blank, toxic rate, phase A", "toxic_rate", "A", "parent", "blank"),
    ("parent - blank, mean energy, phase A", "energy", "A", "parent", "blank"),
    ("dead_10 - dead_1, population, phase A", "population", "A", "dead_10", "dead_1"),
    ("dead_100 - dead_10, population, phase A", "population", "A", "dead_100", "dead_10"),
    ("dead_100 - blank, population, phase A", "population", "A", "dead_100", "blank"),
    ("dead_100 - blank, blight calm-time rate, phase A", "blight_calm_rate", "A", "dead_100", "blank"),
    ("dead_100 - blank, danger deaths, phase A", "deaths_danger", "A", "dead_100", "blank"),
    ("stardust_100 - dead_10, population, phase A", "population", "A", "stardust_100", "dead_10"),
    ("strangers_100 - dead_10, toxic rate, phase A", "toxic_rate", "A", "strangers_100", "dead_10"),
    ("strangers_100 - dead_10, population, phase A", "population", "A", "strangers_100", "dead_10"),
    ("stars_100 - blank, population, phase A", "population", "A", "stars_100", "blank"),
    ("stars_100 - blank, caution, phase A", "caution", "A", "stars_100", "blank"),
]


def report(rows, label, seeds, seconds, conditions):
    print(f"Soul inheritance v5 (harsh, varied DigiSoup), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, world changes at tick {CHANGE_AT} ({seconds:.0f}s)\n")
    cols = [("population", "A", "pop A", "{:.1f}"), ("energy", "A", "energy A", "{:.0f}"),
            ("cold_rate", "A", "cold% A", "{:.1%}"), ("hot_rate", "A", "hot% A", "{:.1%}"),
            ("toxic_rate", "A", "toxic% A", "{:.2%}"), ("blight_hit_rate", "A", "blight hit% A", "{:.2%}"),
            ("old_rate", "C", "old spot% C", "{:.2%}"), ("caution", "A", "caution A", "{:.3f}"),
            ("deaths_predation", "A", "eaten/100t", "{:.1f}"), ("deaths_starved", "A", "starved/100t", "{:.1f}"),
            ("deaths_danger", "A", "danger/100t", "{:.1f}"), ("deaths_age", "A", "age/100t", "{:.1f}")]
    pms = {(m, p): phase_means(rows, m, p) for m, p, _, _ in cols}
    print(f"{'condition':<15}" + "".join(f"{lab:>14}" for _, _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, p, _, fmt in cols:
            vals = [v for (s, c), v in pms[(m, p)].items() if c == cond]
            cells.append(fmt.format(statistics.mean(vals)) if vals else "-")
        print(f"{cond:<15}" + "".join(f"{x:>14}" for x in cells))
    print("\nPhase A = ticks 500-1499 (before the change), C = 2000-2999 (late after it).")
    print("cold% / hot% / toxic% / old spot% = share of critter-time there; blight hit% = share of critter-time in the")
    print("blight zone while it is blighted. Deaths are per 100-tick window; 'danger' = died in toxic or blight.\n")

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return
    print("PREDICTIONS (from PREDICTIONS_v5.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, metric, phase, a, b, rule in PREDICTIONS:
        d, ci = paired_diff(phase_means(rows, metric, phase), a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        passed += ok
        print(f"  {pid} {lab}: {d:+.4f} +/-{ci:.4f} -> {'PASS' if ok else 'FAIL'}")
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")
    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, metric, phase, a, b, rule in OBSERVATIONS:
        d, ci = paired_diff(phase_means(rows, metric, phase), a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        held += ok
        print(f"  {oid} {lab}: {d:+.4f} +/-{ci:.4f} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")
    print("\nEXPLORATORY, not scored")
    for lab, metric, phase, a, b in EXPLORATORY:
        d, ci = paired_diff(phase_means(rows, metric, phase), a, b)
        print(f"  {lab}: {d:+.4f} +/-{ci:.4f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v5: a harsh, varied world and many souls")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 1000-1059 (do this once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None,
                        help="comma-separated seeds instead of a set (smoke tests)")
    parser.add_argument("--conditions", type=str, default=None,
                        help="comma-separated conditions to run (default: all)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    args = parser.parse_args()

    if args.seed_list:
        seeds, label = [int(s) for s in args.seed_list.split(",")], "SMOKE TEST"
    else:
        seeds = list(CONFIRM_SEEDS if args.confirm else EXPLORE_SEEDS)
        label = "CONFIRM (held-out)" if args.confirm else "EXPLORE"
    if args.seeds:
        seeds = seeds[:args.seeds]
    conditions = args.conditions.split(",") if args.conditions else list(CONDITIONS)
    for c in conditions:
        if c not in CONDITIONS:
            parser.error(f"unknown condition {c}")

    start = time.time()
    rows = []
    with multiprocessing.Pool(min(args.workers, len(seeds))) as workers:
        for seed_rows in workers.imap_unordered(run_seed, [(s, conditions) for s in seeds]):
            rows.extend(seed_rows)
    report(rows, label, seeds, time.time() - start, conditions)

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    path = os.path.join(args.out, f"soul_harsh_{tag}_{int(time.time())}.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
