"""Soul inheritance experiment, v7: can inherited timing be used if souls look ahead?

Builds on v6 (soul_timing.py), which builds on v5 (soul_harsh.py): the same harsh DigiSoup
world, extended by subclassing, with src/, soul_harsh.py and soul_timing.py unchanged.
Design and predictions are in PREDICTIONS_v7.md, written and committed before this script
existed.

v6 found that inherited timed souls carry *when* the blight strikes but cannot act on it:
steering out of a 400 px zone takes about 35-120 ticks, the blight lasts 25, and v6's timed
souls steered by the current season only. v7 changes one thing, how a timed critter steers:

  - present (v6):      where + when[s]
  - look-ahead, H:     where + min(when[s], when[s+1], ..., when[s+H]), per zone

Learning, forgetting, caution, flinching and blending are v6's. Each v7 condition runs on
the world of a v6 condition (its "base") and differs from it only in the horizon, so
no_soul, dead_100, blank_timed and dead_100_timed (horizon 0) must reproduce v6's explore
CSV row for row. Explore runs check this before printing any result.

Run:
  python experiments/soul_lookahead.py --seed-list 9999   # smoke test: timing only, no results
  python experiments/soul_lookahead.py                    # explore seeds 0-29
  python experiments/soul_lookahead.py --confirm          # held-out seeds 3000-3059, once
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
import soul_timing as v6  # noqa: E402
from soul_timing import (BLIGHT_SEASON, CHANGE_AT, FOOD_KINDS, FOOD_SPAWN_CHANCE,  # noqa: E402
                         FOOD_SPAWN_TRIES, HEIGHT, N_ZONES, SEASON_LEN, SEASONS, SPAWN_CHANCE,
                         TOTAL_TICKS, TYPE_EVERY, WIDTH, WINDOW, ZONE_COLS, ZONE_PX, blight_active,
                         paired_diff, phase_means, zone_of)

# --- v7: conditions ------------------------------------------------------------------------
# condition: (v6 condition whose world and souls it uses, look-ahead horizon in seasons)
SPEC = {
    "no_soul": ("no_soul", 0),
    "dead_100": ("dead_100", 0),
    "blank_timed": ("blank_timed", 0),
    "dead_100_timed": ("dead_100_timed", 0),
    "blank_timed_ahead": ("blank_timed", 4),
    "dead_100_ahead": ("dead_100_timed", 4),
    "dead_100_ahead2": ("dead_100_timed", 2),
    "dead_100_ahead_rotated": ("dead_100_rotated", 4),
}
CONDITIONS = list(SPEC)
V6_TWINS = [c for c, (base, h) in SPEC.items() if base == c and h == 0]
V6_EXPLORE_CSV = os.path.join(HERE, "results", "soul_timing_explore_1797894466.csv")

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(3000, 3060)

# Season groups for the new measures (all calm: the blight strikes only in BLIGHT_SEASON).
FAR_SEASONS = {8, 9, 0}
LEAD_SEASONS = {1, 2, 3, 4}
MAX_H = max(h for _, h in SPEC.values())
assert BLIGHT_SEASON == 5 and SEASONS == 10
assert all((BLIGHT_SEASON - s) % SEASONS > MAX_H for s in FAR_SEASONS), \
    "no look-ahead window may reach the blight from a far season"
assert all(0 < (BLIGHT_SEASON - s) % SEASONS <= MAX_H for s in LEAD_SEASONS)


class Critter7(v6.Critter6):
    """v6's Critter6; with a look-ahead horizon, steers by the worst of the coming seasons."""

    def move(self, zones):
        h = self.world.horizon
        if self.when is None or h == 0:
            return super().move(zones)                     # v5 or v6 steering, unchanged
        s = self.world.season
        rows = [self.when[(s + k) % SEASONS] for k in range(h + 1)]
        ahead = [min(r[z] for r in rows) for z in range(N_ZONES)]
        # As in v6: v5's move reads self.mem only to steer, so it is swapped for the
        # combined values for the call and restored. (Both layers are stored against the
        # same fading scale, and the scale is positive, so the minimum is unaffected.)
        where = self.mem
        self.mem = [a + b for a, b in zip(where, ahead)]
        try:
            v5.HarshCritter.move(self, zones)
        finally:
            self.mem = where

    def reproduce(self, critters, per_ud_events=None, ud=None):
        # v6's reproduce (itself v5's), same random draws in the same order; only the
        # child's class differs.
        if self.dead or len(critters) > 600:
            return
        if self.energy > v5.REPRO_RESERVE + v5.CHILD_ENERGY and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            cx = self.x + random.randint(-10, 10)
            cy = self.y + random.randint(-10, 10)
            memory, caution, when = self.world.child_soul6(self)
            child = Critter7(cx, cy, child_genome, self.world, memory, caution, when)
            child.energy = v5.CHILD_ENERGY
            self.energy -= v5.CHILD_ENERGY
            critters.append(child)
            self.world.win["births"] += 1


class World7(v6.World6):
    """One run of v6's world for one v7 condition: its base condition's world, plus a horizon."""

    def __init__(self, seed, condition):
        self.base, self.horizon = SPEC[condition]
        super().__init__(seed, self.base)                  # built exactly as the base condition
        self.condition = condition                         # the label written to every row
        for c in self.critters:                            # draws no random numbers
            c.__class__ = Critter7

    def child_soul6(self, parent):
        # v6 picks the soul by condition name; ask it under the base name.
        label, self.condition = self.condition, self.base
        try:
            return super().child_soul6(parent)
        finally:
            self.condition = label

    # v6's step(), with two changes marked "v7". Everything else, including the order of
    # random draws, is v6's.
    def step(self):
        t = self.tick
        if t == CHANGE_AT:
            self.change_world()
        self.blight_active = active = blight_active(t)
        self.season = season = (t // SEASON_LEN) % SEASONS
        far, lead = season in FAR_SEASONS, season in LEAD_SEASONS   # v7: season groups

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
            self.critters.append(Critter7(random.randint(0, WIDTH), random.randint(0, HEIGHT),  # v7: class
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
            if far:                                                  # v7: season groups
                win["far_ticks"] += 1
                if z == blight:
                    win["blight_far"] += 1
            elif lead:
                win["lead_ticks"] += 1
                if z == blight:
                    win["blight_lead"] += 1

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
        row["blight_far_rate"] = win["blight_far"] / win["far_ticks"] if win["far_ticks"] else ""
        row["blight_lead_rate"] = win["blight_lead"] / win["lead_ticks"] if win["lead_ticks"] else ""


# --- experiment ----------------------------------------------------------------------------

def run_world(job):
    seed, condition = job
    start = time.time()
    world = World7(seed, condition)
    for _ in range(TOTAL_TICKS):
        world.step()
    return seed, condition, world.rows, time.time() - start


def _difference(rows, phase, a, b):
    pa, pb = phase_means(rows, a, phase), phase_means(rows, b, phase)
    return {k: pa[k] - pb[k] for k in pa if k in pb}


def metric_means(rows, metric, phase):
    if metric == "timing_sel":        # v7: far-season rate minus blight-hit rate
        return _difference(rows, phase, "blight_far_rate", "blight_hit_rate")
    if metric == "selectivity":       # v6: calm-time rate minus blight-hit rate
        return _difference(rows, phase, "blight_calm_rate", "blight_hit_rate")
    return phase_means(rows, metric, phase)


# (id, label, metric, phase, a, b, rule)
PREDICTIONS = [
    ("P1", "dead_100_ahead - dead_100_timed, timing selectivity, phase A", "timing_sel", "A",
     "dead_100_ahead", "dead_100_timed", "gt"),
    ("P2", "dead_100_ahead - dead_100_ahead_rotated, timing selectivity, phase A", "timing_sel", "A",
     "dead_100_ahead", "dead_100_ahead_rotated", "gt"),
    ("P3", "dead_100_ahead - dead_100_timed, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "dead_100_timed", "lt"),
    ("P4", "dead_100_ahead - dead_100, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "dead_100", "lt"),
    ("P5", "dead_100_ahead - dead_100, far-season rate, phase A", "blight_far_rate", "A",
     "dead_100_ahead", "dead_100", "gt"),
    ("P6", "dead_100_ahead - blank_timed_ahead, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "blank_timed_ahead", "lt"),
    ("P7", "dead_100_ahead - dead_100_ahead2, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "dead_100_ahead2", "lt"),
    ("P8", "dead_100_ahead - dead_100_timed, population, phase A", "population", "A",
     "dead_100_ahead", "dead_100_timed", "gt"),
]

# Added after the explore run (logged in PREDICTIONS_v7.md): a pattern seen on the explore
# seeds, checked on the held-out seeds. Not scored as a prediction.
OBSERVATIONS = [
    ("O1", "dead_100_ahead - dead_100_ahead_rotated, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "dead_100_ahead_rotated", "lt"),
]

EXPLORATORY = [
    ("dead_100_ahead2 - dead_100_timed, timing selectivity, phase A", "timing_sel", "A",
     "dead_100_ahead2", "dead_100_timed"),
    ("dead_100_ahead2 - dead_100_timed, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead2", "dead_100_timed"),
    ("blank_timed_ahead - blank_timed, timing selectivity, phase A", "timing_sel", "A",
     "blank_timed_ahead", "blank_timed"),
    ("blank_timed_ahead - blank_timed, blight-hit rate, phase A", "blight_hit_rate", "A",
     "blank_timed_ahead", "blank_timed"),
    ("dead_100_ahead - dead_100_timed, lead-in rate, phase A", "blight_lead_rate", "A",
     "dead_100_ahead", "dead_100_timed"),
    ("dead_100_ahead - dead_100, population, phase A", "population", "A", "dead_100_ahead", "dead_100"),
    ("dead_100_ahead - dead_100, toxic rate, phase A", "toxic_rate", "A", "dead_100_ahead", "dead_100"),
    ("dead_100_ahead - dead_100_ahead_rotated, blight-hit rate, phase A", "blight_hit_rate", "A",
     "dead_100_ahead", "dead_100_ahead_rotated"),
    ("dead_100_ahead - dead_100_timed, timing knowledge of the blight, phase A", "when_blight", "A",
     "dead_100_ahead", "dead_100_timed"),
]


def check_against_v6(rows):
    """Rows of the v6-twin conditions must equal v6's explore CSV in every column v6 wrote."""
    if not os.path.exists(V6_EXPLORE_CSV):
        return False, f"v6 explore CSV not found: {V6_EXPLORE_CSV}"
    with open(V6_EXPLORE_CSV, newline="") as f:
        ref_rows = list(csv.DictReader(f))
    cols = [k for k in ref_rows[0].keys() if k != "condition"]
    ref = {(r["seed"], r["condition"], r["window"]): r for r in ref_rows}
    checked = values = 0
    problems = []
    for r in rows:
        if r["condition"] not in V6_TWINS:
            continue
        key = (str(r["seed"]), r["condition"], str(r["window"]))
        if key not in ref:
            problems.append(f"no v6 row for seed {r['seed']} {r['condition']} window {r['window']}")
            continue
        checked += 1
        for k in cols:
            values += 1
            mine = r.get(k, "")
            if str(mine) != ref[key][k]:
                problems.append(f"seed {r['seed']} {r['condition']} window {r['window']} {k}: "
                                f"v7 {mine!r} v6 {ref[key][k]!r}")
    if checked == 0:
        return False, "no v6-twin rows to check"
    if problems:
        return False, f"{len(problems)} mismatches, first: " + "; ".join(problems[:5])
    return True, f"{checked} rows, {values} values equal to v6's"


def report(rows, label, seeds, seconds, conditions):
    print(f"Soul inheritance v7 (look-ahead timed souls in v5's harsh world), {label}: seeds "
          f"{seeds[0]}-{seeds[-1]} ({len(seeds)}), {TOTAL_TICKS} ticks, {SEASONS} seasons of {SEASON_LEN} "
          f"ticks, blight in season {BLIGHT_SEASON} ({seconds:.0f}s)\n")
    cols = [("population", "A", "pop A", "{:.1f}"), ("toxic_rate", "A", "toxic% A", "{:.2%}"),
            ("blight_hit_rate", "A", "bl hit% A", "{:.2%}"), ("blight_lead_rate", "A", "lead% A", "{:.2%}"),
            ("blight_far_rate", "A", "far% A", "{:.2%}"), ("timing_sel", "A", "t-sel A", "{:+.2%}"),
            ("blight_calm_rate", "A", "calm% A", "{:.2%}"), ("selectivity", "A", "v6 sel A", "{:+.2%}"),
            ("when_blight", "A", "when bl A", "{:+.3f}"), ("caution", "A", "caution A", "{:.3f}"),
            ("deaths_danger", "A", "danger/100t", "{:.1f}")]
    pms = {(m, p): metric_means(rows, m, p) for m, p, _, _ in cols}
    print(f"{'condition':<23}" + "".join(f"{lab:>12}" for _, _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, p, _, fmt in cols:
            vals = [v for (s, c), v in pms[(m, p)].items() if c == cond]
            cells.append(fmt.format(statistics.mean(vals)) if vals else "-")
        print(f"{cond:<23}" + "".join(f"{x:>12}" for x in cells))
    print("\nPhase A = ticks 500-1499. Rates are shares of critter-time in the blight zone: bl hit% while it")
    print("strikes (season 5), lead% in seasons 1-4, far% in seasons 8, 9 and 0, calm% whenever it is calm.")
    print("t-sel = far minus hit (v7's timing selectivity); v6 sel = calm minus hit; when bl = timing")
    print("knowledge of the blight (negative = the blight season is remembered as bad).\n")

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return
    print("PREDICTIONS (from PREDICTIONS_v7.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, metric, phase, a, b, rule in PREDICTIONS:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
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

    print("\n  Where-layer fear of the blight zone against timing knowledge, phase A means:")
    fear, when = phase_means(rows, "fear_blight", "A"), phase_means(rows, "when_blight", "A")
    for cond in conditions:
        f = [v for (s, c), v in fear.items() if c == cond]
        w = [v for (s, c), v in when.items() if c == cond]
        if f:
            print(f"    {cond:<23} fear {statistics.mean(f):+.3f}" +
                  (f"  timing {statistics.mean(w):+.3f}" if w else ""))

    print("\nEXPLORATORY, not scored")
    for lab, metric, phase, a, b in EXPLORATORY:
        d, ci = paired_diff(metric_means(rows, metric, phase), a, b)
        print(f"  {lab}: {d:+.4f} +/-{ci:.4f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v7: look-ahead timed souls")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 3000-3059 (do this once)")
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
    path = os.path.join(args.out, f"soul_lookahead_{tag}_{int(time.time())}.csv")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    if smoke:
        # Blind: timing and whether each world stayed alive, no results.
        print(f"Soul inheritance v7 SMOKE TEST, seeds {seeds}: {len(jobs)} worlds in {seconds:.0f}s wall time\n")
        for seed, cond, secs, last_pop in sorted(timings):
            print(f"  seed {seed} {cond:<23} {secs:6.1f}s  {'alive' if last_pop > 0 else 'DIED OUT'} at the end")
        per_seed = sum(t[2] for t in timings) / len(seeds)
        print(f"\n  {per_seed:.0f}s of one core per seed (all conditions); the shrink rule triggers above 300s.")
        print(f"\nPer-window results (not to be read before the explore run): {path}")
        return

    if not args.confirm and any(c in V6_TWINS for c in conditions):
        ok, msg = check_against_v6(rows)
        print(f"REPRODUCTION CHECK against v6's explore CSV: {'PASS' if ok else 'FAIL'} ({msg})\n")
        if not ok:
            print("Stopping before any result is printed. Fix the code; change nothing else.")
            print(f"Per-window results: {path}")
            sys.exit(1)

    report(rows, label, seeds, seconds, conditions)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
