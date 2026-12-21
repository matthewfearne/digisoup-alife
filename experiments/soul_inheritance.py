"""Soul inheritance experiment, v1.

A minimal standalone sim in the DigiSoup-ALife style (zones, energy, food, a small
genome), built to test one question:

    Can a pattern learned during one life (a "soul") carry tendencies into a new,
    unrelated life, and does it matter whether memories or tendencies are passed on?

World: an 8x8 grid of zones (hot / cold / fertile, as in DigiSoup-ALife) plus a
2x2 toxic area. Critters have a small genome (wanderlust, temp_tol), pay energy every
tick, eat in fertile zones, and die at zero energy. Predation, sharing and
reproduction are switched off in v1 so the soul is the only thing that differs.

Soul = what a critter learns while alive; the genome never sets it:
  memory   a value for every zone, learned from the energy gained or lost there
  caution  a general tendency that rises with pain; it makes the critter lean
           harder on its memory (and so flee known danger faster)

Protocol, per seed:
  1. Parent phase: critters live and learn in a world with a toxic area. At the
     end, every parent's soul goes into a pool (dead parents keep the soul they
     had at death).
  2. Test phase: a fresh population (new genomes, never trained) is seeded from
     the pool in different ways and lives either in the same world or in a
     changed world, where the toxic area has moved and its old spot is now fertile.

Groups:
  blank          no soul (control)
  single         one parent's soul
  many           the average of 5 parents' souls
  scrambled      one parent's soul with its zone values shuffled; separates the
                 effect of the actual pattern from simply not starting blank
  tendency_only  caution kept, memory wiped: inheritance without recollection
  memory_only    memory kept, caution reset

Every group in a seed gets the same world, genomes, start zones, parent picks and
random stream, so the comparisons are paired.

Run:
  python experiments/soul_inheritance.py             # 100 seeds, about 20 seconds
  python experiments/soul_inheritance.py --seeds 5   # quick check
"""

import argparse
import csv
import math
import os
import random
import statistics
import time

GRID = 8
N_ZONES = GRID * GRID
N_CRITTERS = 40
PARENT_TICKS = 300
TEST_TICKS = 200
POOL_BLEND = 5

START_ENERGY = 100.0
MAX_ENERGY = 200.0
BASE_COST = 1.0
HOT_EXTRA = 1.0       # scaled by (1 - temp_tol), like DigiSoup-ALife hot zones
COLD_EXTRA = 0.5      # scaled by (1 - temp_tol)
TOXIC_EXTRA = 6.0
TOXIC_SIZE = 2        # the toxic area is a 2x2 block of zones
FOOD_ENERGY = 4.0
FOOD_MAX = 5
FOOD_REGROW = 0.3     # chance per tick that a fertile zone grows one food unit

LEARN_RATE = 0.2
PAIN = -3.0           # an energy change below this per tick counts as pain
CAUTION_GAIN = 0.1
CAUTION_DECAY = 0.998
BASE_STEER = 0.3      # chance per tick of steering by memory, at zero caution
CAUTION_STEER = 0.6   # extra steering chance at full caution

GROUPS = ["blank", "single", "many", "scrambled", "tendency_only", "memory_only"]
WORLDS = ["same", "changed"]


def _neighbours(z):
    r, c = divmod(z, GRID)
    out = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < GRID and 0 <= cc < GRID:
            out.append(rr * GRID + cc)
    return out


NEIGHBOURS = [_neighbours(z) for z in range(N_ZONES)]


class Critter:
    __slots__ = ("zone", "energy", "wanderlust", "temp_tol", "memory", "caution",
                 "alive", "toxic_ticks", "old_spot_ticks")

    def __init__(self, zone, wanderlust, temp_tol, memory=None, caution=0.0):
        self.zone = zone
        self.energy = START_ENERGY
        self.wanderlust = wanderlust
        self.temp_tol = temp_tol
        self.memory = list(memory) if memory is not None else [0.0] * N_ZONES
        self.caution = caution
        self.alive = True
        self.toxic_ticks = 0
        self.old_spot_ticks = 0


def _block(r, c):
    """A TOXIC_SIZE x TOXIC_SIZE block of zones with its top-left corner at (r, c)."""
    return frozenset((r + dr) * GRID + (c + dc)
                     for dr in range(TOXIC_SIZE) for dc in range(TOXIC_SIZE))


def _all_blocks():
    span = range(GRID - TOXIC_SIZE + 1)
    return [_block(r, c) for r in span for c in span]


def make_world(rng):
    types = [rng.choices(["fertile", "hot", "cold"], weights=[0.4, 0.3, 0.3])[0]
             for _ in range(N_ZONES)]
    toxic = rng.choice(_all_blocks())
    for z in toxic:
        types[z] = "toxic"
    return types, toxic


def make_changed_world(types, toxic, rng):
    new = list(types)
    for z in toxic:
        new[z] = "fertile"  # the old danger spot becomes a good feeding ground
    new_toxic = rng.choice([b for b in _all_blocks() if not (b & toxic)])
    for z in new_toxic:
        new[z] = "toxic"
    return new, new_toxic


def fresh_food(types):
    return [FOOD_MAX if t == "fertile" else 0 for t in types]


def step(critters, types, food, rng, toxic, old_spot):
    for z in range(N_ZONES):
        if types[z] == "fertile" and food[z] < FOOD_MAX and rng.random() < FOOD_REGROW:
            food[z] += 1

    order = list(range(len(critters)))
    rng.shuffle(order)
    for i in order:
        c = critters[i]
        if not c.alive:
            continue

        # Move: steer by memory, or wander, or stay.
        if rng.random() < BASE_STEER + CAUTION_STEER * c.caution:
            options = [c.zone] + NEIGHBOURS[c.zone]
            best = max(c.memory[z] for z in options)
            c.zone = rng.choice([z for z in options if c.memory[z] == best])
        elif rng.random() < c.wanderlust:
            c.zone = rng.choice(NEIGHBOURS[c.zone])

        # Pay for the zone, then eat.
        before = c.energy
        kind = types[c.zone]
        cost = BASE_COST
        if kind == "hot":
            cost += HOT_EXTRA * (1 - c.temp_tol)
        elif kind == "cold":
            cost += COLD_EXTRA * (1 - c.temp_tol)
        elif kind == "toxic":
            cost += TOXIC_EXTRA
        c.energy -= cost
        if kind == "fertile" and food[c.zone] > 0:
            food[c.zone] -= 1
            c.energy = min(MAX_ENERGY, c.energy + FOOD_ENERGY)

        # Learn: memory of this zone, and caution from pain.
        delta = c.energy - before
        c.memory[c.zone] += LEARN_RATE * (delta - c.memory[c.zone])
        if delta < PAIN:
            c.caution += CAUTION_GAIN * (1 - c.caution)
        else:
            c.caution *= CAUTION_DECAY

        if c.zone in toxic:
            c.toxic_ticks += 1
        if old_spot is not None and c.zone in old_spot:
            c.old_spot_ticks += 1
        if c.energy <= 0:
            c.energy = 0.0
            c.alive = False


def seeded_soul(group, i, pool, picks, blends, perms):
    if group == "blank":
        return None, 0.0
    if group == "many":
        souls = [pool[j] for j in blends[i]]
        memory = [sum(s[0][z] for s in souls) / len(souls) for z in range(N_ZONES)]
        return memory, sum(s[1] for s in souls) / len(souls)
    memory, caution = pool[picks[i]]
    if group == "single":
        return memory, caution
    if group == "scrambled":
        return [memory[k] for k in perms[i]], caution
    if group == "tendency_only":
        return None, caution
    if group == "memory_only":
        return memory, 0.0
    raise ValueError(group)


def run_seed(seed):
    rng = random.Random(seed)
    types, toxic = make_world(rng)

    # 1. Parent phase: live, learn, retire into the soul pool.
    parents = [Critter(rng.randrange(N_ZONES), rng.random(), rng.random())
               for _ in range(N_CRITTERS)]
    food = fresh_food(types)
    for _ in range(PARENT_TICKS):
        step(parents, types, food, rng, toxic, None)
    pool = [(list(p.memory), p.caution) for p in parents]
    parent_info = {
        "met_toxic": sum(1 for p in parents if any(p.memory[z] != 0.0 for z in toxic)) / N_CRITTERS,
        "pool_caution": statistics.mean(p.caution for p in parents),
        "parent_survival": sum(p.alive for p in parents) / N_CRITTERS,
    }

    # 2. Test phase: a fresh population, seeded from the pool per group.
    changed_types, changed_toxic = make_changed_world(types, toxic, random.Random(seed * 101 + 3))
    worlds = {"same": (types, toxic, None), "changed": (changed_types, changed_toxic, toxic)}

    pop_rng = random.Random(seed * 1_000_003 + 1)
    base = [(pop_rng.randrange(N_ZONES), pop_rng.random(), pop_rng.random())
            for _ in range(N_CRITTERS)]
    picks = [pop_rng.randrange(len(pool)) for _ in range(N_CRITTERS)]
    blends = [pop_rng.sample(range(len(pool)), POOL_BLEND) for _ in range(N_CRITTERS)]
    perms = [pop_rng.sample(range(N_ZONES), N_ZONES) for _ in range(N_CRITTERS)]

    rows = []
    for world_index, world in enumerate(WORLDS):
        w_types, w_toxic, old_spot = worlds[world]
        for group in GROUPS:
            pop = []
            for i, (zone, wanderlust, temp_tol) in enumerate(base):
                memory, caution = seeded_soul(group, i, pool, picks, blends, perms)
                pop.append(Critter(zone, wanderlust, temp_tol, memory, caution))
            test_rng = random.Random(seed * 7919 + world_index)
            food = fresh_food(w_types)
            for _ in range(TEST_TICKS):
                step(pop, w_types, food, test_rng, w_toxic, old_spot)
            rows.append({
                "seed": seed,
                "world": world,
                "group": group,
                "toxic_ticks": statistics.mean(c.toxic_ticks for c in pop),
                "old_spot_ticks": statistics.mean(c.old_spot_ticks for c in pop) if old_spot is not None else "",
                "survival": sum(c.alive for c in pop) / N_CRITTERS,
                "final_energy": statistics.mean(c.energy for c in pop),
            })
    return rows, parent_info


def mean_ci(values):
    m = statistics.mean(values)
    if len(values) < 2:
        return m, 0.0
    return m, 1.96 * statistics.stdev(values) / math.sqrt(len(values))


def _value(row, metric):
    return row[metric] * 100 if metric == "survival" else row[metric]


def paired(rows, world, group_a, group_b, metric):
    """Mean and 95% CI of (group_a - group_b) on one metric, paired by seed."""
    a = {r["seed"]: _value(r, metric) for r in rows if r["world"] == world and r["group"] == group_a}
    b = {r["seed"]: _value(r, metric) for r in rows if r["world"] == world and r["group"] == group_b}
    return mean_ci([a[s] - b[s] for s in sorted(a)])


def _cell(rows, world, group, metric, decimals):
    mean = statistics.mean(_value(r, metric) for r in rows
                           if r["world"] == world and r["group"] == group)
    if group == "blank":
        return f"{mean:.{decimals}f}".ljust(24)
    d, ci = paired(rows, world, group, "blank", metric)
    mark = "*" if abs(d) > ci else " "
    return f"{mean:.{decimals}f} ({d:+.{decimals}f} +/-{ci:.{decimals}f}){mark}".ljust(24)


def report(rows, infos, seconds):
    print(f"Soul inheritance v1: {len(infos)} seeds, {N_CRITTERS} critters, "
          f"{PARENT_TICKS} parent ticks, {TEST_TICKS} test ticks ({seconds:.1f}s)\n")
    print("Parents: {:.0%} met the toxic area, {:.0%} survived, mean caution {:.2f}\n".format(
        statistics.mean(i["met_toxic"] for i in infos),
        statistics.mean(i["parent_survival"] for i in infos),
        statistics.mean(i["pool_caution"] for i in infos)))
    print("Each cell: mean (difference from blank, paired by seed, +/- 95% CI).")
    print("* = the difference from blank is clear of zero at 95%.\n")

    metrics = [("toxic_ticks", "toxic ticks", 2), ("survival", "survival %", 1),
               ("final_energy", "final energy", 1)]
    for world in WORLDS:
        cols = metrics + ([("old_spot_ticks", "old-spot ticks", 2)] if world == "changed" else [])
        print("SAME WORLD (toxic area where the parents met it)" if world == "same" else
              "CHANGED WORLD (toxic area moved; its old spot is now fertile)")
        print(f"{'group':<14}" + "".join(f"{label:<24}" for _, label, _ in cols))
        for group in GROUPS:
            print(f"{group:<14}" + "".join(_cell(rows, world, group, m, d) for m, _, d in cols))
        print()

    print("KEY COMPARISONS (paired by seed, +/- 95% CI)")
    checks = [
        ("same", "single", "scrambled", "toxic_ticks",
         "Does the actual pattern matter? single vs scrambled, toxic ticks"),
        ("same", "many", "scrambled", "toxic_ticks",
         "Does a blend of many souls carry it? many vs scrambled, toxic ticks"),
        ("same", "tendency_only", "blank", "toxic_ticks",
         "Tendency without memory: tendency_only vs blank, toxic ticks"),
        ("changed", "single", "scrambled", "old_spot_ticks",
         "Inherited fear of a now-safe spot: single vs scrambled, old-spot ticks"),
        ("changed", "many", "scrambled", "old_spot_ticks",
         "Inherited fear of a now-safe spot: many vs scrambled, old-spot ticks"),
    ]
    for world, a, b, metric, label in checks:
        d, ci = paired(rows, world, a, b, metric)
        verdict = "clear" if abs(d) > ci else "not clear of zero"
        print(f"  {label}: {d:+.2f} +/-{ci:.2f} ({verdict})")
    print("\nticks = average ticks each critter spent in that area over the test.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    args = parser.parse_args()

    start = time.time()
    rows, infos = [], []
    for seed in range(args.seeds):
        seed_rows, info = run_seed(seed)
        rows.extend(seed_rows)
        infos.append(info)
    report(rows, infos, time.time() - start)

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"soul_inheritance_{int(time.time())}.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-seed results: {path}")


if __name__ == "__main__":
    main()
