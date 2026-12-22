"""Soul inheritance experiment, v6: can souls learn *when*, not just *where*?

Builds on v5 (soul_harsh.py): the same harsh, varied DigiSoup world, extended by
subclassing, with src/ and soul_harsh.py unchanged. Design and predictions are in
PREDICTIONS_v6.md, written and committed before this script existed.

Timed souls:
  - the 250-tick blight cycle is split into SEASONS seasons of SEASON_LEN ticks; the
    blight strikes in exactly one of them (BLIGHT_SEASON)
  - besides v5's "where" memory (one value per zone), a timed soul has a "when" layer:
    for each season and zone, how much better or worse the zone is then than "where" says
  - a timed critter steers by where + when for the current season
  - a rotated blend shifts each source's when layer by a random number of seasons first
Other blends:
  - dead_100_aged: 100 dead souls, weighted by age at death
  - mix_K: K local dead souls + (100 - K) star souls (mix_10 is v5's stardust_100)

Untimed conditions run v5's code paths and random draws exactly, so no_soul, blank,
dead_100 and mix_10 must reproduce v5's explore CSV row for row. Explore runs check this
before printing any result.

Run:
  python experiments/soul_timing.py --seed-list 9999   # smoke test: timing only, no results
  python experiments/soul_timing.py                    # explore seeds 0-29
  python experiments/soul_timing.py --confirm          # held-out seeds 2000-2059, once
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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import soul_harsh as v5  # noqa: E402
from soul_harsh import (BLIGHT_EVERY, BLIGHT_FOR, BLIGHT_START, CHANGE_AT, FOOD_KINDS,  # noqa: E402
                        FOOD_SPAWN_CHANCE, FOOD_SPAWN_TRIES, HEIGHT, LEARN_RATE, N_ZONES,
                        SPAWN_CHANCE, TOTAL_TICKS, TYPE_EVERY, WIDTH, WINDOW, ZONE_COLS, ZONE_PX,
                        blend, blight_active, paired_diff, phase_means, star_soul, zone_of)

# --- v6: seasons -------------------------------------------------------------------------
SEASON_LEN = 25
SEASONS = BLIGHT_EVERY // SEASON_LEN
BLIGHT_SEASON = (BLIGHT_START // SEASON_LEN) % SEASONS
assert BLIGHT_EVERY % SEASON_LEN == 0 and BLIGHT_START % SEASON_LEN == 0 and BLIGHT_FOR == SEASON_LEN, \
    "the blight must fill exactly one season"

LOCAL_TOTAL = 100
CONDITIONS = ["no_soul", "blank", "dead_100", "blank_timed", "dead_100_timed", "dead_100_rotated",
              "dead_100_aged", "mix_10", "mix_30", "mix_50", "mix_70", "mix_90"]
TIMED = {"blank_timed", "dead_100_timed", "dead_100_rotated"}
MIX = {"mix_10": 10, "mix_30": 30, "mix_50": 50, "mix_70": 70, "mix_90": 90}
EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(2000, 2060)

# Conditions that are v5's, run by v5's code paths, and the v5 condition each must equal.
V5_TWINS = {"no_soul": "no_soul", "blank": "blank", "dead_100": "dead_100", "mix_10": "stardust_100"}
V5_EXPLORE_CSV = os.path.join(HERE, "results", "soul_harsh_explore_1797849578.csv")


def blank_when():
    return [[0.0] * N_ZONES for _ in range(SEASONS)]


class Critter6(v5.HarshCritter):
    """v5's HarshCritter, plus a 'when' layer when its world has timed souls.

    The when layer is stored against the world's fading scale, like v4's memory, so it
    fades at the same rate. Untimed critters (when is None) behave exactly as v5's.
    """

    def __init__(self, x, y, genome, world, memory=None, caution=0.0, when=None):
        super().__init__(x, y, genome, world, memory, caution)
        self.when = None
        if world.timed:
            s = world.scale
            self.when = blank_when() if when is None else [[v / s for v in row] for row in when]

    def full_soul(self):
        """(where memory, caution, age, when layer or None), all effective values."""
        memory, caution = self.soul()
        when = None
        if self.when is not None:
            s = self.world.scale
            when = [[v * s for v in row] for row in self.when]
        return memory, caution, self.age, when

    def move(self, zones):
        if self.when is None:
            return super().move(zones)
        # Steer by where + when for this season: v5's move reads self.mem only to steer,
        # so it is swapped for the combined values for the call and then restored.
        where = self.mem
        self.mem = [a + b for a, b in zip(where, self.when[self.world.season])]
        try:
            super().move(zones)
        finally:
            self.mem = where

    def learn(self, delta):
        if self.when is not None:
            s = self.world.scale
            z = zone_of(self.x, self.y)
            g = self.mem[z] * s                      # where memory, before this tick's update
            row = self.when[self.world.season]
            w = row[z] * s
            w += LEARN_RATE * ((delta - g) - w)
            row[z] = w / s
        super().learn(delta)

    def reproduce(self, critters, per_ud_events=None, ud=None):
        # v5's reproduce, with the same random draws in the same order; only the child's
        # class and soul differ.
        if self.dead or len(critters) > 600:
            return
        if self.energy > v5.REPRO_RESERVE + v5.CHILD_ENERGY and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution, when = self.world.child_soul6(self)
            child = Critter6(cx, cy, child_genome, self.world, memory, caution, when)
            child.energy = v5.CHILD_ENERGY
            self.energy -= v5.CHILD_ENERGY
            critters.append(child)
            self.world.win["births"] += 1


def blend_when(souls):
    n = len(souls)
    return [[sum(s[3][k][z] for s in souls) / n for z in range(N_ZONES)] for k in range(SEASONS)]


def blend_aged(souls):
    """Blend weighted by age at death; equal weights if every age is zero."""
    weights = [s[2] for s in souls]
    total = sum(weights)
    if total <= 0:
        return blend(souls)
    memory = [sum(w * s[0][z] for w, s in zip(weights, souls)) / total for z in range(N_ZONES)]
    caution = sum(w * s[1] for w, s in zip(weights, souls)) / total
    return memory, caution


def rotate(soul):
    memory, caution, age, when = soul
    k = random.randrange(SEASONS)
    return memory, caution, age, [when[(s + k) % SEASONS] for s in range(SEASONS)]


class World6(v5.World):
    """One run of v5's harsh world under one v6 condition."""

    def __init__(self, seed, condition):
        self.timed = condition in TIMED
        self.season = 0
        super().__init__(seed, condition)
        # v5 built the starting critters as HarshCritter; give them v6's class. This
        # draws no random numbers, so the world is the same as v5's.
        for c in self.critters:
            c.__class__ = Critter6
            c.when = blank_when() if self.timed else None
        if condition in MIX:
            sky = random.Random(seed * 31 + 7)   # v5's galaxy, made the same way
            self.galaxy = [(m, caution, 0, None) for m, caution in
                           (star_soul(sky) for _ in range(v5.GALAXY_SIZE))]

    def child_soul6(self, parent):
        c = self.condition
        if c in ("no_soul", "blank", "blank_timed"):
            return None, 0.0, None
        if c in ("dead_100", "dead_100_timed", "dead_100_rotated", "dead_100_aged"):
            souls = self._local(LOCAL_TOTAL)
        elif c in MIX:
            k = MIX[c]
            souls = self._local(k) + random.sample(self.galaxy, LOCAL_TOTAL - k)
        else:
            raise ValueError(c)
        if not souls:
            return None, 0.0, None
        if c == "dead_100_rotated":
            souls = [rotate(s) for s in souls]
        if c == "dead_100_aged":
            memory, caution = blend_aged(souls)
        else:
            memory, caution = blend(souls)
        when = blend_when(souls) if self.timed else None
        return memory, caution, when

    # v5's step(), with three changes marked "v6". Everything else, including the order
    # of random draws, is v5's.
    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
        self.blight_active = active = blight_active(t)
        self.season = (t // SEASON_LEN) % SEASONS                    # v6: the season clock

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
            self.critters.append(Critter6(random.randint(0, WIDTH), random.randint(0, HEIGHT),  # v6: class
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
                    self.pool.append(c.full_soul())                  # v6: keeps age and when
            else:
                alive.append(c)
        self.critters = alive
        win["population_sum"] += len(alive)

        self.scale *= self.keep
        self.tick += 1
        if self.tick % WINDOW == 0:
            self._close_window()

    def _timing_knowledge(self, zone):
        """Mean over living critters of when[blight season][zone] minus its mean over the
        other seasons. Negative = the soul knows the blight season is the bad one there."""
        s = self.scale
        vals = []
        for c in self.critters:
            row = [c.when[k][zone] * s for k in range(SEASONS)]
            others = (sum(row) - row[BLIGHT_SEASON]) / (SEASONS - 1)
            vals.append(row[BLIGHT_SEASON] - others)
        return statistics.mean(vals) if vals else ""

    def _close_window(self):
        super()._close_window()
        row = self.rows[-1]
        if self.timed and self.critters:
            row["when_blight"] = self._timing_knowledge(self.blight)
            row["when_old"] = self._timing_knowledge(self.old_spot) if self.old_spot is not None else ""
        else:
            row["when_blight"] = row["when_old"] = ""


# --- experiment ----------------------------------------------------------------------------

def run_world(job):
    seed, condition = job
    start = time.time()
    world = World6(seed, condition)
    for _ in range(TOTAL_TICKS):
        world.step()
    return seed, condition, world.rows, time.time() - start


def selectivity(rows, phase):
    """Per (seed, condition): blight calm-time rate minus blight-hit rate, phase means."""
    calm = phase_means(rows, "blight_calm_rate", phase)
    hit = phase_means(rows, "blight_hit_rate", phase)
    return {k: calm[k] - hit[k] for k in calm if k in hit}


def metric_means(rows, metric, phase):
    return selectivity(rows, phase) if metric == "selectivity" else phase_means(rows, metric, phase)


def diff_in_diff(pm, a, b, c, d):
    """Per seed: (a - b) - (c - d), mean and 95% CI."""
    seeds = sorted(set.intersection(*({s for s, x in pm if x == k} for k in (a, b, c, d))))
    diffs = [(pm[(s, a)] - pm[(s, b)]) - (pm[(s, c)] - pm[(s, d)]) for s in seeds]
    if not diffs:
        return float("nan"), float("nan")
    m = statistics.mean(diffs)
    ci = 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else 0.0
    return m, ci


# (id, label, metric, phase, a, b, rule). P6 is a difference of differences, handled apart.
PREDICTIONS = [
    ("P1", "dead_100_timed - blank_timed, timing knowledge of the blight, phase A", "when_blight", "A",
     "dead_100_timed", "blank_timed", "lt"),
    ("P2", "dead_100_timed - dead_100, blight calm-time rate, phase A", "blight_calm_rate", "A",
     "dead_100_timed", "dead_100", "gt"),
    ("P3", "dead_100_timed - blank_timed, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_timed", "blank_timed", "lt"),
    ("P4", "dead_100_timed - dead_100, blight selectivity, phase A", "selectivity", "A",
     "dead_100_timed", "dead_100", "gt"),
    ("P5", "dead_100_timed - dead_100_rotated, blight selectivity, phase A", "selectivity", "A",
     "dead_100_timed", "dead_100_rotated", "gt"),
    ("P6", "(dead_100_timed - dead_100) - (blank_timed - blank), blight selectivity, phase A", "selectivity",
     "A", ("dead_100_timed", "dead_100", "blank_timed", "blank"), None, "gt"),
    ("P7", "dead_100_aged - dead_100, blight calm-time rate, phase A", "blight_calm_rate", "A",
     "dead_100_aged", "dead_100", "lt"),
    ("P8", "dead_100_aged - dead_100, old-spot rate, phase C", "old_rate", "C", "dead_100_aged", "dead_100", "lt"),
    ("P9", "mix_50 - dead_100, toxic rate, phase A", "toxic_rate", "A", "mix_50", "dead_100", "gt"),
    ("P10", "mix_90 - mix_50, toxic rate, phase A", "toxic_rate", "A", "mix_90", "mix_50", "lt"),
]

# Added after the explore run (logged in PREDICTIONS_v6.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions.
OBSERVATIONS = [
    ("O1", "dead_100_timed - dead_100_rotated, timing knowledge of the blight, phase A", "when_blight", "A",
     "dead_100_timed", "dead_100_rotated", "lt"),
    ("O2", "dead_100_aged - dead_100, caution, phase A", "caution", "A", "dead_100_aged", "dead_100", "lt"),
    ("O3", "blank_timed - blank, population, phase A", "population", "A", "blank_timed", "blank", "lt"),
    ("O4", "mix_90 - dead_100, toxic rate, phase A", "toxic_rate", "A", "mix_90", "dead_100", "gt"),
    ("O5", "mix_70 - mix_90, toxic rate, phase A", "toxic_rate", "A", "mix_70", "mix_90", "gt"),
]

EXPLORATORY = [
    ("blank_timed - blank, toxic rate, phase A", "toxic_rate", "A", "blank_timed", "blank"),
    ("blank_timed - blank, population, phase A", "population", "A", "blank_timed", "blank"),
    ("blank_timed - blank, blight selectivity, phase A", "selectivity", "A", "blank_timed", "blank"),
    ("dead_100_timed - dead_100, population, phase A", "population", "A", "dead_100_timed", "dead_100"),
    ("dead_100_timed - dead_100, blight-hit rate, phase A", "blight_hit_rate", "A", "dead_100_timed", "dead_100"),
    ("dead_100_timed - dead_100_rotated, timing knowledge of the blight, phase A", "when_blight", "A",
     "dead_100_timed", "dead_100_rotated"),
    ("dead_100_aged - dead_100, population, phase A", "population", "A", "dead_100_aged", "dead_100"),
    ("dead_100_aged - dead_100, caution, phase A", "caution", "A", "dead_100_aged", "dead_100"),
    ("dead_100_aged - dead_100, blight selectivity, phase A", "selectivity", "A", "dead_100_aged", "dead_100"),
    ("dead_100 - blank, population, phase A", "population", "A", "dead_100", "blank"),
    ("mix_90 - dead_100, toxic rate, phase A", "toxic_rate", "A", "mix_90", "dead_100"),
]


def check_against_v5(rows):
    """Rows of the v5-twin conditions must equal v5's explore CSV. Returns (ok, message)."""
    if not os.path.exists(V5_EXPLORE_CSV):
        return False, f"v5 explore CSV not found: {V5_EXPLORE_CSV}"
    with open(V5_EXPLORE_CSV, newline="") as f:
        ref_rows = list(csv.DictReader(f))
    cols = [k for k in ref_rows[0].keys() if k != "condition"]
    ref = {(r["seed"], r["condition"], r["window"]): r for r in ref_rows}
    checked = values = 0
    problems = []
    for r in rows:
        twin = V5_TWINS.get(r["condition"])
        if twin is None:
            continue
        key = (str(r["seed"]), twin, str(r["window"]))
        if key not in ref:
            problems.append(f"no v5 row for seed {r['seed']} {twin} window {r['window']}")
            continue
        checked += 1
        for k in cols:
            values += 1
            if str(r[k]) != ref[key][k]:
                problems.append(f"seed {r['seed']} {r['condition']} window {r['window']} {k}: "
                                f"v6 {r[k]!r} v5 {ref[key][k]!r}")
    if checked == 0:
        return False, "no v5-twin rows to check"
    if problems:
        return False, f"{len(problems)} mismatches, first: " + "; ".join(problems[:5])
    return True, f"{checked} rows, {values} values equal to v5's"


def report(rows, label, seeds, seconds, conditions):
    print(f"Soul inheritance v6 (timed souls in v5's harsh world), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, {SEASONS} seasons of {SEASON_LEN} ticks, blight in season "
          f"{BLIGHT_SEASON} ({seconds:.0f}s)\n")
    cols = [("population", "A", "pop A", "{:.1f}"), ("cold_rate", "A", "cold% A", "{:.1%}"),
            ("toxic_rate", "A", "toxic% A", "{:.2%}"), ("blight_hit_rate", "A", "bl hit% A", "{:.2%}"),
            ("blight_calm_rate", "A", "bl calm% A", "{:.2%}"), ("selectivity", "A", "select A", "{:+.2%}"),
            ("when_blight", "A", "when bl A", "{:+.3f}"), ("old_rate", "C", "old spot% C", "{:.2%}"),
            ("caution", "A", "caution A", "{:.3f}"), ("deaths_predation", "A", "eaten/100t", "{:.1f}"),
            ("deaths_danger", "A", "danger/100t", "{:.1f}"), ("deaths_age", "A", "age/100t", "{:.1f}")]
    pms = {(m, p): metric_means(rows, m, p) for m, p, _, _ in cols}
    print(f"{'condition':<17}" + "".join(f"{lab:>12}" for _, _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, p, _, fmt in cols:
            vals = [v for (s, c), v in pms[(m, p)].items() if c == cond]
            cells.append(fmt.format(statistics.mean(vals)) if vals else "-")
        print(f"{cond:<17}" + "".join(f"{x:>12}" for x in cells))
    print("\nPhase A = ticks 500-1499, C = 2000-2999. bl hit% / bl calm% = share of critter-time in the blight")
    print("zone while it strikes / while it is calm; select = calm minus hit; when bl = timing knowledge of the")
    print("blight (timed souls; negative = the blight season is remembered as bad).\n")

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return
    print("PREDICTIONS (from PREDICTIONS_v6.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, metric, phase, a, b, rule in PREDICTIONS:
        pm = metric_means(rows, metric, phase)
        d, ci = diff_in_diff(pm, *a) if isinstance(a, tuple) else paired_diff(pm, a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        passed += ok
        print(f"  {pid} {lab}: {d:+.4f} +/-{ci:.4f} -> {'PASS' if ok else 'FAIL'}")
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, metric, phase, a, b, rule in OBSERVATIONS:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        held += ok
        print(f"  {oid} {lab}: {d:+.4f} +/-{ci:.4f} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")

    print("\nEXPLORATORY, not scored")
    for lab, metric, phase, a, b in EXPLORATORY:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
        print(f"  {lab}: {d:+.4f} +/-{ci:.4f}")
    print("\n  Mix curve, phase A means (local souls out of 100; the rest are stars):")
    curve = [("mix_10", 10), ("mix_30", 30), ("mix_50", 50), ("mix_70", 70), ("mix_90", 90), ("dead_100", 100)]
    tox, cau, pop = (phase_means(rows, m, "A") for m in ("toxic_rate", "caution", "population"))
    for cond, k in curve:
        mean = lambda pm: statistics.mean(v for (s, c), v in pm.items() if c == cond)  # noqa: E731
        print(f"    {k:>3} local: toxic {mean(tox):.2%}  caution {mean(cau):.3f}  population {mean(pop):.1f}")
    old = phase_means(rows, "when_old", "C")
    vals = [v for (s, c), v in old.items() if c == "dead_100_timed"]
    if vals:
        print(f"\n  Timing knowledge of the old spot, dead_100_timed, phase C: {statistics.mean(vals):+.4f} "
              f"(the blight season should mean nothing there)")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v6: timed souls, aged blends, star mixes")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 2000-2059 (do this once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None,
                        help="comma-separated seeds instead of a set (smoke tests: timing only, no results)")
    parser.add_argument("--conditions", type=str, default=None,
                        help="comma-separated conditions to run (default: all)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", default=os.path.join(HERE, "results"))
    args = parser.parse_args()

    smoke = bool(args.seed_list)
    if smoke:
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
    rows, timings = [], []
    jobs = [(s, c) for s in seeds for c in conditions]
    with multiprocessing.Pool(min(args.workers, len(jobs))) as workers:
        for seed, cond, world_rows, secs in workers.imap_unordered(run_world, jobs):
            rows.extend(world_rows)
            timings.append((seed, cond, secs, world_rows[-1]["population"] if world_rows else 0))
    seconds = time.time() - start

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if smoke else ("confirm" if args.confirm else "explore")
    path = os.path.join(args.out, f"soul_timing_{tag}_{int(time.time())}.csv")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    if smoke:
        # Blind: timing and whether each world stayed alive, no results.
        print(f"Soul inheritance v6 SMOKE TEST, seeds {seeds}: {len(jobs)} worlds in {seconds:.0f}s wall time\n")
        for seed, cond, secs, last_pop in sorted(timings):
            print(f"  seed {seed} {cond:<17} {secs:6.1f}s  {'alive' if last_pop > 0 else 'DIED OUT'} at the end")
        per_seed = sum(t[2] for t in timings) / len(seeds)
        print(f"\n  {per_seed:.0f}s of one core per seed (all conditions); the shrink rule triggers above 300s.")
        print(f"\nPer-window results (not to be read before the explore run): {path}")
        return

    if not args.confirm and any(c in V5_TWINS for c in conditions):
        ok, msg = check_against_v5(rows)
        print(f"REPRODUCTION CHECK against v5's explore CSV: {'PASS' if ok else 'FAIL'} ({msg})\n")
        if not ok:
            print("Stopping before any result is printed. Fix the code; change nothing else.")
            print(f"Per-window results: {path}")
            sys.exit(1)

    report(rows, label, seeds, seconds, conditions)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
