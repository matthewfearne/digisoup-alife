"""Soul inheritance experiment, v9: the soul's form evolves.

Builds on v8 (soul_seasonal.py) and, through it, v5-v7: the same harsh DigiSoup world,
extended by subclassing, with src/ and the earlier scripts unchanged. Design and
predictions are in PREDICTIONS_v9.md, written and committed before this script existed.

Every critter has v8's soul (a where layer and a full seasonal map, both learned every
tick, blended from 100 recently dead souls at birth). Three numbers that control how the
soul is used are heritable genes:

  w      season weight, 0-1: steer by (1 - w) x where + w x (worst seasonal value over
         the coming H seasons). w = 0 is v5's dead_100 steering; w = 1, H = 4 is v8's
         dead_100_seasonal.
  H      horizon, 0-9 seasons.
  trust  0-1: a newborn's inherited soul (where, seasons, caution) is the blend x trust.

A child copies its parent's genes and mutates (w and trust: Gaussian sd 0.05, clipped;
H: +/-1 with chance 0.2, clipped). Every critter also carries inert shadow genes that are
inherited and mutate the same way but do nothing: the drift control. All gene draws use a
gene generator seeded by the seed alone, never the world's random module.

Three blight rhythms (cycle 250 ticks, 10 seasons of 25, no blight before tick 125):
  short        season 5 of every cycle, exactly v5-v8
  long         seasons 3-7 of every cycle
  long_random  5 seasons per cycle from a random start, wrapping round within the cycle
Each world runs evolving (`_evolve`) and with fixed genes w = 0, H = 0, trust = 1
(`_fixed`, plain dead_100 steering).

short_fixed runs v8's dead_100 code path and random draws, so its rows for ticks up to
3000 must equal v8's explore CSV (except the two timing-knowledge readouts, which v8's
untimed dead_100 never had). Explore runs check this before printing any result.

Run:
  python experiments/soul_evolving.py --seed-list 9999   # smoke test: timing only, no results
  python experiments/soul_evolving.py                    # explore seeds 0-29
  python experiments/soul_evolving.py --confirm          # held-out seeds 5000-5059, once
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
import soul_fullsim as v4  # noqa: E402
import soul_harsh as v5  # noqa: E402
import soul_seasonal as v8  # noqa: E402
from soul_seasonal import (CHANGE_AT, FAR_SEASONS, FOOD_KINDS, FOOD_SPAWN_CHANCE,  # noqa: E402
                           FOOD_SPAWN_TRIES, GROUPS, HEIGHT, LEAD_SEASONS, N_ZONES, SEASON_LEN,
                           SEASONS, SPAWN_CHANCE, TYPE_EVERY, WIDTH, WINDOW, ZONE_COLS, ZONE_PX,
                           paired_diff, zone_of)

# --- v9: runs, worlds, genes ---------------------------------------------------------------
TICKS = 20_000
PHASES = {"A": (500, 1500), "L": (15_000, 20_000)}

WORLDS = ("short", "long", "long_random")
CONDITIONS = [f"{w}_{m}" for w in WORLDS for m in ("evolve", "fixed")]
V8_BASE = "dead_100_seasonal"          # every v9 world is built as this v8 condition
V8_TWINS = {"short_fixed": "dead_100"}  # v9 condition: v8 condition it must equal up to tick 3000
V8_CHECK_TICKS = 3000
V8_EXPLORE_CSV = os.path.join(HERE, "results", "soul_seasonal_explore_1798020446.csv")
NOT_COMPARED = {"condition", "when_blight", "when_old"}   # see the module docstring

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(5000, 5060)

CYCLE = SEASON_LEN * SEASONS           # 250 ticks, v5's blight period
LONG_LEN = 5                           # seasons of blight per cycle in the long worlds
LONG_REGULAR = frozenset(range(3, 3 + LONG_LEN))

GENES = ("w", "H", "trust")
H_MAX = SEASONS - 1
MUT_SD = 0.05
H_STEP_CHANCE = 0.2
FIXED_GENES = (0.0, 0, 1.0)            # plain dead_100 steering, full inheritance
CHECK_GENES = (1.0, 4, 1.0)            # v8's dead_100_seasonal (base check only)


def clip01(x):
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def random_genes(rng):
    return (rng.random(), rng.randint(0, H_MAX), rng.random())


def mutate(genes, rng):
    w, h, trust = genes
    w = clip01(w + rng.gauss(0.0, MUT_SD))
    trust = clip01(trust + rng.gauss(0.0, MUT_SD))
    if rng.random() < H_STEP_CHANCE:
        h = min(H_MAX, max(0, h + rng.choice((-1, 1))))
    return (w, h, trust)


class Critter9(v8.Critter8):
    """v8's Critter8 (seasonal soul), steering by its own genes. Learning is v8's."""

    genes = FIXED_GENES
    shadow = None

    def move(self, zones):
        w, h, _ = self.genes
        if w == 0.0:
            return v5.HarshCritter.move(self, zones)       # steer by where, as v5's dead_100
        s = self.world.season
        rows = [self.when[(s + k) % SEASONS] for k in range(h + 1)]
        seas = [min(r[z] for r in rows) for z in range(N_ZONES)]
        steer = seas if w == 1.0 else [(1.0 - w) * m + w * v for m, v in zip(self.mem, seas)]
        # As in v6-v8: v5's move reads self.mem only to steer, so it is swapped for the
        # steering values for the call and restored.
        where = self.mem
        self.mem = steer
        try:
            v5.HarshCritter.move(self, zones)
        finally:
            self.mem = where

    def reproduce(self, critters, per_ud_events=None, ud=None):
        # v5's reproduce, same random draws in the same order; the child's class, genes and
        # trust-scaled soul differ. Gene draws use the world's gene generator.
        if self.dead or len(critters) > 600:
            return
        if self.energy > v5.REPRO_RESERVE + v5.CHILD_ENERGY and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution, when = self.world.child_soul6(self)
            genes, shadow = self.world.child_genes(self)
            trust = genes[2]
            if trust != 1.0 and memory is not None:
                memory = [m * trust for m in memory]
                caution *= trust
                when = [[v * trust for v in row] for row in when]
            child = Critter9(cx, cy, child_genome, self.world, memory, caution, when)
            child.genes, child.shadow = genes, shadow
            child.energy = v5.CHILD_ENERGY
            self.energy -= v5.CHILD_ENERGY
            critters.append(child)
            self.world.win["births"] += 1


class World9(v8.World8):
    """One run of v8's dead_100_seasonal world with a blight rhythm and heritable genes."""

    def __init__(self, seed, condition):
        rhythm, mode = condition.rsplit("_", 1)
        if rhythm not in WORLDS or mode not in ("evolve", "fixed", "check"):
            raise ValueError(condition)
        self.rhythm, self.mode = rhythm, mode
        self.evolving = mode == "evolve"
        self.fixed_genes = CHECK_GENES if mode == "check" else FIXED_GENES
        super().__init__(seed, V8_BASE)                    # built exactly as v8's condition
        self.condition = condition                         # the label written to every row
        self.grng = random.Random(seed * 104_729 + 3)      # genes only
        brng = random.Random(seed * 1_000_003 + 11)        # long_random's blight starts only
        self.starts = [brng.randint(0, SEASONS - 1) for _ in range(TICKS // CYCLE + 2)]
        self.min_alive = len(self.critters)
        for c in self.critters:                            # draws no world random numbers
            c.__class__ = Critter9
            c.genes, c.shadow = self.new_genes()

    def new_genes(self):
        if self.evolving:
            return random_genes(self.grng), random_genes(self.grng)
        return self.fixed_genes, None

    def child_genes(self, parent):
        if self.evolving:
            return mutate(parent.genes, self.grng), mutate(parent.shadow, self.grng)
        return self.fixed_genes, None

    def blight_on(self, t):
        if t < v5.BLIGHT_START:
            return False
        if self.rhythm == "short":
            return v5.blight_active(t)                     # season 5, exactly v5-v8
        season = (t // SEASON_LEN) % SEASONS
        if self.rhythm == "long":
            return season in LONG_REGULAR
        return (season - self.starts[t // CYCLE]) % SEASONS < LONG_LEN

    # v8's step(), with three changes marked "v9". Everything else, including the order of
    # random draws, is v8's.
    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
        self.blight_active = active = self.blight_on(t)                  # v9: rhythm
        self.season = season = (t // SEASON_LEN) % SEASONS
        far, lead = season in FAR_SEASONS, season in LEAD_SEASONS
        group = next((g for g, seasons in GROUPS if season in seasons), None)
        near_blight = v4.ZONE_NEIGHBOURS[self.blight]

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
            spawn = Critter9(random.randint(0, WIDTH), random.randint(0, HEIGHT), None, self)
            spawn.genes, spawn.shadow = self.new_genes()                 # v9: genes
            self.critters.append(spawn)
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
            start_zone = zone_of(c.x, c.y)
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
            if far:
                win["far_ticks"] += 1
                if z == blight:
                    win["blight_far"] += 1
            elif lead:
                win["lead_ticks"] += 1
                if z == blight:
                    win["blight_lead"] += 1
            if group is not None and start_zone in near_blight:
                win["near_" + group] += 1
                if z == blight:
                    win["enter_" + group] += 1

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
                    self.pool.append(c.full_soul())
            else:
                alive.append(c)
        self.critters = alive
        self.min_alive = min(self.min_alive, len(alive))                 # v9: extinction watch
        win["population_sum"] += len(alive)

        self.scale *= self.keep
        self.tick += 1
        if self.tick % WINDOW == 0:
            self._close_window()

    def _close_window(self):
        super()._close_window()
        row = self.rows[-1]
        for i, name in enumerate(GENES):
            if self.evolving and self.critters:
                row["gene_" + name] = statistics.mean(c.genes[i] for c in self.critters)
                row["shadow_" + name] = statistics.mean(c.shadow[i] for c in self.critters)
            else:
                row["gene_" + name] = row["shadow_" + name] = ""


# --- experiment ----------------------------------------------------------------------------

def run_world(job):
    seed, condition, ticks = job
    start = time.time()
    world = World9(seed, condition)
    for _ in range(ticks):
        world.step()
    return seed, condition, world.rows, time.time() - start, world.min_alive


def phase_means(rows, metric, phase):
    lo, hi = PHASES[phase]
    out = {}
    for r in rows:
        if lo <= r["tick_end"] - WINDOW < hi and r.get(metric, "") != "":
            out.setdefault((r["seed"], r["condition"]), []).append(float(r[metric]))
    return {k: statistics.mean(v) for k, v in out.items()}


def cross_diff(rows, phase, ma, ca, mb, cb):
    """Paired by seed: metric ma of condition ca minus metric mb of condition cb."""
    pa, pb = phase_means(rows, ma, phase), phase_means(rows, mb, phase)
    seeds = sorted({s for s, c in pa if c == ca} & {s for s, c in pb if c == cb})
    diffs = [pa[(s, ca)] - pb[(s, cb)] for s in seeds]
    if len(diffs) < 2:
        return float("nan"), float("nan")
    return statistics.mean(diffs), 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs))


# (id, label, (metric a, condition a), (metric b, condition b), rule), all phase L
PREDICTIONS = [
    ("P1", "long_evolve: w - shadow w", ("gene_w", "long_evolve"), ("shadow_w", "long_evolve"), "gt"),
    ("P2", "w: long_evolve - long_random_evolve", ("gene_w", "long_evolve"),
     ("gene_w", "long_random_evolve"), "gt"),
    ("P3", "w: long_evolve - short_evolve", ("gene_w", "long_evolve"), ("gene_w", "short_evolve"), "gt"),
    ("P4", "short_evolve: w - shadow w", ("gene_w", "short_evolve"), ("shadow_w", "short_evolve"), "lt"),
    ("P5", "long_evolve: H - shadow H", ("gene_H", "long_evolve"), ("shadow_H", "long_evolve"), "gt"),
    ("P6", "short_evolve: trust - shadow trust", ("gene_trust", "short_evolve"),
     ("shadow_trust", "short_evolve"), "gt"),
    ("P7", "long: population, evolve - fixed", ("population", "long_evolve"), ("population", "long_fixed"), "gt"),
    ("P8", "long: blight-hit rate, evolve - fixed", ("blight_hit_rate", "long_evolve"),
     ("blight_hit_rate", "long_fixed"), "lt"),
]
CROSS_WORLD_PREDICTIONS = {"P2", "P3"}

# Added after the explore run (logged in PREDICTIONS_v9.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions. Same form as PREDICTIONS.
OBSERVATIONS = [
    ("O1", "short_evolve: w - shadow w", ("gene_w", "short_evolve"), ("shadow_w", "short_evolve"), "gt"),
    ("O2", "long_random_evolve: w - shadow w", ("gene_w", "long_random_evolve"),
     ("shadow_w", "long_random_evolve"), "gt"),
    ("O3", "short_evolve: H - shadow H", ("gene_H", "short_evolve"), ("shadow_H", "short_evolve"), "lt"),
    ("O4", "long_random_evolve: H - shadow H", ("gene_H", "long_random_evolve"),
     ("shadow_H", "long_random_evolve"), "lt"),
    ("O5", "long_random_evolve: trust - shadow trust", ("gene_trust", "long_random_evolve"),
     ("shadow_trust", "long_random_evolve"), "lt"),
    ("O6", "short: cold-zone rate, evolve - fixed", ("cold_rate", "short_evolve"), ("cold_rate", "short_fixed"), "lt"),
    ("O7", "long: cold-zone rate, evolve - fixed", ("cold_rate", "long_evolve"), ("cold_rate", "long_fixed"), "lt"),
    ("O8", "long_random: cold-zone rate, evolve - fixed", ("cold_rate", "long_random_evolve"),
     ("cold_rate", "long_random_fixed"), "lt"),
    ("O9", "long: births, evolve - fixed", ("births", "long_evolve"), ("births", "long_fixed"), "gt"),
    ("O10", "short: blight-hit rate, evolve - fixed", ("blight_hit_rate", "short_evolve"),
     ("blight_hit_rate", "short_fixed"), "gt"),
]
# O11 (a count, no CI): fewer evolving runs than fixed runs have a window with no critters.


def crashed_runs(rows):
    """Per condition: how many seeds have at least one window with zero mean population."""
    out = {}
    for r in rows:
        key = (r["seed"], r["condition"])
        out[key] = out.get(key, False) or float(r["population"]) == 0.0
    counts = {}
    for (s, c), crashed in out.items():
        counts[c] = counts.get(c, 0) + crashed
    return counts

# (label, (metric a, condition a), (metric b, condition b)), phase L, not scored
EXPLORATORY = (
    [(f"{w}_evolve: {g} - shadow {g}", (f"gene_{g}", f"{w}_evolve"), (f"shadow_{g}", f"{w}_evolve"))
     for w in WORLDS for g in GENES]
    + [(f"{w}: {m}, evolve - fixed", (m, f"{w}_evolve"), (m, f"{w}_fixed"))
       for w in WORLDS for m in ("population", "births", "blight_hit_rate")]
)


def check_against_v8(rows):
    """short_fixed rows up to tick 3000 must equal v8's dead_100 rows in v8's columns."""
    if not os.path.exists(V8_EXPLORE_CSV):
        return False, f"v8 explore CSV not found: {V8_EXPLORE_CSV}"
    with open(V8_EXPLORE_CSV, newline="") as f:
        ref_rows = list(csv.DictReader(f))
    cols = [k for k in ref_rows[0].keys() if k not in NOT_COMPARED]
    ref = {(r["seed"], r["condition"], r["window"]): r for r in ref_rows}
    checked = values = 0
    problems = []
    for r in rows:
        if r["condition"] not in V8_TWINS or r["tick_end"] > V8_CHECK_TICKS:
            continue
        key = (str(r["seed"]), V8_TWINS[r["condition"]], str(r["window"]))
        if key not in ref:
            problems.append(f"no v8 row for seed {r['seed']} {key[1]} window {r['window']}")
            continue
        checked += 1
        for k in cols:
            values += 1
            mine = r.get(k, "")
            if str(mine) != ref[key][k]:
                problems.append(f"seed {r['seed']} {r['condition']} window {r['window']} {k}: "
                                f"v9 {mine!r} v8 {ref[key][k]!r}")
    if checked == 0:
        return False, "no rows to check"
    if problems:
        return False, f"{len(problems)} mismatches, first: " + "; ".join(problems[:5])
    return True, f"{checked} rows, {values} values equal to v8's"


def _mean(pm, cond):
    vals = [v for (s, c), v in pm.items() if c == cond]
    return statistics.mean(vals) if vals else float("nan")


def report(rows, label, seeds, seconds, conditions, ticks):
    lo, hi = PHASES["L"]
    print(f"Soul inheritance v9 (evolving souls in v5's harsh world), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {ticks} ticks, phase L = ticks {lo}-{hi - 1} ({seconds:.0f}s)\n")
    cols = [("gene_w", "w", "{:.3f}"), ("shadow_w", "sh w", "{:.3f}"), ("gene_H", "H", "{:.2f}"),
            ("shadow_H", "sh H", "{:.2f}"), ("gene_trust", "trust", "{:.3f}"),
            ("shadow_trust", "sh trust", "{:.3f}"), ("population", "pop", "{:.1f}"),
            ("births", "births", "{:.1f}"), ("blight_hit_rate", "bl hit%", "{:.2%}"),
            ("toxic_rate", "toxic%", "{:.2%}"), ("caution", "caution", "{:.3f}")]
    pms = {m: phase_means(rows, m, "L") for m, _, _ in cols}
    print(f"{'condition':<22}" + "".join(f"{lab:>10}" for _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, _, fmt in cols:
            v = _mean(pms[m], cond)
            cells.append("-" if math.isnan(v) else fmt.format(v))
        print(f"{cond:<22}" + "".join(f"{x:>10}" for x in cells))
    print("\nPhase-L means. w = season weight, H = look-ahead horizon, trust = weight on the inherited soul;")
    print("sh = the inert shadow copies (drift control). bl hit% = share of critter-time in the blight zone")
    print("while it strikes.\n")

    print("Gene means over time (evolving worlds; means over seeds, every 2,000 ticks):")
    marks = list(range(2000, ticks + 1, 2000))
    for cond in [c for c in conditions if c.endswith("_evolve")]:
        for g in GENES:
            series = []
            for t in marks:
                vals = [float(r["gene_" + g]) for r in rows
                        if r["condition"] == cond and r["tick_end"] == t and r["gene_" + g] != ""]
                series.append(f"{statistics.mean(vals):.2f}" if vals else "  - ")
            print(f"  {cond:<20} {g:<6}" + " ".join(f"{x:>5}" for x in series))
    print()

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return

    print("MEASURE CHECK (from PREDICTIONS_v9.md, not a prediction): shadow genes should not differ between worlds")
    measure_ok = True
    for g in GENES:
        for other in ("short_evolve", "long_random_evolve"):
            d, ci = cross_diff(rows, "L", f"shadow_{g}", "long_evolve", f"shadow_{g}", other)
            ok = (d - ci) <= 0 <= (d + ci)
            measure_ok &= ok
            print(f"  shadow {g}: long_evolve - {other}: {d:+.4f} +/-{ci:.4f} -> "
                  f"{'OK' if ok else 'FLAGGED'}")
    if not measure_ok:
        print("  Shadow genes differ between worlds: P2 and P3 are reported as unreliable.")

    print("\nPREDICTIONS (from PREDICTIONS_v9.md; phase L, paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, (ma, ca), (mb, cb), rule in PREDICTIONS:
        d, ci = cross_diff(rows, "L", ma, ca, mb, cb)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        passed += ok
        note = " (unreliable: measure check flagged)" if not measure_ok and pid in CROSS_WORLD_PREDICTIONS else ""
        print(f"  {pid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'PASS' if ok else 'FAIL'}{note}")
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions; phase L)")
    held = 0
    for oid, lab, (ma, ca), (mb, cb), rule in OBSERVATIONS:
        d, ci = cross_diff(rows, "L", ma, ca, mb, cb)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        held += ok
        print(f"  {oid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'holds' if ok else 'not clear'}")
    crashes = crashed_runs(rows)
    n_evolve = sum(crashes.get(f"{w}_evolve", 0) for w in WORLDS)
    n_fixed = sum(crashes.get(f"{w}_fixed", 0) for w in WORLDS)
    ok = n_evolve < n_fixed
    held += ok
    print(f"  O11 runs with a window of no critters, all evolving vs all fixed (a count, no CI): "
          f"{n_evolve} vs {n_fixed} -> {'holds' if ok else 'not clear'}")
    print("      per condition: " + ", ".join(f"{c} {crashes.get(c, 0)}" for c in conditions))
    print(f"\n  {held} of {len(OBSERVATIONS) + 1} observations held.")

    print("\n  Births, deaths, cold-zone use and food left, phase-L means per window:")
    stats = {m: phase_means(rows, m, "L") for m in ("births", "deaths_predation", "deaths_age",
                                                     "deaths_danger", "cold_rate", "food")}
    for cond in conditions:
        mean = lambda m: _mean(stats[m], cond)  # noqa: E731
        print(f"    {cond:<20} births {mean('births'):5.1f}  eaten {mean('deaths_predation'):4.1f}  "
              f"old age {mean('deaths_age'):4.1f}  danger {mean('deaths_danger'):4.2f}  "
              f"cold {mean('cold_rate'):.1%}  food left {mean('food'):5.0f}")

    print("\nEXPLORATORY, not scored (phase L)")
    for lab, (ma, ca), (mb, cb) in EXPLORATORY:
        d, ci = cross_diff(rows, "L", ma, ca, mb, cb)
        print(f"  {lab}: {d:+.5f} +/-{ci:.5f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v9: evolving souls")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 5000-5059 (do this once)")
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
    jobs = [(s, c, TICKS) for s in seeds for c in conditions]
    with multiprocessing.Pool(min(args.workers, len(jobs))) as workers:
        for seed, cond, world_rows, secs, min_alive in workers.imap_unordered(run_world, jobs):
            rows.extend(world_rows)
            timings.append((seed, cond, secs, min_alive))
    seconds = time.time() - start

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if smoke else ("confirm" if args.confirm else "explore")
    path = os.path.join(args.out, f"soul_evolving_{tag}_{int(time.time())}.csv")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    if smoke:
        # Blind: timing and whether each world ever ran out of critters, no results.
        print(f"Soul inheritance v9 SMOKE TEST, seeds {seeds}: {len(jobs)} worlds in {seconds:.0f}s wall time\n")
        for seed, cond, secs, min_alive in sorted(timings):
            print(f"  seed {seed} {cond:<20} {secs:7.1f}s  "
                  f"{'never ran out' if min_alive > 0 else 'RAN OUT OF CRITTERS'}")
        per_seed = sum(t[2] for t in timings) / len(seeds)
        print(f"\n  {per_seed:.0f}s of one core per seed (all conditions); the shrink rule triggers above 900s.")
        print(f"\nPer-window results (not to be read before the explore run): {path}")
        return

    if not args.confirm and any(c in V8_TWINS for c in conditions):
        ok, msg = check_against_v8(rows)
        print(f"REPRODUCTION CHECK against v8's explore CSV: {'PASS' if ok else 'FAIL'} ({msg})\n")
        if not ok:
            print("Stopping before any result is printed. Fix the code; change nothing else.")
            print(f"Per-window results: {path}")
            sys.exit(1)

    for seed, cond, secs, min_alive in sorted(timings):
        if min_alive == 0:
            print(f"Note: seed {seed} {cond} ran out of critters at some point.")
    report(rows, label, seeds, seconds, conditions, TICKS)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
