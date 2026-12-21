"""Soul inheritance experiment, v3: forgetting, a fairer fear measure, a caution reflex.

Same chain-of-generations design as v2 (soul_generations.py), with the three
changes listed in PREDICTIONS_v3.md:

1. Forgetting: every zone memory fades toward neutral each tick, at one of four
   rates run side by side (FORGET_RATES). Souls stop fading at death.
2. Relative fear: a soul's memory of a spot minus its average memory of every
   other zone, so a well-travelled soul no longer looks fearful by default.
3. Flinch reflex: after a tick that hurt, a critter escapes to a random
   neighbouring zone with probability equal to its caution, whatever its memory
   says. The tendency_only condition (caution kept, memory wiped) tests it.

World, food, costs and learning rules are imported from v1 unchanged. Every
condition and forgetting rate in a seed shares the same worlds, genomes, start
zones, soul picks and random streams, so comparisons are paired by seed.

Run:
  python experiments/soul_forgetting.py             # explore seeds 0-49
  python experiments/soul_forgetting.py --confirm   # held-out seeds 1000-1099, once
"""

import argparse
import csv
import multiprocessing
import os
import random
import statistics
import time

from soul_inheritance import (BASE_COST, BASE_STEER, CAUTION_DECAY, CAUTION_GAIN,
                              CAUTION_STEER, COLD_EXTRA, FOOD_ENERGY, FOOD_MAX,
                              FOOD_REGROW, HOT_EXTRA, LEARN_RATE, MAX_ENERGY,
                              N_CRITTERS, N_ZONES, NEIGHBOURS, PAIN, START_ENERGY,
                              TOXIC_EXTRA, fresh_food, make_changed_world, make_world,
                              mean_ci)

GENERATIONS = 12
CHANGE_AT = 6
LIFE = 300
EARLY = 50
BLEND = 5
FORGET_RATES = [0.0, 0.001, 0.003, 0.01]
CONDITIONS = ["blank", "single", "many", "richest", "other_world", "tendency_only"]
EXPLORE_SEEDS = range(0, 50)
CONFIRM_SEEDS = range(1000, 1100)


class Critter:
    """As in v1, plus forgetting, the flinch reflex and visit counting.

    Memories are stored against a fading scale shared by the whole generation:
    the effective memory of zone z at tick t is mem[z] * keep**t. Every zone fades
    at the same rate, so comparing stored values ranks zones exactly as comparing
    effective values does, and recent experiences outweigh old ones.
    """
    __slots__ = ("zone", "energy", "wanderlust", "temp_tol", "mem", "caution", "alive",
                 "hurt", "in_toxic", "toxic_ticks", "entries", "old_spot_ticks", "end_scale")

    def __init__(self, zone, wanderlust, temp_tol, memory=None, caution=0.0):
        self.zone = zone
        self.energy = START_ENERGY
        self.wanderlust = wanderlust
        self.temp_tol = temp_tol
        self.mem = list(memory) if memory is not None else [0.0] * N_ZONES
        self.caution = caution
        self.alive = True
        self.hurt = False
        self.in_toxic = False
        self.toxic_ticks = 0
        self.entries = 0
        self.old_spot_ticks = 0
        self.end_scale = None

    def soul(self, scale):
        s = self.end_scale if self.end_scale is not None else scale
        return [v * s for v in self.mem], self.caution


def step(critters, types, food, rng, toxic, old_spot, scale):
    for z in range(N_ZONES):
        if types[z] == "fertile" and food[z] < FOOD_MAX and rng.random() < FOOD_REGROW:
            food[z] += 1

    order = list(range(len(critters)))
    rng.shuffle(order)
    for i in order:
        c = critters[i]
        if not c.alive:
            continue

        # Move: flinch if the last tick hurt, else steer by memory, wander or stay.
        if c.hurt and rng.random() < c.caution:
            c.zone = rng.choice(NEIGHBOURS[c.zone])
        elif rng.random() < BASE_STEER + CAUTION_STEER * c.caution:
            options = [c.zone] + NEIGHBOURS[c.zone]
            best = max(c.mem[z] for z in options)
            c.zone = rng.choice([z for z in options if c.mem[z] == best])
        elif rng.random() < c.wanderlust:
            c.zone = rng.choice(NEIGHBOURS[c.zone])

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

        delta = c.energy - before
        m = c.mem[c.zone] * scale
        m += LEARN_RATE * (delta - m)
        c.mem[c.zone] = m / scale
        c.hurt = delta < PAIN
        if c.hurt:
            c.caution += CAUTION_GAIN * (1 - c.caution)
        else:
            c.caution *= CAUTION_DECAY

        inside = c.zone in toxic
        if inside:
            c.toxic_ticks += 1
            if not c.in_toxic:
                c.entries += 1
        c.in_toxic = inside
        if old_spot is not None and c.zone in old_spot:
            c.old_spot_ticks += 1
        if c.energy <= 0:
            c.energy = 0.0
            c.alive = False
            c.end_scale = scale


def live(critters, types, toxic, old_spot, rng, keep):
    food = fresh_food(types)
    first_contact = [None] * len(critters)
    early = 0.0
    scale = 1.0
    for tick in range(LIFE):
        step(critters, types, food, rng, toxic, old_spot, scale)
        for k, c in enumerate(critters):
            if first_contact[k] is None and c.toxic_ticks > 0:
                first_contact[k] = tick
        if tick == EARLY - 1:
            early = statistics.mean(c.toxic_ticks for c in critters)
        scale *= keep
    total_ticks = sum(c.toxic_ticks for c in critters)
    total_entries = sum(c.entries for c in critters)
    stats = {
        "early_toxic": early,
        "toxic_ticks": total_ticks / len(critters),
        "entries": total_entries / len(critters),
        "ticks_per_visit": total_ticks / max(1, total_entries),
        "first_contact": statistics.mean(LIFE if f is None else f for f in first_contact),
        "survival": sum(c.alive for c in critters) / len(critters),
        "old_spot_ticks": statistics.mean(c.old_spot_ticks for c in critters) if old_spot else 0.0,
    }
    return stats, [c.soul(scale) for c in critters]


# --- souls -------------------------------------------------------------------

def blend(souls):
    memory = [sum(s[0][z] for s in souls) / len(souls) for z in range(N_ZONES)]
    return memory, sum(s[1] for s in souls) / len(souls)


def experience(soul):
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
    if condition == "tendency_only":
        return None, pool[one][1]
    raise ValueError(condition)


def relative_fear(pool, zones):
    """Memory of the spot minus the average memory of all other zones (negative = feared)."""
    outside = [z for z in range(N_ZONES) if z not in zones]
    return statistics.mean(
        statistics.mean(m[z] for z in zones) - statistics.mean(m[z] for z in outside)
        for m, _ in pool)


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

    rows = []
    for forget in FORGET_RATES:
        keep = 1.0 - forget

        donor_pools, pool = [], None
        for gen in range(GENERATIONS):
            base, picks = newborns(gen, 1)
            pop = [Critter(z, w, t, *newborn_soul("single", i, pool, None, picks))
                   for i, (z, w, t) in enumerate(base)]
            _, pool = live(pop, types_b, toxic_b, None,
                           random.Random(seed * 31 + gen + 900_000), keep)
            donor_pools.append(pool)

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
                stats, pool = live(pop, types, toxic, old_spot,
                                   random.Random(seed * 7_919 + gen), keep)
                rows.append({
                    "seed": seed, "forget": forget, "condition": condition,
                    "generation": gen, "world": "changed" if changed else "original",
                    **stats,
                    "fear_old_spot": relative_fear(pool, toxic_a),
                    "fear_current_toxic": relative_fear(pool, toxic),
                })
    return rows


# --- reporting ---------------------------------------------------------------

def values(rows, forget, condition, gen, metric):
    return {r["seed"]: r[metric] for r in rows
            if r["forget"] == forget and r["condition"] == condition and r["generation"] == gen}


def averaged(rows, forget, condition, gens, metric):
    per_gen = [values(rows, forget, condition, g, metric) for g in gens]
    return {s: statistics.mean(v[s] for v in per_gen) for s in per_gen[0]}


def combine(a, b, fn):
    return {s: fn(a[s], b[s]) for s in a}


def summary(per_seed):
    return mean_ci(list(per_seed.values()))


def grid(title, cell):
    print(title)
    print(f"{'condition':<15}" + "".join(f"{'forget ' + str(f):>18}" for f in FORGET_RATES))
    for cond in CONDITIONS:
        print(f"{cond:<15}" + "".join(f"{cell(cond, f):>18}" for f in FORGET_RATES))
    print()


def report(rows, phase, seeds, seconds):
    pre, post = range(1, CHANGE_AT), range(CHANGE_AT + 1, GENERATIONS)
    last = GENERATIONS - 1

    def mean_of(per_seed):
        return statistics.mean(per_seed.values())

    print(f"Soul inheritance v3, {phase}: seeds {seeds[0]}-{seeds[-1]} ({len(seeds)}), "
          f"{GENERATIONS} generations of {LIFE} ticks, world changes at generation {CHANGE_AT}, "
          f"forgetting rates {FORGET_RATES} ({seconds:.0f}s)\n")

    grid("Head start: early toxic exposure (ticks in the first 50), average of generations 1-5",
         lambda c, f: f"{mean_of(averaged(rows, f, c, pre, 'early_toxic')):.2f}")
    grid("Flinch reflex: ticks per toxic visit, average of generations 1-5",
         lambda c, f: f"{mean_of(averaged(rows, f, c, pre, 'ticks_per_visit')):.2f}")
    grid("Relative fear of the original toxic spot, generation 1 -> 5 (world unchanged; negative = feared)",
         lambda c, f: f"{mean_of(values(rows, f, c, 1, 'fear_old_spot')):+.2f} -> "
                      f"{mean_of(values(rows, f, c, CHANGE_AT - 1, 'fear_old_spot')):+.2f}")
    grid(f"Relative fear of the old spot at generation {last}, {last - CHANGE_AT + 1} lives after it became safe",
         lambda c, f: f"{mean_of(values(rows, f, c, last, 'fear_old_spot')):+.2f}")
    grid(f"Behaviour: ticks per critter on the old toxic spot (now fertile), generations {CHANGE_AT + 1}-{last}"
         " (lower = avoided)",
         lambda c, f: f"{mean_of(averaged(rows, f, c, post, 'old_spot_ticks')):.2f}")
    grid(f"Survival %, before the change (generations 1-5) / after it (generations {CHANGE_AT + 1}-{last})",
         lambda c, f: f"{100 * mean_of(averaged(rows, f, c, pre, 'survival')):.1f} / "
                      f"{100 * mean_of(averaged(rows, f, c, post, 'survival')):.1f}")

    print("PREDICTIONS (from PREDICTIONS_v3.md; paired by seed, +/- 95% CI)")
    results = []

    def check(pid, label, per_seed, passed):
        d, ci = summary(per_seed)
        ok = passed(d, ci)
        results.append(ok)
        print(f"  {pid} {label}: {d:+.3f} +/-{ci:.3f} -> {'PASS' if ok else 'FAIL'}")

    def early(f, c):
        return averaged(rows, f, c, pre, "early_toxic")

    check("P1", "head start at forget 0.001 (single - blank, early toxic)",
          combine(early(0.001, "single"), early(0.001, "blank"), lambda a, b: a - b),
          lambda d, ci: d + ci < 0)
    gap_heavy = combine(early(0.01, "single"), early(0.01, "blank"), lambda a, b: a - b)
    gap_none = combine(early(0.0, "single"), early(0.0, "blank"), lambda a, b: a - b)
    check("P2", "heavy forgetting shrinks it (gap at 0.01 - gap at 0)",
          combine(gap_heavy, gap_none, lambda a, b: a - b), lambda d, ci: d - ci > 0)
    check("P3", "no compounding at 0.003 (many fear, gen 5 - gen 1)",
          combine(values(rows, 0.003, "many", CHANGE_AT - 1, "fear_old_spot"),
                  values(rows, 0.003, "many", 1, "fear_old_spot"), lambda a, b: a - b),
          lambda d, ci: not (d + ci < 0))
    check("P4", f"old fear fades faster (many fear at gen {last}, forget 0.003 - forget 0)",
          combine(values(rows, 0.003, "many", last, "fear_old_spot"),
                  values(rows, 0.0, "many", last, "fear_old_spot"), lambda a, b: a - b),
          lambda d, ci: d - ci > 0)
    check("P5", f"richest fear fades at 0.003 (gen {last} - half of gen 5)",
          combine(values(rows, 0.003, "richest", last, "fear_old_spot"),
                  values(rows, 0.003, "richest", CHANGE_AT - 1, "fear_old_spot"),
                  lambda a, b: a - 0.5 * b),
          lambda d, ci: d - ci > 0)
    check("P6", "flinch reflex (tendency_only - blank, ticks per visit, forget 0)",
          combine(averaged(rows, 0.0, "tendency_only", pre, "ticks_per_visit"),
                  averaged(rows, 0.0, "blank", pre, "ticks_per_visit"), lambda a, b: a - b),
          lambda d, ci: d + ci < 0)
    check("P7", f"no false fear (other_world fear of old spot at gen {last}, forget 0)",
          values(rows, 0.0, "other_world", last, "fear_old_spot"),
          lambda d, ci: not (d + ci < 0))
    check("P8", f"v2 result holds (many - blank, fear of old spot at gen {last}, forget 0)",
          combine(values(rows, 0.0, "many", last, "fear_old_spot"),
                  values(rows, 0.0, "blank", last, "fear_old_spot"), lambda a, b: a - b),
          lambda d, ci: d + ci < 0)
    print(f"\n  {sum(results)} of {len(results)} predictions passed.")

    print("\nEXPLORATORY, not scored (added after the explore run; see PREDICTIONS_v3.md)")
    for cond in ("many", "richest"):
        for f in (0.0, 0.001):
            d, ci = summary(combine(averaged(rows, f, cond, post, "old_spot_ticks"),
                                    averaged(rows, f, "blank", post, "old_spot_ticks"),
                                    lambda a, b: a - b))
            print(f"  Behaviour, {cond} - blank, ticks on the old spot (gens {CHANGE_AT + 1}-{last}), "
                  f"forget {f}: {d:+.2f} +/-{ci:.2f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v3: forgetting")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 1000-1099 (do this once)")
    parser.add_argument("--seeds", type=int, default=None,
                        help="use only the first N seeds of the chosen set (quick check)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results"))
    args = parser.parse_args()

    seeds = list(CONFIRM_SEEDS if args.confirm else EXPLORE_SEEDS)
    if args.seeds:
        seeds = seeds[:args.seeds]
    phase = "CONFIRM (held-out)" if args.confirm else "EXPLORE"

    start = time.time()
    rows = []
    with multiprocessing.Pool(min(args.workers, len(seeds))) as workers:
        for seed_rows in workers.imap(run_seed, seeds):
            rows.extend(seed_rows)
    report(rows, phase, seeds, time.time() - start)

    os.makedirs(args.out, exist_ok=True)
    tag = "confirm" if args.confirm else "explore"
    path = os.path.join(args.out, f"soul_forgetting_{tag}_{int(time.time())}.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-seed results: {path}")


if __name__ == "__main__":
    main()
