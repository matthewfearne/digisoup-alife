"""Soul inheritance experiment, v4: the soul inside the main DigiSoup-ALife sim.

The sim is src/simulation.py with src/critter.py (the loop main.py runs), with
every original rule kept: random-walk movement scaled by wanderlust, hot and cold
zone costs (including cold zones resetting repro_chance), food spawning in fertile
zones, predation below 100 energy, sharing above 200, reproduction with a mutating
genome and the 600 cap, spontaneous spawns, and the 12 behaviour types.

Added on top (see PREDICTIONS_v4.md):
  - one toxic zone draining TOXIC_DAMAGE per tick; at CHANGE_AT it turns fertile
    and a different zone turns toxic (food lying in a zone that turns toxic rots)
  - a soul per critter: a memory of each of the 25 zones, learned from the energy
    the zone gave or took each tick (zone costs, toxic damage, food eaten), plus
    caution, which rises with pain; memories fade at FORGET per tick
  - soul-driven movement: steer toward the best-remembered neighbouring zone, or
    flinch away after a painful tick, or random-walk as before
  - inheritance of souls at birth, by condition

Food lookup uses a spatial grid for speed; the eating rule is unchanged (every food
item within eat range is eaten, +40 each). Storms are scheduled every 50,000 ticks
in the original and never occur in a 3000-tick run.

Run:
  python experiments/soul_fullsim.py              # explore seeds 0-19
  python experiments/soul_fullsim.py --confirm    # held-out seeds 1000-1039, once
  python experiments/soul_viewer.py               # watch a run in pygame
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.critter import GRID_SIZE, HEIGHT, WIDTH, Critter  # noqa: E402

# --- original sim settings (src/simulation.py) -------------------------------
ZONE_COLS = 5
ZONE_PX = WIDTH // ZONE_COLS
N_ZONES = ZONE_COLS * ZONE_COLS
CELLS = WIDTH // GRID_SIZE
START_CRITTERS = 50
START_FOOD = 300
FOOD_SPAWN_CHANCE = 0.1
FOOD_SPAWN_TRIES = 50
SPAWN_CHANCE = 0.001
TYPE_EVERY = 10

CRITTER_TYPES = ["proto", "pred-like", "giver", "taker", "balancer", "hoarder", "parasite",
                 "nomad", "socialite", "scavenger", "defender", "explorer"]
SHARING_TYPES = {"giver", "taker", "balancer", "defender"}

# --- v4 additions ------------------------------------------------------------
TOTAL_TICKS = 3000
CHANGE_AT = 1500
WINDOW = 100
TOXIC_DAMAGE = 2.0
PAIN = -1.0
LEARN_RATE = 0.2
FORGET = 0.001
BASE_STEER = 0.3
CAUTION_STEER = 0.6
CAUTION_GAIN = 0.1
CAUTION_DECAY = 0.998
FLINCH_JUMP = 3
POOL_SIZE = 300
BLEND = 5

CONDITIONS = ["no_soul", "blank", "parent", "tendency_only", "reincarnated",
              "reincarnated_many", "other_world"]
EXPLORE_SEEDS = range(0, 20)
CONFIRM_SEEDS = range(1000, 1040)
PHASES = {"A": (500, 1500), "B": (1500, 2000), "C": (2000, 3000)}


def zone_of(x, y):
    zx = min(ZONE_COLS - 1, max(0, int(x // ZONE_PX)))
    zy = min(ZONE_COLS - 1, max(0, int(y // ZONE_PX)))
    return zy * ZONE_COLS + zx


def zone_centre(z):
    zy, zx = divmod(z, ZONE_COLS)
    return (zx + 0.5) * ZONE_PX, (zy + 0.5) * ZONE_PX


def _zone_neighbours(z):
    zy, zx = divmod(z, ZONE_COLS)
    out = []
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ny, nx = zy + dy, zx + dx
        if 0 <= ny < ZONE_COLS and 0 <= nx < ZONE_COLS:
            out.append(ny * ZONE_COLS + nx)
    return out


ZONE_NEIGHBOURS = [_zone_neighbours(z) for z in range(N_ZONES)]


def cell_of(v):
    return min(CELLS - 1, max(0, int(v // GRID_SIZE)))


def blend(souls):
    memory = [sum(s[0][z] for s in souls) / len(souls) for z in range(N_ZONES)]
    return memory, sum(s[1] for s in souls) / len(souls)


def relative_fear(memory, zone):
    """Memory of one zone minus the average of the others (negative = feared)."""
    others = (sum(memory) - memory[zone]) / (N_ZONES - 1)
    return memory[zone] - others


class SoulCritter(Critter):
    """The original Critter plus a soul. Movement, eating and reproduction are
    overridden only to add the soul (and a faster food lookup); everything else
    is the original code."""

    def __init__(self, x, y, genome, world, memory=None, caution=0.0):
        super().__init__(x, y, genome)
        self.world = world
        # Memories are stored against the world's fading scale: effective = stored * scale.
        self.mem = [0.0] * N_ZONES if memory is None else [v / world.scale for v in memory]
        self.caution = caution
        self.hurt = False
        self.cause = None
        self.gain = 0.0  # this tick's zone cost, toxic damage and food, for learning

    def soul(self):
        s = self.world.scale
        return [v * s for v in self.mem], self.caution

    def _random_step(self, move_dist):
        self.x += random.randint(-move_dist, move_dist)
        self.y += random.randint(-move_dist, move_dist)

    def move(self, zones):
        if self.dead:
            return
        start_energy = self.energy
        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])

        if self.world.souls_on and self.hurt and random.random() < self.caution:
            angle = random.uniform(0, 2 * math.pi)           # flinch
            self.x += math.cos(angle) * move_dist * FLINCH_JUMP
            self.y += math.sin(angle) * move_dist * FLINCH_JUMP
        elif self.world.souls_on and random.random() < BASE_STEER + CAUTION_STEER * self.caution:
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
            self._random_step(move_dist)                     # original random walk

        self.x = max(0, min(WIDTH, self.x))
        self.y = max(0, min(HEIGHT, self.y))
        distance = ((self.x - old_x) ** 2 + (self.y - old_y) ** 2) ** 0.5
        self.move_history.append(distance)
        if len(self.move_history) > 10:
            self.move_history.pop(0)

        # Original zone costs, unchanged, plus toxic damage.
        zone = self.get_zone(zones)
        if zone == "hot":
            self.energy -= self.genome["energy_cost"] * (1.5 - self.genome["temp_tol"])
        elif zone == "cold":
            self.genome["repro_chance"] = 0.05 * self.genome["temp_tol"]
        else:
            self.energy -= self.genome["energy_cost"]
        if zone == "toxic":
            self.energy -= TOXIC_DAMAGE
        self.energy = max(0, self.energy)
        self.gain = self.energy - start_energy

    def eat(self, food_grid, per_ud_events=None, ud=None):
        if self.dead:
            return
        reach = self.genome["eat_range"]  # at most 60, under one grid cell
        gx, gy = cell_of(self.x), cell_of(self.y)
        for cy in range(max(0, gy - 1), min(CELLS, gy + 2)):
            row = food_grid[cy]
            for cx in range(max(0, gx - 1), min(CELLS, gx + 2)):
                cell = row[cx]
                if not cell:
                    continue
                kept = []
                for f in cell:
                    if abs(f[0] - self.x) < reach and abs(f[1] - self.y) < reach:
                        self.energy += 40
                        self.gain += 40
                        self.world.food_count -= 1
                        self.eat_history.append(1)
                        if len(self.eat_history) > 10:
                            self.eat_history.pop(0)
                    else:
                        kept.append(f)
                row[cx] = kept
        self.energy = min(300, self.energy)

    def learn(self, delta):
        """Learn from this tick's zone cost, toxic damage and food (self.gain). Not the raw
        energy change: shared energy can push a critter past the 300 cap, which eat()
        then clips, so the raw change would count crowding as pain."""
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

    def reproduce(self, critters, per_ud_events=None, ud=None):
        if self.dead:
            return
        if len(critters) > 600:
            return
        if self.energy > 30 and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution = self.world.child_soul(self)
            critters.append(SoulCritter(cx, cy, child_genome, self.world, memory, caution))
            self.energy -= 20
            self.world.win["births"] += 1


class World:
    """One run of the sim under one condition. Call step() once per tick."""

    def __init__(self, seed, condition, donor_snapshots=None, record_snapshots=False):
        random.seed(seed)  # the original Critter code uses the global random module
        self.seed = seed
        self.condition = condition
        self.souls_on = condition != "no_soul"
        self.donor_snapshots = donor_snapshots or {}
        self.record_snapshots = record_snapshots
        self.snapshots = {}
        self.tick = 0
        self.scale = 1.0
        self.keep = 1.0 - FORGET

        self.zones = [[random.choice(["hot", "cold", "fertile"]) for _ in range(ZONE_COLS)]
                      for _ in range(ZONE_COLS)]
        placement = random.Random(seed * 7_919 + 17)
        self.toxic = placement.randrange(N_ZONES)
        self.next_toxic = placement.choice([z for z in range(N_ZONES) if z != self.toxic])
        self.old_spot = None
        self._set_zone(self.toxic, "toxic")

        self.grid = [[[] for _ in range(CELLS)] for _ in range(CELLS)]
        self.food = [[[] for _ in range(CELLS)] for _ in range(CELLS)]
        self.food_count = 0
        self.critters = [SoulCritter(random.randint(0, WIDTH), random.randint(0, HEIGHT), None, self)
                         for _ in range(START_CRITTERS)]
        for _ in range(START_FOOD):
            self.add_food(random.randint(0, WIDTH), random.randint(0, HEIGHT))
        self._rot_food(self.toxic)

        self.pool = deque(maxlen=POOL_SIZE)
        self.rows = []
        self._reset_window()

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
        self._set_zone(self.toxic, "toxic")
        self._rot_food(self.toxic)

    # --- souls ---
    def child_soul(self, parent):
        c = self.condition
        if c in ("no_soul", "blank"):
            return None, 0.0
        if c == "parent":
            return parent.soul()
        if c == "tendency_only":
            return None, parent.caution
        if c == "reincarnated":
            return random.choice(self.pool) if self.pool else (None, 0.0)
        if c == "reincarnated_many":
            if not self.pool:
                return None, 0.0
            picks = random.sample(range(len(self.pool)), min(BLEND, len(self.pool)))
            return blend([self.pool[i] for i in picks])
        if c == "other_world":
            snapshot = self.donor_snapshots.get(self.tick // WINDOW)
            return random.choice(snapshot) if snapshot else (None, 0.0)
        raise ValueError(c)

    # --- the tick ---
    def _reset_window(self):
        self.win = Counter()

    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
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
                if self.zones[zy][zx] == "fertile":
                    fx = random.randint(zx * ZONE_PX, (zx + 1) * ZONE_PX - 1)
                    fy = random.randint(zy * ZONE_PX, (zy + 1) * ZONE_PX - 1)
                    self.add_food(fx, fy)

        if random.random() < SPAWN_CHANCE and self.food_count > 100:
            self.critters.append(SoulCritter(random.randint(0, WIDTH), random.randint(0, HEIGHT),
                                             None, self))
            self.win["spawns"] += 1

        toxic, old = self.toxic, self.old_spot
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
            if z == toxic:
                win["toxic_ticks"] += 1
            if old is not None and z == old:
                win["old_ticks"] += 1

        alive = []
        for c in self.critters:
            if c.dead or c.energy <= 0 or c.age > c.max_age:
                cause = c.cause or ("predation" if c.dead else
                                    "age" if c.age > c.max_age else "starved")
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
        n = len(critters) or 1
        row = {
            "seed": self.seed, "condition": self.condition,
            "window": self.tick // WINDOW - 1, "tick_end": self.tick,
            "population": win["population_sum"] / WINDOW,
            "toxic_rate": win["toxic_ticks"] / ct,
            "old_rate": win["old_ticks"] / ct,
            "energy": statistics.mean(c.energy for c in critters) if critters else 0.0,
            "food": self.food_count,
            "births": win["births"], "spawns": win["spawns"],
            "deaths_predation": win["deaths_predation"], "deaths_starved": win["deaths_starved"],
            "deaths_age": win["deaths_age"],
            "sharing_share": sum(types[t] for t in SHARING_TYPES) / n,
        }
        for t in CRITTER_TYPES:
            row["type_" + t] = types[t]
        if self.souls_on and critters:
            souls = [c.soul()[0] for c in critters]
            row["fear_toxic"] = statistics.mean(relative_fear(m, self.toxic) for m in souls)
            row["fear_old"] = (statistics.mean(relative_fear(m, self.old_spot) for m in souls)
                               if self.old_spot is not None else "")
            row["caution"] = statistics.mean(c.caution for c in critters)
        else:
            row["fear_toxic"] = row["fear_old"] = row["caution"] = ""
        self.rows.append(row)
        self._reset_window()


# --- experiment ----------------------------------------------------------------

def run_donor(seed, ticks=TOTAL_TICKS):
    """A parent-inheritance run in a different world, recording its dead-soul pool."""
    donor = World(seed + 500_000, "parent", record_snapshots=True)
    for _ in range(ticks):
        donor.step()
    return donor.snapshots


def run_seed(seed):
    snapshots = run_donor(seed)
    rows = []
    for condition in CONDITIONS:
        world = World(seed, condition, donor_snapshots=snapshots if condition == "other_world" else None)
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


def paired_diff(pm, a, b):
    seeds = sorted({s for s, c in pm if c == a} & {s for s, c in pm if c == b})
    diffs = [pm[(s, a)] - pm[(s, b)] for s in seeds]
    if not diffs:
        return float("nan"), float("nan")
    m = statistics.mean(diffs)
    ci = 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else 0.0
    return m, ci


def report(rows, phase_label, seeds, seconds):
    print(f"Soul inheritance v4 (full DigiSoup sim), {phase_label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, world changes at tick {CHANGE_AT} ({seconds:.0f}s)\n")

    cols = [("population", "A", "pop A", "{:.0f}"), ("toxic_rate", "A", "toxic% A", "{:.2%}"),
            ("energy", "A", "energy A", "{:.0f}"), ("sharing_share", "A", "sharing A", "{:.0%}"),
            ("old_rate", "B", "old spot% B", "{:.2%}"), ("old_rate", "C", "old spot% C", "{:.2%}"),
            ("deaths_predation", "A", "predated/100t A", "{:.1f}"),
            ("deaths_starved", "A", "starved/100t A", "{:.1f}")]
    pms = {(m, p): phase_means(rows, m, p) for m, p, _, _ in cols}
    print(f"{'condition':<18}" + "".join(f"{label:>16}" for _, _, label, _ in cols))
    for cond in CONDITIONS:
        cells = []
        for m, p, _, fmt in cols:
            vals = [v for (s, c), v in pms[(m, p)].items() if c == cond]
            cells.append(fmt.format(statistics.mean(vals)) if vals else "-")
        print(f"{cond:<18}" + "".join(f"{x:>16}" for x in cells))
    print("\nPhase A = ticks 500-1499 (before the change), B = 1500-1999, C = 2000-2999.")
    print("toxic% / old spot% = share of critter-ticks spent there. Deaths are per 100-tick window.\n")

    print("PREDICTIONS (from PREDICTIONS_v4.md; paired by seed, +/- 95% CI)")
    checks = [
        ("P1", "parent - blank, toxic rate, phase A", "toxic_rate", "A", "parent", "blank", "lt"),
        ("P2", "reincarnated - blank, toxic rate, phase A", "toxic_rate", "A", "reincarnated", "blank", "lt"),
        ("P3", "parent - other_world, toxic rate, phase A", "toxic_rate", "A", "parent", "other_world", "lt"),
        ("P4", "parent - blank, mean energy, phase A", "energy", "A", "parent", "blank", "gt"),
        ("P5", "parent - blank, old-spot rate, phase B", "old_rate", "B", "parent", "blank", "lt"),
        ("P6", "parent - blank, old-spot rate, phase C", "old_rate", "C", "parent", "blank", "not_lt"),
        ("P7", "parent - blank, sharing-type share, phase A", "sharing_share", "A", "parent", "blank", "gt"),
    ]
    passed = 0
    for pid, label, metric, phase, a, b, rule in checks:
        d, ci = paired_diff(pms.get((metric, phase)) or phase_means(rows, metric, phase), a, b)
        ok = {"lt": d + ci < 0, "gt": d - ci > 0, "not_lt": not (d + ci < 0)}[rule]
        passed += ok
        print(f"  {pid} {label}: {d:+.4f} +/-{ci:.4f} -> {'PASS' if ok else 'FAIL'}")
    print(f"\n  {passed} of {len(checks)} predictions passed.")

    print("\nOBSERVATIONS FROM THE EXPLORE RUN, re-tested (added after explore; see PREDICTIONS_v4.md)")
    observations = [
        ("O1", "parent - blank, fear of toxic zone in memory, phase A", "fear_toxic", "A", "parent", "blank"),
        ("O2", "reincarnated - blank, fear of toxic zone in memory, phase A", "fear_toxic", "A",
         "reincarnated", "blank"),
        ("O3", "reincarnated - parent, fear of toxic zone in memory, phase A", "fear_toxic", "A",
         "reincarnated", "parent"),
        ("O4", "parent - blank, mean energy, phase A", "energy", "A", "parent", "blank"),
        ("O5", "other_world - blank, mean energy, phase A", "energy", "A", "other_world", "blank"),
        ("O6", "parent - blank, fear of old spot in memory, phase C", "fear_old", "C", "parent", "blank"),
        ("O7", "reincarnated_many - blank, old-spot rate, phase C", "old_rate", "C", "reincarnated_many", "blank"),
        ("O8", "blank - no_soul, toxic rate, phase A", "toxic_rate", "A", "blank", "no_soul"),
        ("O9", "blank - no_soul, predation deaths, phase A", "deaths_predation", "A", "blank", "no_soul"),
    ]
    held = 0
    for oid, label, metric, phase, a, b in observations:
        d, ci = paired_diff(phase_means(rows, metric, phase), a, b)
        ok = d + ci < 0
        held += ok
        print(f"  {oid} {label}: {d:+.4f} +/-{ci:.4f} -> {'HELD' if ok else 'NOT HELD'}")
    print(f"\n  {held} of {len(observations)} observations held.")

    print("\nEXPLORATORY, not scored")
    extra = [
        ("blank - no_soul, toxic rate, phase A", "toxic_rate", "A", "blank", "no_soul"),
        ("blank - no_soul, population, phase A", "population", "A", "blank", "no_soul"),
        ("blank - no_soul, sharing-type share, phase A", "sharing_share", "A", "blank", "no_soul"),
        ("blank - no_soul, predation deaths, phase A", "deaths_predation", "A", "blank", "no_soul"),
        ("tendency_only - blank, toxic rate, phase A", "toxic_rate", "A", "tendency_only", "blank"),
        ("reincarnated_many - blank, toxic rate, phase A", "toxic_rate", "A", "reincarnated_many", "blank"),
        ("parent - blank, population, phase A", "population", "A", "parent", "blank"),
    ]
    for label, metric, phase, a, b in extra:
        d, ci = paired_diff(phase_means(rows, metric, phase), a, b)
        print(f"  {label}: {d:+.4f} +/-{ci:.4f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v4: the full DigiSoup sim")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 1000-1039 (do this once)")
    parser.add_argument("--seeds", type=int, default=None,
                        help="use only the first N seeds of the chosen set")
    parser.add_argument("--seed-list", type=str, default=None,
                        help="comma-separated seeds instead of a set (smoke tests)")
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

    start = time.time()
    rows = []
    with multiprocessing.Pool(min(args.workers, len(seeds))) as workers:
        for seed_rows in workers.imap_unordered(run_seed, seeds):
            rows.extend(seed_rows)
    report(rows, label, seeds, time.time() - start)

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    path = os.path.join(args.out, f"soul_fullsim_{tag}_{int(time.time())}.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
