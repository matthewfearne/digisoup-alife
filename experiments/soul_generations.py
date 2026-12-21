"""Soul inheritance experiment, v2: reincarnation across generations.

Builds on v1 (soul_inheritance.py) and reuses its world, critters and learning
rules unchanged.

Each condition is a chain of generations. Generation 0 is born blank and learns
for one life. Every later generation is a fresh population (new genomes, never
trained) seeded from the previous generation's souls; it lives one life and
passes its own souls on. From generation CHANGE_AT on, the world changes: the
toxic area moves and its old spot becomes fertile.

Conditions:
  blank        never inherits (control)
  single       each newborn takes one soul from the previous generation
  many         each newborn takes the average of 5 souls
  richest      each newborn takes the most experienced of 5 souls
  other_world  each newborn takes a soul from a parallel chain raised in a
               different world: a real soul with irrelevant content (control)

Every condition in a seed gets the same worlds, genomes, start zones, soul picks
and random streams, so comparisons are paired by seed. Generation 0 is identical
across conditions.

Predictions are in PREDICTIONS.md, written before the first run. Seeds 0-49 are
for exploring; seeds 1000-1099 are held out and run once with --confirm.

Run:
  python experiments/soul_generations.py             # explore seeds 0-49
  python experiments/soul_generations.py --confirm   # held-out seeds 1000-1099
"""

import argparse
import csv
import os
import random
import statistics
import time

from soul_inheritance import (Critter, N_CRITTERS, N_ZONES, fresh_food,
                              make_changed_world, make_world, mean_ci, step)

GENERATIONS = 12
CHANGE_AT = 6
LIFE = 300
EARLY = 50
BLEND = 5
CONDITIONS = ["blank", "single", "many", "richest", "other_world"]
EXPLORE_SEEDS = range(0, 50)
CONFIRM_SEEDS = range(1000, 1100)


# --- souls -------------------------------------------------------------------

def soul_of(critter):
    return list(critter.memory), critter.caution


def blend(souls):
    memory = [sum(s[0][z] for s in souls) / len(souls) for z in range(N_ZONES)]
    return memory, sum(s[1] for s in souls) / len(souls)


def experience(soul):
    """How much a soul has learned: the total size of its zone memories."""
    return sum(abs(v) for v in soul[0])


def newborn_soul(condition, i, pool, donor_pool, picks):
    one, five = picks[i]
    if condition == "blank" or pool is None:
        return None, 0.0
    if condition == "single":
        return pool[one]
    if condition == "many":
        return blend([pool[j] for j in five])
    if condition == "richest":
        return max((pool[j] for j in five), key=experience)
    if condition == "other_world":
        return donor_pool[one]
    raise ValueError(condition)


def zone_memory(pool, zones):
    """The pool's average memory of a set of zones (negative = remembered as bad)."""
    return statistics.mean(statistics.mean(s[0][z] for z in zones) for s in pool)


# --- one life ----------------------------------------------------------------

def live(critters, types, toxic, old_spot, rng):
    food = fresh_food(types)
    first_contact = [None] * len(critters)
    early = 0.0
    for tick in range(LIFE):
        step(critters, types, food, rng, toxic, old_spot)
        for k, c in enumerate(critters):
            if first_contact[k] is None and c.toxic_ticks > 0:
                first_contact[k] = tick
        if tick == EARLY - 1:
            early = statistics.mean(c.toxic_ticks for c in critters)
    return {
        "early_toxic": early,
        "toxic_ticks": statistics.mean(c.toxic_ticks for c in critters),
        "first_contact": statistics.mean(LIFE if f is None else f for f in first_contact),
        "survival": sum(c.alive for c in critters) / len(critters),
        "old_spot_ticks": statistics.mean(c.old_spot_ticks for c in critters) if old_spot else 0.0,
    }


# --- one seed ----------------------------------------------------------------

def run_seed(seed):
    types_a, toxic_a = make_world(random.Random(seed))
    types_c, toxic_c = make_changed_world(types_a, toxic_a, random.Random(seed * 101 + 3))
    types_b, toxic_b = make_world(random.Random(seed + 500_000))  # the other world

    def newborns(gen, stream):
        r = random.Random(seed * 1_000_003 + gen * 7_919 + stream)
        base = [(r.randrange(N_ZONES), r.random(), r.random()) for _ in range(N_CRITTERS)]
        picks = [(r.randrange(N_CRITTERS), r.sample(range(N_CRITTERS), BLEND))
                 for _ in range(N_CRITTERS)]
        return base, picks

    # Donor chain for other_world: single-soul inheritance in world B.
    donor_pools, pool = [], None
    for gen in range(GENERATIONS):
        base, picks = newborns(gen, 1)
        pop = [Critter(z, w, t, *newborn_soul("single", i, pool, None, picks))
               for i, (z, w, t) in enumerate(base)]
        live(pop, types_b, toxic_b, None, random.Random(seed * 31 + gen + 900_000))
        pool = [soul_of(c) for c in pop]
        donor_pools.append(pool)

    rows = []
    for condition in CONDITIONS:
        pool = None
        for gen in range(GENERATIONS):
            changed = gen >= CHANGE_AT
            types, toxic = (types_c, toxic_c) if changed else (types_a, toxic_a)
            old_spot = toxic_a if changed else None
            base, picks = newborns(gen, 0)
            donor = donor_pools[gen - 1] if gen > 0 else None
            pop = [Critter(z, w, t, *newborn_soul(condition, i, pool, donor, picks))
                   for i, (z, w, t) in enumerate(base)]
            stats = live(pop, types, toxic, old_spot, random.Random(seed * 7_919 + gen))
            pool = [soul_of(c) for c in pop]
            rows.append({
                "seed": seed,
                "condition": condition,
                "generation": gen,
                "world": "changed" if changed else "original",
                **stats,
                "danger_memory": zone_memory(pool, toxic),
                "old_spot_memory": zone_memory(pool, toxic_a),
            })
    return rows


# --- reporting ---------------------------------------------------------------

def values(rows, condition, gen, metric):
    return {r["seed"]: r[metric] for r in rows
            if r["condition"] == condition and r["generation"] == gen}


def paired(a, b):
    return mean_ci([a[s] - b[s] for s in sorted(a)])


def averaged(rows, condition, gens, metric):
    per_gen = [values(rows, condition, g, metric) for g in gens]
    return {s: statistics.mean(v[s] for v in per_gen) for s in per_gen[0]}


def table(rows, metric, title, fmt, scale=1.0):
    print(title)
    print(f"{'gen':>3}  {'world':<9}" + "".join(f"{c:>13}" for c in CONDITIONS))
    for gen in range(GENERATIONS):
        world = "changed" if gen >= CHANGE_AT else "original"
        cells = [format(statistics.mean(v * scale for v in values(rows, c, gen, metric).values()), fmt)
                 for c in CONDITIONS]
        print(f"{gen:>3}  {world:<9}" + "".join(f"{x:>13}" for x in cells))
    print()


def check(label, d, ci, passed):
    print(f"  {label}: {d:+.3f} +/-{ci:.3f} -> {'PASS' if passed else 'FAIL'}")
    return passed


def predictions(rows):
    pre = range(1, CHANGE_AT)
    last = GENERATIONS - 1
    print("PREDICTIONS (from PREDICTIONS.md; paired by seed, +/- 95% CI)")
    results = {}

    passes = 0
    for cond in ("single", "many"):
        for g in pre:
            d, ci = paired(values(rows, cond, g, "early_toxic"), values(rows, "blank", g, "early_toxic"))
            passes += d + ci < 0
    total = 2 * len(pre)
    print(f"  P1 head start: single and many clearly below blank in "
          f"{passes} of {total} generation checks -> {'PASS' if passes == total else 'FAIL'}")
    results["P1"] = passes == total

    d, ci = paired(averaged(rows, "single", pre, "early_toxic"),
                   averaged(rows, "other_world", pre, "early_toxic"))
    results["P2"] = check("P2 real soul beats other-world soul (single - other_world, early toxic, gens 1-5)",
                          d, ci, d + ci < 0)

    d, ci = paired(values(rows, "many", CHANGE_AT - 1, "danger_memory"),
                   values(rows, "many", 1, "danger_memory"))
    results["P3"] = check(f"P3 knowledge holds (many danger memory, gen {CHANGE_AT - 1} - gen 1)",
                          d, ci, not (d - ci > 0))

    d, ci = paired(values(rows, "many", last, "old_spot_memory"),
                   values(rows, "blank", last, "old_spot_memory"))
    results["P4"] = check(f"P4 fear outlives danger (many - blank, old-spot memory, gen {last})",
                          d, ci, d + ci < 0)

    d, ci = paired(values(rows, "single", CHANGE_AT + 1, "early_toxic"),
                   values(rows, "blank", CHANGE_AT + 1, "early_toxic"))
    results["P5"] = check(f"P5 fast relearning (single - blank, early toxic, gen {CHANGE_AT + 1})",
                          d, ci, d + ci < 0)

    d, ci = paired(averaged(rows, "richest", range(1, GENERATIONS), "early_toxic"),
                   averaged(rows, "many", range(1, GENERATIONS), "early_toxic"))
    print(f"  Exploratory, richest - many (early toxic, gens 1-{last}): {d:+.3f} +/-{ci:.3f}")
    print(f"\n  {sum(results.values())} of {len(results)} predictions passed.")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v2: generations")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 1000-1099 (do this once)")
    parser.add_argument("--seeds", type=int, default=None,
                        help="use only the first N seeds of the chosen set (quick check)")
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    args = parser.parse_args()

    seeds = list(CONFIRM_SEEDS if args.confirm else EXPLORE_SEEDS)
    if args.seeds:
        seeds = seeds[:args.seeds]
    phase = "CONFIRM (held-out)" if args.confirm else "EXPLORE"

    start = time.time()
    rows = []
    for seed in seeds:
        rows.extend(run_seed(seed))

    print(f"Soul inheritance v2, {phase}: seeds {seeds[0]}-{seeds[-1]} ({len(seeds)}), "
          f"{GENERATIONS} generations of {LIFE} ticks, world changes at generation {CHANGE_AT} "
          f"({time.time() - start:.0f}s)\n")
    table(rows, "early_toxic", "Early toxic exposure (ticks in the toxic area in the first 50 ticks of life)", ".2f")
    table(rows, "survival", "Survival at end of life (%)", ".1f", 100)
    table(rows, "old_spot_memory",
          "Memory of the ORIGINAL toxic spot passed on (negative = feared; it becomes safe at generation "
          f"{CHANGE_AT})", "+.2f")
    predictions(rows)

    os.makedirs(args.out, exist_ok=True)
    tag = "confirm" if args.confirm else "explore"
    path = os.path.join(args.out, f"soul_generations_{tag}_{int(time.time())}.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-seed results: {path}")


if __name__ == "__main__":
    main()
