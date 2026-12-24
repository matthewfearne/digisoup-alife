"""Soul inheritance experiment, v11: what carries the individual - soul, memory or the live moment?

Builds on v5 (soul_harsh.py): the harsh world with dead_100 souls, extended by subclassing,
with src/ and earlier scripts unchanged. Design and predictions are in PREDICTIONS_v11.md,
written before this script existed.

Each critter's mind has three separable layers:
  soul (S)        v5's soul: a slow-learned value per zone, plus caution
  memory (M)      a log of its last EPI_KEEP big events (zone, tick, gain); events in a zone
                  pull steering toward it (meals) or away (pain), fading with age
  live state (L)  its current focus (target zone, ticks left) and this tick's hurt flag
The body (genome, energy, age, type, histories) is separate from all three.

The replacement test: at each ASSAY_TICK, a few living critters are picked as targets. For
each, the world is deep-copied for every run (the base run is never touched), the target's
mind is replaced by a copy keeping some layers, and the copy runs ASSAY_LEN ticks. Its path is
compared with the original's (the reference run, chance stream A). Every condition runs with
chance stream B, so S+M+L in its own body is the original carrying on with fresh chance (the
ceiling) and an empty mind in its own body is the floor.

Run:
  python experiments/soul_identity.py                 # explore seeds 0-29
  python experiments/soul_identity.py --confirm       # held-out seeds 7000-7059, once
"""

import argparse
import copy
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
from soul_harsh import (N_ZONES, PAIN, ZONE_NEIGHBOURS, zone_centre, zone_of)  # noqa: E402
from src.critter import HEIGHT, WIDTH  # noqa: E402

TOTAL_TICKS = v5.TOTAL_TICKS
CONDITION = "dead_100"                     # how the population inherits souls, as v5

# --- v11: memory and live state as working parts of every mind ------------------------
EPI_WEIGHT = 0.05      # pull of a remembered event, per unit of gain
EPI_TAU = 100.0        # ticks for a memory's pull to fall to 1/e
EPI_KEEP = 20          # events kept
BIG_EVENT = 2.0        # a tick with gain > +2 (meal) or < -2 (pain) is logged
FOCUS_TICKS = 20       # a steering decision holds for at most this many ticks

# --- v11: the replacement test ----------------------------------------------------------
ASSAY_TICKS = (1000, 1250, 2000, 2500)
ASSAY_LEN = 200
TARGETS = 5
MIN_AGE = 100
EARLY = 20             # ticks 1-20 early, 21-200 late
BUCKET = 10            # D over time is kept in buckets of 10 ticks

LAYER_SETS = ["none", "S", "M", "L", "S+M", "S+L", "M+L", "S+M+L"]
BODIES = ["own", "swap"]
BORROWED = ["S_other", "S_avg"]            # own body, borrowed soul, no memory, no live state
RUNS = [(k, b) for b in BODIES for k in LAYER_SETS] + [(k, "own") for k in BORROWED]

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(7000, 7060)
V5_EXPLORE_CSV = os.path.join(HERE, "results", "soul_harsh_explore_1797849578.csv")

_HarshCritter = v5.HarshCritter


class Critter11(_HarshCritter):
    """v5's HarshCritter with episodic memory and a focus. With memory weight 0 and focus
    off it makes the same random draws in the same order as v5, so runs match v5 exactly."""

    def __init__(self, x, y, genome, world, memory=None, caution=0.0):
        super().__init__(x, y, genome, world, memory, caution)
        self.episodes = []          # memory: (zone, tick, gain), newest last
        self.focus_target = None    # live state: the zone it is heading for
        self.focus_ticks = 0        # live state: ticks of focus left

    # --- the three layers, lifted out and put back ---
    def get_soul(self):
        return list(self.mem), self.caution          # stored against the world's scale

    def set_soul(self, soul):
        self.mem, self.caution = list(soul[0]), soul[1]

    def get_memory(self):
        return list(self.episodes)

    def set_memory(self, episodes):
        self.episodes = list(episodes)

    def get_live(self):
        return self.focus_target, self.focus_ticks, self.hurt

    def set_live(self, live):
        self.focus_target, self.focus_ticks, self.hurt = live

    # --- steering ---
    def _pull(self, options):
        """Memory's pull on each option, or None if no remembered event touches them."""
        w = self.world
        if w.epi_weight == 0 or not self.episodes:
            return None
        opts = set(options)
        pull = dict.fromkeys(options, 0.0)
        hit = False
        for z, te, g in self.episodes:
            if z in opts:
                pull[z] += g * math.exp(-(w.tick - te) / EPI_TAU)
                hit = True
        return pull if hit else None

    def _choose(self, here):
        options = [here] + ZONE_NEIGHBOURS[here]
        pull = self._pull(options)
        if pull is None:
            best = max(self.mem[z] for z in options)
            tops = [z for z in options if self.mem[z] == best]
        else:
            s, k = self.world.scale, self.world.epi_weight
            vals = {z: self.mem[z] * s + k * pull[z] for z in options}
            best = max(vals.values())
            tops = [z for z in options if vals[z] == best]
            soul_best = max(self.mem[z] for z in options)
            soul_tops = [z for z in options if self.mem[z] == soul_best]
            if set(tops) != set(soul_tops):
                self.world.win["memory_changed"] += 1
        self.world.win["steer_decisions"] += 1
        return random.choice(tops)

    def _head_for(self, target, move_dist):
        tx, ty = zone_centre(target)
        dx, dy = tx - self.x, ty - self.y
        norm = math.hypot(dx, dy) or 1.0
        self.x += dx / norm * move_dist
        self.y += dy / norm * move_dist

    def move(self, zones):
        if self.dead:
            return
        w = self.world
        start_energy = self.energy
        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])
        here = zone_of(self.x, self.y)
        if self.focus_ticks > 0 and self.focus_target == here:
            self.focus_target, self.focus_ticks = None, 0          # arrived

        if w.souls_on and self.hurt and random.random() < self.caution:
            angle = random.uniform(0, 2 * math.pi)                 # flinch
            self.x += math.cos(angle) * move_dist * v5.FLINCH_JUMP
            self.y += math.sin(angle) * move_dist * v5.FLINCH_JUMP
            self.focus_target, self.focus_ticks = None, 0
        elif self.focus_ticks > 0:
            self._head_for(self.focus_target, move_dist)           # still focused
            self.focus_ticks -= 1
            w.win["focus_moves"] += 1
        elif w.souls_on and random.random() < v5.BASE_STEER + v5.CAUTION_STEER * self.caution:
            target = self._choose(here)                            # steer
            if target == here:
                self._random_step(move_dist)
            else:
                self._head_for(target, move_dist)
                if w.focus_len > 1:
                    self.focus_target, self.focus_ticks = target, w.focus_len - 1
        else:
            self._random_step(move_dist)
        w.win["moves"] += 1

        self.x = max(0, min(WIDTH, self.x))
        self.y = max(0, min(HEIGHT, self.y))
        distance = ((self.x - old_x) ** 2 + (self.y - old_y) ** 2) ** 0.5
        self.move_history.append(distance)
        if len(self.move_history) > 10:
            self.move_history.pop(0)

        zone = self.get_zone(zones)
        cost = self.genome["energy_cost"] * v5.UPKEEP_MULT
        if zone == "hot":
            self.energy -= cost * (1.5 - self.genome["temp_tol"])
        elif zone == "cold":
            self.genome["repro_chance"] = 0.05 * self.genome["temp_tol"]
        else:
            self.energy -= cost
        if zone == "toxic":
            self.energy -= v5.TOXIC_DAMAGE
        elif zone == "blight" and w.blight_active:
            self.energy -= v5.BLIGHT_DAMAGE
        self.energy = max(0, self.energy)
        self.gain = self.energy - start_energy

    def learn(self, delta):
        super().learn(delta)
        if delta > BIG_EVENT or delta < -BIG_EVENT:
            self.episodes.append((zone_of(self.x, self.y), self.world.tick, delta))
            if len(self.episodes) > EPI_KEEP:
                del self.episodes[0]


# v5's World, spawns and reproduce() build critters through the module name HarshCritter,
# so pointing that name at Critter11 makes starting critters, spawns and children all v11
# critters. Covered by the reproduction check against v5.
v5.HarshCritter = Critter11


class World11(v5.World):
    def __init__(self, seed, epi_weight=EPI_WEIGHT, focus_len=FOCUS_TICKS):
        self.epi_weight = epi_weight
        self.focus_len = focus_len
        super().__init__(seed, CONDITION)

    def _close_window(self):
        win = self.win
        extra = {"steer_decisions": win["steer_decisions"], "memory_changed": win["memory_changed"],
                 "focus_moves": win["focus_moves"], "moves": win["moves"]}
        super()._close_window()
        self.rows[-1].update(extra)


# --- the replacement test -------------------------------------------------------------

def blank_mind(c):
    c.set_soul(([0.0] * N_ZONES, 0.0))
    c.set_memory([])
    c.set_live((None, 0, False))


def install(w2, ti, layers, body, pi, mind, soul_src=None):
    """Replace target ti's mind in world copy w2: blank everything, then put back the kept
    layers from the saved mind. body 'swap' copies partner pi's body onto the target."""
    t = w2.critters[ti]
    if body == "swap":
        p = w2.critters[pi]
        t.genome = dict(p.genome)
        t.energy, t.age, t.max_age = p.energy, p.age, p.max_age
        t.type_, t.mutation = p.type_, p.mutation
        for h in ("eat_history", "share_history", "move_history", "interaction_history",
                  "energy_history", "neighbor_history"):
            setattr(t, h, list(getattr(p, h)))
    blank_mind(t)
    if soul_src is not None:
        t.set_soul(soul_src)
        return
    if "S" in layers:
        t.set_soul(mind["S"])
    if "M" in layers:
        t.set_memory(mind["M"])
    if "L" in layers:
        t.set_live(mind["L"])


def run_copy(world, ti, stream, prep=None):
    """Deep-copy the world, optionally change the target, run ASSAY_LEN ticks on chance
    stream `stream`. Returns the target's positions after each tick and the tick it died."""
    w2 = copy.deepcopy(world)
    if prep:
        prep(w2)
    t = w2.critters[ti]
    random.seed(stream)
    path, died = [], None
    for k in range(ASSAY_LEN):
        w2.step()
        path.append((t.x, t.y))
        if died is None and t not in w2.critters:
            died = k + 1
    return path, died


def best_set(mem, here):
    options = [here] + ZONE_NEIGHBOURS[here]
    b = max(mem[z] for z in options)
    return {z for z in options if mem[z] == b}


def correlation(a, b):
    try:
        return statistics.correlation(a, b)
    except statistics.StatisticsError:
        return ""


def run_assays(world, seed):
    """All replacement tests at this tick. Leaves the base world and the global random
    state exactly as it found them."""
    state = random.getstate()
    tick = world.tick
    pick = random.Random(seed * 1_000_003 + tick)
    alive = [i for i, c in enumerate(world.critters) if not c.dead]
    eligible = [i for i in alive if world.critters[i].age >= MIN_AGE]
    targets = pick.sample(eligible, min(TARGETS, len(eligible)))
    out = []
    for n, ti in enumerate(targets):
        others = [i for i in alive if i != ti]
        if not others:
            continue
        pi = pick.choice(others)
        tgt, partner = world.critters[ti], world.critters[pi]
        mind = {"S": tgt.get_soul(), "M": tgt.get_memory(), "L": tgt.get_live()}
        avg_mem = [statistics.fmean(world.critters[i].mem[z] for i in others) for z in range(N_ZONES)]
        avg_soul = (avg_mem, statistics.fmean(world.critters[i].caution for i in others))
        other_soul = partner.get_soul()

        here = zone_of(tgt.x, tgt.y)
        own_best = best_set(tgt.mem, here)
        info = {
            "agree_other": int(best_set(partner.mem, here) == own_best),
            "agree_avg": int(best_set(avg_mem, here) == own_best),
            "corr_other": correlation(tgt.mem, partner.mem),
            "corr_avg": correlation(tgt.mem, avg_mem),
            "episodes": len(tgt.episodes), "focus": tgt.focus_ticks, "age": tgt.age,
        }

        a = seed * 100_003 + tick * 101 + n * 7 + 1
        b = a + 1
        ref, ref_died = run_copy(world, ti, a)
        check, _ = run_copy(world, ti, a, lambda w2: install(w2, ti, "S+M+L", "own", pi, mind))
        exact = int(check == ref)
        for layers, body in RUNS:
            src = {"S_other": other_soul, "S_avg": avg_soul}.get(layers)
            path, died = run_copy(world, ti, b, lambda w2: install(w2, ti, layers, body, pi, mind, src))
            d = [math.hypot(p[0] - r[0], p[1] - r[1]) for p, r in zip(path, ref)]
            row = {"seed": seed, "tick": tick, "target": n, "layers": layers, "body": body,
                   "early": statistics.fmean(d[:EARLY]), "late": statistics.fmean(d[EARLY:]),
                   "full": statistics.fmean(d), "died": died or "", "ref_died": ref_died or "",
                   "machinery_exact": exact}
            row.update(info)
            for j in range(ASSAY_LEN // BUCKET):
                row[f"d{j:02d}"] = statistics.fmean(d[j * BUCKET:(j + 1) * BUCKET])
            out.append(row)
    random.setstate(state)
    return out


def run_seed(job):
    seed, assays, epi_weight, focus_len, ticks = job
    world = World11(seed, epi_weight, focus_len)
    assay_rows = []
    for _ in range(ticks):
        if assays and world.tick in ASSAY_TICKS:
            assay_rows.extend(run_assays(world, seed))
        world.step()
    return world.rows, assay_rows


# --- report --------------------------------------------------------------------------

def seed_means(arows, window):
    """{(seed, layers, body): mean D over that seed's targets} for one window."""
    acc = {}
    for r in arows:
        acc.setdefault((r["seed"], r["layers"], r["body"]), []).append(float(r[window]))
    return {k: statistics.fmean(v) for k, v in acc.items()}


def paired(sm, a, b):
    """Mean and 95% CI of D(a) - D(b), paired by seed. a, b = (layers, body)."""
    seeds = sorted({s for s, l, bd in sm if (l, bd) == a} & {s for s, l, bd in sm if (l, bd) == b})
    diffs = [sm[(s,) + a] - sm[(s,) + b] for s in seeds]
    if len(diffs) < 2:
        return float("nan"), float("nan")
    return statistics.fmean(diffs), 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs))


def mean_over_seeds(sm, key):
    vals = [v for (s, l, b), v in sm.items() if (l, b) == key]
    return statistics.fmean(vals) if vals else float("nan")


def identity(sm, key):
    floor, ceil = mean_over_seeds(sm, ("none", "own")), mean_over_seeds(sm, ("S+M+L", "own"))
    return (floor - mean_over_seeds(sm, key)) / (floor - ceil) if floor != ceil else float("nan")


SELF, FLOOR = ("S+M+L", "own"), ("none", "own")

# (id, label, window, a, b, rule): rule "lt" = D(a) - D(b) clearly below 0, "gt" = above.
PREDICTIONS = [
    ("P1", "soul beats an empty mind: D(S) - D(none), full", "full", ("S", "own"), FLOOR, "lt"),
    ("P2", "live state is a brief echo: D(L) - D(none), early clear and late not clear",
     None, ("L", "own"), FLOOR, None),
    ("P3", "soul beats live state over time: D(S) - D(L), full", "full", ("S", "own"), ("L", "own"), "lt"),
    ("P4", "memory carries less than soul: D(M) - D(S), full", "full", ("M", "own"), ("S", "own"), "gt"),
    ("P5", "without live state, not the same one carrying on: D(S+M) - D(self), early",
     "early", ("S+M", "own"), SELF, "gt"),
    ("P6", "late identity score of S+M is at least 0.75", None, ("S+M", "own"), None, None),
    ("P7", "soul carries into a new body: D(S, swap) - D(none, swap), full",
     "full", ("S", "swap"), ("none", "swap"), "lt"),
    ("P8", "soul is more itself in its own body: D(S, swap) - D(S, own), full",
     "full", ("S", "swap"), ("S", "own"), "gt"),
    ("P9", "own soul beats the average soul: D(S) - D(S_avg), full", "full", ("S", "own"), ("S_avg", "own"), "lt"),
    ("P10", "own soul beats another's soul: D(S) - D(S_other), full",
     "full", ("S", "own"), ("S_other", "own"), "lt"),
]


# Added after the explore run (logged in PREDICTIONS_v11.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions. Rules as above, plus
# "notlt" = not clearly below 0, and "null" = the CI includes 0.
OBSERVATIONS = [
    ("O1", "memory alone carries the individual: D(M) - D(none), full", "full", ("M", "own"), FLOOR, "lt"),
    ("O2", "memory adds to the soul: D(S+M) - D(S), full", "full", ("S+M", "own"), ("S", "own"), "lt"),
    ("O3", "soul adds to memory: D(S+M) - D(M), full", "full", ("S+M", "own"), ("M", "own"), "lt"),
    ("O4", "with soul and memory, the body matters: D(S+M, swap) - D(S+M, own), full",
     "full", ("S+M", "swap"), ("S+M", "own"), "gt"),
    ("O5", "another's soul beats the average soul: D(S_other) - D(S_avg), full",
     "full", ("S_other", "own"), ("S_avg", "own"), "lt"),
    ("O6", "the average soul still beats an empty mind: D(S_avg) - D(none), full",
     "full", ("S_avg", "own"), FLOOR, "lt"),
    ("O7", "live state adds nothing to the soul over time: D(S+L) - D(S), full, not clearly below 0",
     "full", ("S+L", "own"), ("S", "own"), "notlt"),
    ("O8", "body alone carries nothing: D(none, swap) - D(none, own), full, CI includes 0",
     "full", ("none", "swap"), FLOOR, "null"),
]


def clear(d, ci, rule):
    if rule == "notlt":
        return not (d + ci < 0)
    if rule == "null":
        return d - ci <= 0 <= d + ci
    return (d + ci < 0) if rule == "lt" else (d - ci > 0)


def report(base_rows, arows, label, seeds, seconds):
    print(f"Soul inheritance v11 (what carries the individual), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, assays at {', '.join(map(str, ASSAY_TICKS))}, "
          f"{ASSAY_LEN} ticks each ({seconds:.0f}s)\n")
    n_targets = len({(r['seed'], r['tick'], r['target']) for r in arows})
    print(f"Targets: {n_targets} ({n_targets / max(1, len(seeds)):.1f} per seed)\n")
    sm = {w: seed_means(arows, w) for w in ("early", "late", "full")}

    print(f"{'mind':<9}{'body':<6}" + "".join(f"{w + ' D':>10}" for w in ("early", "late", "full"))
          + "".join(f"{'I ' + w:>10}" for w in ("early", "late", "full")) + f"{'died%':>8}")
    for layers, body in RUNS:
        key = (layers, body)
        died = [1 if r["died"] != "" else 0 for r in arows if (r["layers"], r["body"]) == key]
        print(f"{layers:<9}{body:<6}" + "".join(f"{mean_over_seeds(sm[w], key):>10.1f}" for w in sm)
              + "".join(f"{identity(sm[w], key):>10.2f}" for w in sm)
              + f"{(statistics.fmean(died) if died else 0):>8.1%}")
    print("\nD = mean distance in px from the original's path (reference run). I = identity score:")
    print("1 = as close as the original rerun with fresh chance (S+M+L own), 0 = as far as an empty mind")
    print("in its own body (none own). Early = ticks 1-20, late = 21-200.\n")

    print("MEASURE CHECKS")
    exact = [r["machinery_exact"] for r in arows if (r["layers"], r["body"]) == SELF]
    exact = [int(x) for x in exact]
    m1 = bool(exact) and all(exact)
    print(f"  1 machinery: S+M+L own on stream A equals the reference for {sum(exact)} of {len(exact)} "
          f"targets -> {'OK' if m1 else 'FAILED'}")
    d, ci = paired(sm["full"], FLOOR, SELF)
    m2 = d - ci > 0
    print(f"  2 a mind matters: D(none) - D(self), full: {d:+.1f} +/-{ci:.1f} -> "
          f"{'OK' if m2 else 'FLAGGED: P1-P10 unreadable'}")
    dec = sum(float(r["steer_decisions"]) for r in base_rows)
    chg = sum(float(r["memory_changed"]) for r in base_rows)
    share = chg / dec if dec else 0.0
    m3 = share >= 0.05
    print(f"  3 memory works: memory changed {share:.1%} of steering choices (needs 5%) -> "
          f"{'OK' if m3 else 'FLAGGED: P4 is a weak test'}")
    fm = sum(float(r["focus_moves"]) for r in base_rows)
    mv = sum(float(r["moves"]) for r in base_rows)
    print(f"    (focus drove {fm / mv if mv else 0:.1%} of moves in the base run)\n")

    print("PREDICTIONS (from PREDICTIONS_v11.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, window, a, b, rule in PREDICTIONS:
        if pid == "P2":
            de, ce = paired(sm["early"], a, b)
            dl, cl = paired(sm["late"], a, b)
            ok = clear(de, ce, "lt") and not clear(dl, cl, "lt")
            print(f"  {pid} {lab}: early {de:+.1f} +/-{ce:.1f}, late {dl:+.1f} +/-{cl:.1f} -> "
                  f"{'PASS' if ok else 'FAIL'}")
        elif pid == "P6":
            score = identity(sm["late"], a)
            ok = score >= 0.75
            print(f"  {pid} {lab}: {score:.2f} -> {'PASS' if ok else 'FAIL'}")
        else:
            d, ci = paired(sm[window], a, b)
            ok = clear(d, ci, rule)
            print(f"  {pid} {lab}: {d:+.1f} +/-{ci:.1f} -> {'PASS' if ok else 'FAIL'}")
        passed += ok
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")
    if not m2:
        print("  (Measure check 2 flagged: P1-P10 are reported as unreadable.)")
    if not m3:
        print("  (Measure check 3 flagged: P4 is a weak test.)")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, window, a, b, rule in OBSERVATIONS:
        d, ci = paired(sm[window], a, b)
        ok = clear(d, ci, rule)
        held += ok
        print(f"  {oid} {lab}: {d:+.1f} +/-{ci:.1f} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")

    print("\nEXPLORATORY, not scored")
    t1 = [r for r in arows if (r["layers"], r["body"]) == SELF]
    for k in ("agree_other", "agree_avg"):
        print(f"  local agreement with own soul, {k[6:]}: {statistics.fmean(float(r[k]) for r in t1):.1%}")
    for k in ("corr_other", "corr_avg"):
        vals = [float(r[k]) for r in t1 if r[k] != ""]
        print(f"  whole-soul correlation with own soul, {k[5:]}: "
              f"{statistics.fmean(vals) if vals else float('nan'):.2f}")
    print(f"  target memory events at assay start: {statistics.fmean(float(r['episodes']) for r in t1):.1f}; "
          f"focused at start: {statistics.fmean(1.0 if float(r['focus']) > 0 else 0.0 for r in t1):.1%}")
    for lab, a, b in [("S_avg - none", ("S_avg", "own"), FLOOR),
                      ("S_other - none", ("S_other", "own"), FLOOR),
                      ("S+M - S", ("S+M", "own"), ("S", "own")),
                      ("S+L - S", ("S+L", "own"), ("S", "own")),
                      ("S+M+L - S+M (self vs no live state)", SELF, ("S+M", "own")),
                      ("M - none", ("M", "own"), FLOOR),
                      ("none swap - none own (body alone)", ("none", "swap"), FLOOR)]:
        parts = []
        for w in ("early", "late", "full"):
            d, ci = paired(sm[w], a, b)
            parts.append(f"{w} {d:+.1f} +/-{ci:.1f}")
        print(f"  D({lab}): " + ", ".join(parts))
    print("\n  D over time (mean px, buckets of 10 ticks), own body:")
    for key in [FLOOR, ("S", "own"), ("L", "own"), ("S+M", "own"), ("S_avg", "own"), SELF]:
        rows = [r for r in arows if (r["layers"], r["body"]) == key]
        if rows:
            buckets = [statistics.fmean(float(r[f"d{j:02d}"]) for r in rows) for j in range(ASSAY_LEN // BUCKET)]
            print(f"    {key[0]:<7}" + " ".join(f"{x:5.0f}" for x in buckets))


def check_against_v5(base_rows, seeds):
    """Compare World11 rows (memory off, focus off) with v5's dead_100 rows."""
    with open(V5_EXPLORE_CSV, newline="") as f:
        v5_rows = [r for r in csv.DictReader(f) if r["condition"] == CONDITION and int(r["seed"]) in seeds]
    ref = {(int(r["seed"]), int(r["window"])): r for r in v5_rows}
    n = values = bad = 0
    for r in base_rows:
        o = ref.get((r["seed"], r["window"]))
        if o is None:
            bad += 1
            continue
        n += 1
        for k, v in o.items():
            if k == "condition":
                continue
            values += 1
            mine = r[k]
            if v == "" or mine == "":
                bad += (v != "" or mine != "")
            elif float(v) != float(mine):
                bad += 1
    return n, values, bad, len(ref)


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v11: what carries the individual")
    parser.add_argument("--confirm", action="store_true", help="run the held-out seeds 7000-7059 (once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None, help="comma-separated seeds (smoke tests)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", default=os.path.join(HERE, "results"))
    args = parser.parse_args()

    if args.seed_list:
        seeds, label = [int(s) for s in args.seed_list.split(",")], "SMOKE TEST"
    else:
        seeds = list(CONFIRM_SEEDS if args.confirm else EXPLORE_SEEDS)
        label = "CONFIRM (held-out)" if args.confirm else "EXPLORE"
    if args.seeds:
        seeds = seeds[:args.seeds]

    start = time.time()
    base_rows, arows = [], []
    jobs = [(s, True, EPI_WEIGHT, FOCUS_TICKS, TOTAL_TICKS) for s in seeds]
    with multiprocessing.Pool(min(args.workers, len(seeds))) as workers:
        for rows, a in workers.imap_unordered(run_seed, jobs):
            base_rows.extend(rows)
            arows.extend(a)
    seconds = time.time() - start

    if not args.seed_list and not args.confirm:
        # Reproduction check on seeds 0 and 1 before any result is read.
        with multiprocessing.Pool(2) as workers:
            off = [r for rows, _ in workers.map(run_seed, [(s, False, 0.0, 0, TOTAL_TICKS) for s in (0, 1)])
                   for r in rows]
        n, values, bad, expected = check_against_v5(off, {0, 1})
        ok = bad == 0 and n == expected
        print(f"REPRODUCTION CHECK vs v5 dead_100 (seeds 0-1, memory and focus off): {n} rows, {values} values, "
              f"{bad} mismatches -> {'PASS' if ok else 'FAIL'}\n")
        if not ok:
            print("Reproduction check failed: no result is reported.")
            return

    report(base_rows, arows, label, seeds, seconds)

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    stamp = int(time.time())
    for name, rows in (("assays", arows), ("windows", base_rows)):
        if not rows:
            continue
        path = os.path.join(args.out, f"soul_identity_{tag}_{name}_{stamp}.csv")
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n{name}: {path}")


if __name__ == "__main__":
    main()
