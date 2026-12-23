"""Soul inheritance experiment, v8: seasonal souls, and a cleaner measure of avoidance.

Builds on v7 (soul_lookahead.py), v6 (soul_timing.py) and v5 (soul_harsh.py): the same
harsh DigiSoup world, extended by subclassing, with src/ and the earlier scripts unchanged.
Design and predictions are in PREDICTIONS_v8.md, written and committed before this script
existed.

v7 found that inherited timing stayed unusable for two reasons: the v6/v7 soul's where
layer bakes the blight's cost into every season (its when layer only stores deviations),
and the far-season occupancy measure is moved by blight deaths even without souls.

Seasonal souls hold a full value per season and zone, learned only from ticks in that
season: seas[s][z] += 0.2 * (delta - seas[s][z]). They steer by the minimum of
seas[s..s+H] per zone (H = 0: seas[s]); the where layer is still learned, for caution and
v5's fear measures, but does not steer. The seasonal values live in v6's `when` slot, so
blending, rotation, fading and the dead-soul pool are v6's.

Entry propensity: of the critter-ticks that start in one of the four zones next to the
blight zone, the share that end inside it. Reported for the far seasons (8, 9, 0), the
lead-in (1-4) and the strike (5).

Each v8 condition runs on the world of a v7 condition and differs from it only in being
seasonal and in its horizon, so no_soul, dead_100 and dead_100_ahead must reproduce v7's
explore CSV row for row. Explore runs check this before printing any result.

Run:
  python experiments/soul_seasonal.py --seed-list 9999   # smoke test: timing only, no results
  python experiments/soul_seasonal.py                    # explore seeds 0-29
  python experiments/soul_seasonal.py --confirm          # held-out seeds 4000-4059, once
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
import soul_lookahead as v7  # noqa: E402
from soul_lookahead import (BLIGHT_SEASON, CHANGE_AT, FAR_SEASONS, FOOD_KINDS,  # noqa: E402
                            FOOD_SPAWN_CHANCE, FOOD_SPAWN_TRIES, HEIGHT, LEAD_SEASONS, N_ZONES,
                            SEASON_LEN, SEASONS, SPAWN_CHANCE, TOTAL_TICKS, TYPE_EVERY, WIDTH,
                            WINDOW, ZONE_COLS, ZONE_PX, blight_active, paired_diff, phase_means,
                            zone_of)

# --- v8: conditions ------------------------------------------------------------------------
# condition: (v7 condition whose world and souls it uses, horizon, seasonal soul?)
SPEC = {
    "no_soul": ("no_soul", 0, False),
    "dead_100": ("dead_100", 0, False),
    "dead_100_ahead": ("dead_100_ahead", 4, False),
    "blank_seasonal": ("blank_timed_ahead", 4, True),
    "dead_100_seasonal": ("dead_100_ahead", 4, True),
    "dead_100_seasonal_now": ("dead_100_timed", 0, True),
    "dead_100_seasonal_rotated": ("dead_100_ahead_rotated", 4, True),
}
CONDITIONS = list(SPEC)
V7_TWINS = [c for c, (base, h, seasonal) in SPEC.items()
            if base == c and not seasonal and h == v7.SPEC[base][1]]
V7_EXPLORE_CSV = os.path.join(HERE, "results", "soul_lookahead_explore_1798005813.csv")

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(4000, 4060)

STRIKE_SEASONS = {BLIGHT_SEASON}
GROUPS = (("far", FAR_SEASONS), ("lead", LEAD_SEASONS), ("strike", STRIKE_SEASONS))


class Critter8(v7.Critter7):
    """v7's Critter7; with a seasonal soul, learns and steers by full per-season values."""

    def move(self, zones):
        if self.when is None or not self.world.seasonal:
            return super().move(zones)                     # v5, v6 or v7 steering, unchanged
        s, h = self.world.season, self.world.horizon
        rows = [self.when[(s + k) % SEASONS] for k in range(h + 1)]
        steer = [min(r[z] for r in rows) for z in range(N_ZONES)]
        # As in v6 and v7: v5's move reads self.mem only to steer, so it is swapped for the
        # seasonal values for the call and restored. The where layer does not steer.
        where = self.mem
        self.mem = steer
        try:
            v5.HarshCritter.move(self, zones)
        finally:
            self.mem = where

    def learn(self, delta):
        if self.when is None or not self.world.seasonal:
            return super().learn(delta)
        s = self.world.scale
        z = zone_of(self.x, self.y)
        row = self.when[self.world.season]
        w = row[z] * s
        w += v5.LEARN_RATE * (delta - w)                  # a full value, not a deviation
        row[z] = w / s
        v5.HarshCritter.learn(self, delta)                 # where layer and caution, as v5

    def reproduce(self, critters, per_ud_events=None, ud=None):
        # v5's reproduce, same random draws in the same order; only the child's class differs.
        if self.dead or len(critters) > 600:
            return
        if self.energy > v5.REPRO_RESERVE + v5.CHILD_ENERGY and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution, when = self.world.child_soul6(self)
            child = Critter8(cx, cy, child_genome, self.world, memory, caution, when)
            child.energy = v5.CHILD_ENERGY
            self.energy -= v5.CHILD_ENERGY
            critters.append(child)
            self.world.win["births"] += 1


class World8(v7.World7):
    """One run of v7's world for one v8 condition: its base, plus seasonal souls and a horizon."""

    def __init__(self, seed, condition):
        v7cond, horizon, seasonal = SPEC[condition]
        self.seasonal = seasonal
        super().__init__(seed, v7cond)                     # built exactly as the v7 condition
        self.horizon = horizon
        self.condition = condition                         # the label written to every row
        for c in self.critters:                            # draws no random numbers
            c.__class__ = Critter8

    # v7's step(), with two changes marked "v8". Everything else, including the order of
    # random draws, is v7's.
    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
        self.blight_active = active = blight_active(t)
        self.season = season = (t // SEASON_LEN) % SEASONS
        far, lead = season in FAR_SEASONS, season in LEAD_SEASONS
        group = next((g for g, seasons in GROUPS if season in seasons), None)   # v8: entries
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
            self.critters.append(Critter8(random.randint(0, WIDTH), random.randint(0, HEIGHT),  # v8: class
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
            start_zone = zone_of(c.x, c.y)                           # v8: entries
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
            if group is not None and start_zone in near_blight:      # v8: entries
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
        win["population_sum"] += len(alive)

        self.scale *= self.keep
        self.tick += 1
        if self.tick % WINDOW == 0:
            self._close_window()

    def _close_window(self):
        win = self.win                                     # v5 replaces it when the window closes
        super()._close_window()
        row = self.rows[-1]
        for g, _ in GROUPS:
            near = win["near_" + g]
            row["entry_" + g] = win["enter_" + g] / near if near else ""


# --- experiment ----------------------------------------------------------------------------

def run_world(job):
    seed, condition = job
    start = time.time()
    world = World8(seed, condition)
    for _ in range(TOTAL_TICKS):
        world.step()
    return seed, condition, world.rows, time.time() - start


def _difference(rows, phase, a, b):
    pa, pb = phase_means(rows, a, phase), phase_means(rows, b, phase)
    return {k: pa[k] - pb[k] for k in pa if k in pb}


def metric_means(rows, metric, phase):
    if metric == "timing_avoid":      # v8: far-season minus lead-in entry propensity
        return _difference(rows, phase, "entry_far", "entry_lead")
    if metric == "timing_sel":        # v7: far-season rate minus blight-hit rate
        return _difference(rows, phase, "blight_far_rate", "blight_hit_rate")
    return phase_means(rows, metric, phase)


def one_sample(pm, cond):
    """Mean over seeds of one condition's values, and its 95% CI."""
    vals = [v for (s, c), v in pm.items() if c == cond]
    if len(vals) < 2:
        return float("nan"), float("nan")
    return statistics.mean(vals), 1.96 * statistics.stdev(vals) / math.sqrt(len(vals))


# (id, label, metric, phase, a, b, rule)
PREDICTIONS = [
    ("P1", "dead_100_seasonal - dead_100, far-season entry propensity, phase A", "entry_far", "A",
     "dead_100_seasonal", "dead_100", "gt"),
    ("P2", "dead_100_seasonal - dead_100_ahead, far-season entry propensity, phase A", "entry_far", "A",
     "dead_100_seasonal", "dead_100_ahead", "gt"),
    ("P3", "dead_100_seasonal - dead_100_ahead, timing avoidance, phase A", "timing_avoid", "A",
     "dead_100_seasonal", "dead_100_ahead", "gt"),
    ("P4", "dead_100_seasonal - dead_100_seasonal_rotated, timing avoidance, phase A", "timing_avoid", "A",
     "dead_100_seasonal", "dead_100_seasonal_rotated", "gt"),
    ("P5", "dead_100_seasonal - dead_100_seasonal_now, timing avoidance, phase A", "timing_avoid", "A",
     "dead_100_seasonal", "dead_100_seasonal_now", "gt"),
    ("P6", "dead_100_seasonal - dead_100_seasonal_now, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_seasonal", "dead_100_seasonal_now", "lt"),
    ("P7", "dead_100_seasonal - blank_seasonal, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_seasonal", "blank_seasonal", "lt"),
    ("P8", "dead_100_seasonal - dead_100, population, phase A", "population", "A",
     "dead_100_seasonal", "dead_100", "gt"),
]
TIMING_AVOID_PREDICTIONS = {"P3", "P4", "P5"}

# Added after the explore run (logged in PREDICTIONS_v8.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions. b = None means a
# one-sample check of condition a against zero.
OBSERVATIONS = [
    ("O1", "dead_100_seasonal timing avoidance above zero (one condition, phase A)", "timing_avoid", "A",
     "dead_100_seasonal", None, "gt"),
    ("O2", "dead_100_seasonal - dead_100, lead-in entry propensity, phase A", "entry_lead", "A",
     "dead_100_seasonal", "dead_100", "lt"),
    ("O3", "dead_100_seasonal - dead_100, strike entry propensity, phase A", "entry_strike", "A",
     "dead_100_seasonal", "dead_100", "lt"),
    ("O4", "dead_100_seasonal - dead_100_seasonal_rotated, timing knowledge of the blight, phase A",
     "when_blight", "A", "dead_100_seasonal", "dead_100_seasonal_rotated", "lt"),
    ("O5", "dead_100_seasonal - dead_100, births per window, phase A", "births", "A",
     "dead_100_seasonal", "dead_100", "lt"),
]

EXPLORATORY = [
    ("dead_100_seasonal - dead_100, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_seasonal", "dead_100"),
    ("dead_100_seasonal - dead_100_ahead, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_seasonal", "dead_100_ahead"),
    ("dead_100_seasonal - dead_100, lead-in entry propensity, phase A", "entry_lead", "A",
     "dead_100_seasonal", "dead_100"),
    ("dead_100_seasonal - dead_100, strike entry propensity, phase A", "entry_strike", "A",
     "dead_100_seasonal", "dead_100"),
    ("dead_100_seasonal - dead_100, toxic rate, phase A", "toxic_rate", "A", "dead_100_seasonal", "dead_100"),
    ("blank_seasonal - dead_100, toxic rate, phase A", "toxic_rate", "A", "blank_seasonal", "dead_100"),
    ("dead_100_seasonal_now - dead_100, population, phase A", "population", "A",
     "dead_100_seasonal_now", "dead_100"),
    ("blank_seasonal - dead_100, population, phase A", "population", "A", "blank_seasonal", "dead_100"),
    ("dead_100_seasonal - dead_100_seasonal_rotated, timing knowledge of the blight, phase A",
     "when_blight", "A", "dead_100_seasonal", "dead_100_seasonal_rotated"),
]


def check_against_v7(rows):
    """Rows of the v7-twin conditions must equal v7's explore CSV in every column v7 wrote."""
    if not os.path.exists(V7_EXPLORE_CSV):
        return False, f"v7 explore CSV not found: {V7_EXPLORE_CSV}"
    with open(V7_EXPLORE_CSV, newline="") as f:
        ref_rows = list(csv.DictReader(f))
    cols = [k for k in ref_rows[0].keys() if k != "condition"]
    ref = {(r["seed"], r["condition"], r["window"]): r for r in ref_rows}
    checked = values = 0
    problems = []
    for r in rows:
        if r["condition"] not in V7_TWINS:
            continue
        key = (str(r["seed"]), r["condition"], str(r["window"]))
        if key not in ref:
            problems.append(f"no v7 row for seed {r['seed']} {r['condition']} window {r['window']}")
            continue
        checked += 1
        for k in cols:
            values += 1
            mine = r.get(k, "")
            if str(mine) != ref[key][k]:
                problems.append(f"seed {r['seed']} {r['condition']} window {r['window']} {k}: "
                                f"v8 {mine!r} v7 {ref[key][k]!r}")
    if checked == 0:
        return False, "no v7-twin rows to check"
    if problems:
        return False, f"{len(problems)} mismatches, first: " + "; ".join(problems[:5])
    return True, f"{checked} rows, {values} values equal to v7's"


def report(rows, label, seeds, seconds, conditions):
    print(f"Soul inheritance v8 (seasonal souls in v5's harsh world), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, {SEASONS} seasons of {SEASON_LEN} ticks, blight in season "
          f"{BLIGHT_SEASON} ({seconds:.0f}s)\n")
    cols = [("population", "A", "pop A", "{:.1f}"), ("toxic_rate", "A", "toxic% A", "{:.2%}"),
            ("blight_hit_rate", "A", "bl hit% A", "{:.2%}"), ("entry_far", "A", "in far A", "{:.3%}"),
            ("entry_lead", "A", "in lead A", "{:.3%}"), ("entry_strike", "A", "in strike A", "{:.3%}"),
            ("timing_avoid", "A", "t-avoid A", "{:+.3%}"), ("blight_far_rate", "A", "far% A", "{:.2%}"),
            ("when_blight", "A", "when bl A", "{:+.3f}"), ("fear_blight", "A", "fear bl A", "{:+.3f}"),
            ("caution", "A", "caution A", "{:.3f}")]
    pms = {(m, p): metric_means(rows, m, p) for m, p, _, _ in cols}
    print(f"{'condition':<26}" + "".join(f"{lab:>12}" for _, _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, p, _, fmt in cols:
            vals = [v for (s, c), v in pms[(m, p)].items() if c == cond]
            cells.append(fmt.format(statistics.mean(vals)) if vals else "-")
        print(f"{cond:<26}" + "".join(f"{x:>12}" for x in cells))
    print("\nPhase A = ticks 500-1499. in far / in lead / in strike = entry propensity: of the critter-ticks")
    print("starting next to the blight zone, the share ending inside it, in seasons 8-9-0 / 1-4 / 5.")
    print("t-avoid = in far minus in lead. bl hit% and far% = share of critter-time in the blight zone while")
    print("it strikes / in the far seasons (v7). when bl = timing knowledge of the blight (seasonal and")
    print("deviation souls alike: season 5 minus the other seasons); fear bl = where-layer relative fear.\n")

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return

    m, ci = one_sample(metric_means(rows, "timing_avoid", "A"), "no_soul")
    measure_ok = (m - ci) <= 0 <= (m + ci)
    print("MEASURE CHECK (from PREDICTIONS_v8.md, not a prediction)")
    print(f"  no_soul timing avoidance, phase A: {m:+.5f} +/-{ci:.5f} -> "
          f"{'OK (includes zero)' if measure_ok else 'FLAGGED (excludes zero)'}")
    if not measure_ok:
        print("  Timing avoidance moves without any soul: P3, P4 and P5 are reported as unreliable.")

    print("\nPREDICTIONS (from PREDICTIONS_v8.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, metric, phase, a, b, rule in PREDICTIONS:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        passed += ok
        note = " (unreliable: measure check flagged)" if not measure_ok and pid in TIMING_AVOID_PREDICTIONS else ""
        print(f"  {pid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'PASS' if ok else 'FAIL'}{note}")
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, metric, phase, a, b, rule in OBSERVATIONS:
        pm = metric_means(rows, metric, phase)
        d, ci = one_sample(pm, a) if b is None else paired_diff(pm, a, b)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        held += ok
        print(f"  {oid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")

    print("\n  Births, deaths and cold-zone use, phase A means per window:")
    stats = {m: phase_means(rows, m, "A") for m in ("births", "deaths_predation", "deaths_age", "cold_rate",
                                                     "food", "population")}
    for cond in conditions:
        mean = lambda m: statistics.mean(v for (s, c), v in stats[m].items() if c == cond)  # noqa: E731
        print(f"    {cond:<26} births {mean('births'):5.1f} ({mean('births') / mean('population'):.3f} per "
              f"critter)  eaten {mean('deaths_predation'):4.1f}  old age {mean('deaths_age'):4.1f}  "
              f"cold {mean('cold_rate'):.1%}  food left {mean('food'):5.0f}")

    print("\nEXPLORATORY, not scored")
    for lab, metric, phase, a, b in EXPLORATORY:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
        print(f"  {lab}: {d:+.5f} +/-{ci:.5f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v8: seasonal souls, entry propensity")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 4000-4059 (do this once)")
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
    path = os.path.join(args.out, f"soul_seasonal_{tag}_{int(time.time())}.csv")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    if smoke:
        # Blind: timing and whether each world stayed alive, no results.
        print(f"Soul inheritance v8 SMOKE TEST, seeds {seeds}: {len(jobs)} worlds in {seconds:.0f}s wall time\n")
        for seed, cond, secs, last_pop in sorted(timings):
            print(f"  seed {seed} {cond:<26} {secs:6.1f}s  {'alive' if last_pop > 0 else 'DIED OUT'} at the end")
        per_seed = sum(t[2] for t in timings) / len(seeds)
        print(f"\n  {per_seed:.0f}s of one core per seed (all conditions); the shrink rule triggers above 300s.")
        print(f"\nPer-window results (not to be read before the explore run): {path}")
        return

    if not args.confirm and any(c in V7_TWINS for c in conditions):
        ok, msg = check_against_v7(rows)
        print(f"REPRODUCTION CHECK against v7's explore CSV: {'PASS' if ok else 'FAIL'} ({msg})\n")
        if not ok:
            print("Stopping before any result is printed. Fix the code; change nothing else.")
            print(f"Per-window results: {path}")
            sys.exit(1)

    report(rows, label, seeds, seconds, conditions)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
