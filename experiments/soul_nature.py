"""Soul inheritance experiment, v13: let evolution set the soul, memory and moment.

Builds on v12 (soul_moment.py) by subclassing, with src/ and earlier scripts unchanged.
Design, checks and predictions are in PREDICTIONS_v13.md, written before this script.

v12 found that the moment (mood and plan) carries most of the individual in the instant and
stops acting within 60-80 ticks while the soul goes on. That timing restated v12's settings.
In v13, how long each part lasts and how much each counts are eight inherited genes, each
with a shadow copy that does nothing:

  w_soul      0-2 x     weight of the soul's zone values when steering
  w_mem       0-2 x     memory's pull (x 0.05 per unit of remembered gain)
  w_mood      0-2 x     all five of v12's mood weights at once
  tau_soul    3-3162    the soul's forgetting: each value fades by 1 - 1/tau_soul per tick
  learn_soul  0.01-1    how fast the soul's value for the zone it is in moves toward this tick's gain
  tau_mem     3-3162    how fast a remembered event's pull fades
  tau_mood    3-3162    how fast alarm and contentment fade
  tau_plan    3-3162    how long a plan is held (whole ticks)

Each gene is a number u in 0-1; time genes are 10^(0.5 + 3u) ticks, learn_soul 10^(-2 + 2u),
weights 2u. Children copy their parent's genes and add Gaussian noise (sd 0.05) to every u,
clipped to 0-1. All gene draws use a generator seeded by the seed alone, never the world's.

Two worlds: `still` (v5's world: one change at tick 1500) and `restless` (both toxic zones
also move every 500 ticks from tick 2000). Runs last 20,000 ticks; v12's replacement test
runs on the evolved minds at ticks 16,250, 17,250, 18,250 and 19,250.

With every critter's genes set to v12's values (mode "fixed"), v13 makes the same random
draws in the same order as v12 and matches it run for run.

Run:
  python experiments/soul_nature.py                    # explore seeds 0-29
  python experiments/soul_nature.py --confirm          # held-out seeds 9000-9059, once
  python experiments/soul_nature.py --seed-list 9999   # smoke test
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
import soul_moment as v12  # noqa: E402  (also imports v11 and v5)
from soul_moment import v11, v5, N_ZONES, PAIN, ZONE_NEIGHBOURS, zone_of  # noqa: E402
from src.critter import HEIGHT, WIDTH  # noqa: E402

# --- v13: genes -----------------------------------------------------------------------
GENES = ["w_soul", "w_mem", "w_mood", "tau_soul", "learn_soul", "tau_mem", "tau_mood", "tau_plan"]
TIME_GENES = ("tau_soul", "tau_mem", "tau_mood", "tau_plan")
WEIGHT_GENES = ("w_soul", "w_mem", "w_mood")
MUT_SD = 0.05
N_START = 50                       # v5's starting critters (for the docstring; v5 makes them)


def gene_value(name, u):
    """A gene's value in its own units from u in 0-1."""
    if name in WEIGHT_GENES:
        return 2.0 * u
    if name == "learn_soul":
        return 10 ** (-2.0 + 2.0 * u)
    return 10 ** (0.5 + 3.0 * u)


def gene_log(name, u):
    """Time genes in log10 ticks, others in their own units (for reporting)."""
    if name in TIME_GENES:
        return 0.5 + 3.0 * u
    if name == "learn_soul":
        return -2.0 + 2.0 * u
    return 2.0 * u


# v12's values in u, for logging fixed-mode critters only (fixed mode sets the values directly)
V12_U = [0.5, 0.5, 0.5, (3.0 - 0.5) / 3, (math.log10(v5.LEARN_RATE) + 2) / 2,
         (math.log10(v11.EPI_TAU) - 0.5) / 3, (math.log10(30.0) - 0.5) / 3,
         (math.log10(v12.PLAN_TICKS) - 0.5) / 3]

# --- v13: worlds, phases, assays ---------------------------------------------------------
TOTAL_TICKS = 20_000
PHASE_LEN = 5_000                  # phase L = the last 5,000 ticks
RESTLESS_FROM, RESTLESS_EVERY = 2_000, 500
WORLDS = ("still", "restless")
ASSAY_TICKS = (16_250, 17_250, 18_250, 19_250)
TARGETS = 8
RUNS = v12.RUNS + ["S+M+Lplan+mood_other", "S+M+Lmood+plan_other"]
WINDOWS = v12.WINDOWS
ASSAY_LEN, BUCKET = v12.ASSAY_LEN, v12.BUCKET
LIVE_PRESENT = v12.LIVE_PRESENT
SCALE_FLOOR = 1e-100               # a critter's own forgetting scale is folded back in below this

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(9000, 9060)
V12_WINDOWS_CSV = os.path.join(HERE, "results", "soul_moment_explore_windows_1798166904.csv")
V12_ASSAYS_CSV = os.path.join(HERE, "results", "soul_moment_explore_assays_1798166904.csv")

_Critter12 = v12.Critter12


class Critter13(_Critter12):
    """v12's critter whose part weights and timescales come from its genes.

    The soul's forgetting is per critter. v5 stores every soul against one world-wide fading
    scale (effective value = stored x scale). A critter whose forgetting equals the world's
    keeps using that scale, so fixed mode is exactly v12; any other critter keeps its own
    scale `sc`, which the world fades after each tick and folds back in below SCALE_FLOOR."""

    def __init__(self, x, y, genome, world, memory=None, caution=0.0):
        super().__init__(x, y, genome, world, memory, caution)
        w = world
        if w.mode == "fixed":
            self.u, self.su = list(V12_U), None
            if w.draw_check:                                       # gene draws must not touch the world
                for _ in range(2 * len(GENES)):
                    w.gene_rng.random()
            self._fixed_params()
        else:
            rng, parent = w.gene_rng, w.parent
            if parent is not None:
                if w.mutate:
                    self.u = [min(1.0, max(0.0, g + rng.gauss(0.0, MUT_SD))) for g in parent.u]
                    self.su = [min(1.0, max(0.0, g + rng.gauss(0.0, MUT_SD))) for g in parent.su]
                else:
                    self.u, self.su = list(parent.u), list(parent.su)
            else:                                                  # starting critters and spawns
                self.u = [rng.random() for _ in GENES]
                self.su = [rng.random() for _ in GENES]
            self._gene_params()
        self.own = self.keep != w.keep
        self.sc = 1.0
        if self.own:                                               # stored against its own scale (1 now)
            self.mem = [0.0] * N_ZONES if memory is None else list(memory)

    def _fixed_params(self):
        w = self.world
        self.ws, self.k = 1.0, v11.EPI_WEIGHT
        self.m_steer, self.flee, self.sated = v12.MOOD_STEER, v12.FLEE, v12.SATED
        self.stride, self.settle = v12.STRIDE, min(v12.SETTLE, 0.75)
        self.keep, self.learn_rate = w.keep, v5.LEARN_RATE
        self.tau_mem, self.mood_decay, self.plan_len = v11.EPI_TAU, v12.MOOD_DECAY, v12.PLAN_TICKS

    def _gene_params(self):
        g = {name: gene_value(name, u) for name, u in zip(GENES, self.u)}
        mm = g["w_mood"]
        self.ws, self.k = g["w_soul"], g["w_mem"] * v11.EPI_WEIGHT
        self.m_steer, self.flee, self.sated = mm * v12.MOOD_STEER, mm * v12.FLEE, mm * v12.SATED
        self.stride, self.settle = mm * v12.STRIDE, mm * v12.SETTLE
        self.keep, self.learn_rate = 1.0 - 1.0 / g["tau_soul"], g["learn_soul"]
        self.tau_mem = g["tau_mem"]
        self.mood_decay = math.exp(-1.0 / g["tau_mood"])
        self.plan_len = max(1, round(g["tau_plan"]))

    # --- the soul's scale ---
    def _s(self):
        return self.sc if self.own else self.world.scale

    def soul(self):
        s = self._s()
        return [v * s for v in self.mem], self.caution

    # --- steering (v11's and v12's choice, with the genes' weights) ---
    def _pull(self, options):
        w = self.world
        if self.k == 0 or not self.episodes:
            return None
        opts = set(options)
        pull = dict.fromkeys(options, 0.0)
        hit = False
        for z, te, g in self.episodes:
            if z in opts:
                pull[z] += g * math.exp(-(w.tick - te) / self.tau_mem)
                hit = True
        return pull if hit else None

    def _choose(self, here):
        w = self.world
        options = [here] + ZONE_NEIGHBOURS[here]
        pull = self._pull(options)
        bonus = self.sated * self.content - self.flee * self.alarm
        ws = self.ws
        if ws == 0:                                                # the soul switched off: all alike
            soul_tops = set(options)
        else:                                                      # a positive scale keeps the order
            soul_best = max(self.mem[z] for z in options)
            soul_tops = {z for z in options if self.mem[z] == soul_best}
        if pull is None and bonus == 0:                            # v11's first branch
            w.win["steer_decisions"] += 1
            return random.choice([z for z in options if z in soul_tops])
        s, k = self._s(), self.k
        vals = {z: self.mem[z] * s * ws + (k * pull[z] if pull is not None else 0.0) for z in options}
        sm_best = max(vals.values())
        sm_tops = {z for z in options if vals[z] == sm_best}
        if pull is not None and sm_tops != soul_tops:
            w.win["memory_changed"] += 1
        if bonus != 0:
            vals[here] += bonus
            best = max(vals.values())
            tops = [z for z in options if vals[z] == best]
            if set(tops) != sm_tops:
                w.win["mood_changed"] += 1
        else:
            tops = [z for z in options if vals[z] == sm_best]
        w.win["steer_decisions"] += 1
        return random.choice(tops)

    def move(self, zones):
        """v12's move with the critter's own mood weights and plan length."""
        if self.dead:
            return
        w = self.world
        start_energy = self.energy
        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])
        factor = 1.0 + self.stride * self.alarm - self.settle * self.content
        if factor != 1.0:                                          # mood sets the stride
            new_dist = max(1, round(move_dist * factor))
            if new_dist != move_dist:
                w.win["stride_changed"] += 1
            move_dist = new_dist
        here = zone_of(self.x, self.y)
        if (self.focus_ticks > 0 and self.focus_target == here
                and self.stride + self.flee > 0 and self.alarm >= v12.ALARM_BREAKS):
            self.focus_target, self.focus_ticks = None, 0          # alarm ends a plan to stay
            w.win["alarm_breaks"] += 1

        if w.souls_on and self.hurt and random.random() < self.caution:
            angle = random.uniform(0, 2 * math.pi)                 # flinch
            self.x += math.cos(angle) * move_dist * v5.FLINCH_JUMP
            self.y += math.sin(angle) * move_dist * v5.FLINCH_JUMP
            self.focus_target, self.focus_ticks = None, 0
        elif self.focus_ticks > 0:
            if self.focus_target == here:                          # staying put
                self._random_step(move_dist)
            else:
                self._head_for(self.focus_target, move_dist)       # heading for the goal
            self.focus_ticks -= 1
            w.win["focus_moves"] += 1
        else:
            p0 = v5.BASE_STEER + v5.CAUTION_STEER * self.caution
            extra = self.m_steer * self.alarm
            p = p0 if extra == 0 else min(1.0, p0 + extra)
            u = random.random() if w.souls_on else None
            if w.souls_on and u < p:
                if u >= p0:
                    w.win["alarm_steers"] += 1
                target = self._choose(here)
                if target == here:
                    self._random_step(move_dist)
                else:
                    self._head_for(target, move_dist)
                if self.plan_len > 1:
                    self.focus_target, self.focus_ticks = target, self.plan_len - 1
            else:
                self._random_step(move_dist)
        w.win["moves"] += 1

        self.x = max(0, min(WIDTH, self.x))
        self.y = max(0, min(HEIGHT, self.y))
        distance = ((self.x - old_x) ** 2 + (self.y - old_y) ** 2) ** 0.5
        self.move_history.append(distance)
        if len(self.move_history) > 10:
            self.move_history.pop(0)

        zone = self.get_zone(zones)                                # v5's costs, unchanged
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
        """v5's soul learning, v11's memory and v12's mood, with the critter's own rates."""
        s = self._s()
        z = zone_of(self.x, self.y)
        m = self.mem[z] * s
        m += self.learn_rate * (delta - m)
        self.mem[z] = m / s
        self.hurt = delta < PAIN
        if self.hurt:
            self.caution += v5.CAUTION_GAIN * (1 - self.caution)
        else:
            self.caution *= v5.CAUTION_DECAY
        if delta > v11.BIG_EVENT or delta < -v11.BIG_EVENT:
            self.episodes.append((z, self.world.tick, delta))
            if len(self.episodes) > v11.EPI_KEEP:
                del self.episodes[0]
        if delta < PAIN:
            self.alarm += v12.MOOD_JUMP * (1 - self.alarm)
        else:
            self.alarm *= self.mood_decay
        if delta > v12.MEAL:
            self.content += v12.MOOD_JUMP * (1 - self.content)
        else:
            self.content *= self.mood_decay

    def reproduce(self, critters, per_ud_events=None, ud=None):
        """v5's reproduce; the world notes the parent so the child inherits its genes."""
        w = self.world
        w.parent = self
        try:
            super().reproduce(critters, per_ud_events, ud)
        finally:
            w.parent = None


# v5's World, spawns and reproduce() build critters through the module name HarshCritter;
# pointing it at Critter13 makes starting critters, spawns and children all v13 critters.
# Covered by the reproduction check against v12.
v5.HarshCritter = Critter13


class World13(v12.World12):
    def __init__(self, seed, kind="still", mode="evolve", mutate=True, draw_check=False):
        if kind not in WORLDS:
            raise ValueError(kind)
        self.kind, self.mode, self.mutate, self.draw_check = kind, mode, mutate, draw_check
        self.gene_rng = random.Random(seed * 1_000_033 + 5)        # seed alone: same in both worlds
        self.mover = random.Random(seed * 104_729 + 31)            # restless moves only
        self.parent = None
        self.prior = {}                                            # zone kind before it turned toxic
        super().__init__(seed)                                     # v12's defaults

    def _set_zone(self, z, kind):
        if kind == "toxic" and self.zone_kind(z) != "toxic":
            self.prior[z] = self.zone_kind(z)
        super()._set_zone(z, kind)

    def move_dangers(self):
        """restless: both toxic zones move. The zone that stops being toxic gets back the kind
        it had before; the new one is drawn from zones that are neither toxic nor the blight."""
        for i in range(2):
            old = self.toxics[i]
            candidates = [z for z in range(N_ZONES) if z not in self.toxics and z != self.blight]
            new = self.mover.choice(candidates)
            self._set_zone(old, self.prior.get(old, "fertile"))
            self._set_zone(new, "toxic")
            self.toxics = [new if j == i else t for j, t in enumerate(self.toxics)]
            self._rot_food(new)
        self.toxic = self.toxics[0]
        self.win["danger_moves"] += 1

    def step(self):
        t = self.tick
        if self.kind == "restless" and t >= RESTLESS_FROM and (t - RESTLESS_FROM) % RESTLESS_EVERY == 0:
            self.move_dangers()
        super().step()
        for c in self.critters:                                    # per-critter forgetting
            if c.own:
                c.sc *= c.keep
                if c.sc < SCALE_FLOOR:
                    c.mem = [v * c.sc for v in c.mem]
                    c.sc = 1.0

    def _close_window(self):
        # Note: a critter with its own forgetting scale has not yet had this tick's fade applied
        # when v5 computes the window's fear measures; those are not used by any v13 prediction.
        crit = self.critters
        extra = {"world": self.kind, "danger_moves": self.win["danger_moves"]}
        for i, g in enumerate(GENES):
            extra["g_" + g] = statistics.fmean(c.u[i] for c in crit) if crit else ""
            extra["s_" + g] = (statistics.fmean(c.su[i] for c in crit)
                               if crit and self.mode == "evolve" else "")
        super()._close_window()
        self.rows[-1].update(extra)


# --- the replacement test -------------------------------------------------------------

def install(w2, ti, run, mind, other_live):
    """Replace target ti's mind in world copy w2: blank everything, then put back the parts
    the run keeps. Genes stay the target's own (they belong to the body)."""
    t = w2.critters[ti]
    t.set_soul(([0.0] * N_ZONES, 0.0))
    t.set_memory([])
    t.set_live(v12.BLANK_LIVE)
    for part in run.split("+"):
        if part == "S":
            t.set_soul(mind["S"])
        elif part == "M":
            t.set_memory(mind["M"])
        elif part == "L":
            t.set_live(mind["L"])
        elif part == "L_other":
            t.set_live(other_live)
        elif part == "Lmood":
            t.set_mood(mind["L"][3], mind["L"][4])
        elif part == "Lplan":
            t.set_plan(mind["L"][0], mind["L"][1])
        elif part == "mood_other":
            t.set_mood(other_live[3], other_live[4])
        elif part == "plan_other":
            t.set_plan(other_live[0], other_live[1])
        elif part != "none":
            raise ValueError(part)


def run_assays(world, seed, targets=TARGETS, runs=RUNS):
    """All replacement tests at this tick, choosing targets, partners and streams exactly as
    v12 does. Leaves the base world and the global random state as it found them."""
    state = random.getstate()
    tick = world.tick
    pick = random.Random(seed * 1_000_003 + tick)
    alive = [i for i, c in enumerate(world.critters) if not c.dead]
    eligible = [i for i in alive if world.critters[i].age >= v11.MIN_AGE]
    chosen = pick.sample(eligible, min(targets, len(eligible)))
    out = []
    for n, ti in enumerate(chosen):
        others = [i for i in alive if i != ti]
        if not others:
            continue
        pi = pick.choice(others)
        tgt, partner = world.critters[ti], world.critters[pi]
        mind = {"S": tgt.get_soul(), "M": tgt.get_memory(), "L": tgt.get_live()}
        other_live = partner.get_live()
        info = {
            "plan": v12.plan_kind(tgt), "plan_ticks": tgt.focus_ticks,
            "alarm": tgt.alarm, "content": tgt.content,
            "present": int(tgt.focus_ticks > 0 or tgt.alarm >= LIVE_PRESENT or tgt.content >= LIVE_PRESENT),
            "mood_present": int(tgt.alarm >= LIVE_PRESENT or tgt.content >= LIVE_PRESENT),
            "episodes": len(tgt.episodes), "age": tgt.age,
        }
        a = seed * 100_003 + tick * 101 + n * 7 + 1
        b = a + 1
        ref, ref_died = v11.run_copy(world, ti, a)
        check, _ = v11.run_copy(world, ti, a, lambda w2: install(w2, ti, "S+M+L", mind, other_live))
        exact = int(check == ref)
        extra = {"partner_plan": v12.plan_kind(partner), "partner_alarm": partner.alarm,
                 "partner_content": partner.content}
        for i, g in enumerate(GENES):
            extra["u_" + g] = tgt.u[i]
        for run in runs:
            path, died = v11.run_copy(world, ti, b, lambda w2: install(w2, ti, run, mind, other_live))
            d = [math.hypot(p[0] - r[0], p[1] - r[1]) for p, r in zip(path, ref)]
            row = {"seed": seed, "tick": tick, "target": n, "run": run}
            for name, lo, hi in WINDOWS:
                row[name] = statistics.fmean(d[lo:hi])
            row.update({"died": died or "", "ref_died": ref_died or "", "machinery_exact": exact})
            row.update(info)
            for j in range(ASSAY_LEN // BUCKET):
                row[f"d{j:02d}"] = statistics.fmean(d[j * BUCKET:(j + 1) * BUCKET])
            row.update(extra)
            out.append(row)
    random.setstate(state)
    return out


def run_seed(job):
    """job: dict with seed, kind, mode, mutate, draw_check, ticks, assay_ticks, runs, targets."""
    world = World13(job["seed"], job["kind"], job["mode"], job["mutate"], job["draw_check"])
    arows = []
    for _ in range(job["ticks"]):
        if world.tick in job["assay_ticks"]:
            arows.extend(run_assays(world, job["seed"], job["targets"], job["runs"]))
        world.step()
    for r in arows:
        r["world"] = job["kind"]
    return world.rows, arows


def job(seed, kind, ticks=TOTAL_TICKS, assay_ticks=ASSAY_TICKS, runs=RUNS, targets=TARGETS,
        mode="evolve", mutate=True, draw_check=False):
    return {"seed": seed, "kind": kind, "mode": mode, "mutate": mutate, "draw_check": draw_check,
            "ticks": ticks, "assay_ticks": tuple(assay_ticks), "runs": list(runs), "targets": targets}


def repro_jobs(seeds=(0, 1), draw_check=False):
    """v12's setting: fixed genes, still world, 3,000 ticks, v12's assay ticks and runs."""
    return [job(s, "still", v12.TOTAL_TICKS, v12.ASSAY_TICKS, v12.RUNS, v12.TARGETS, "fixed", False, draw_check)
            for s in seeds]


# --- reproduction check against v12 ----------------------------------------------------------

def _same(expected, value):
    if expected == "":
        return value == "" or value is None
    try:
        return float(expected) == float(value)
    except (TypeError, ValueError):
        return str(expected) == str(value)


def check_against_v12(rows, arows, seeds):
    """Compare v13 base and assay rows with v12's committed explore CSVs, in every column v12
    wrote. Returns (rows compared, values compared, mismatches, rows expected)."""
    seeds = {str(s) for s in seeds}
    n = values = bad = expected = 0
    mine = {(str(r["seed"]), str(r["window"])): r for r in rows}
    with open(V12_WINDOWS_CSV, newline="") as f:
        for e in csv.DictReader(f):
            if e["seed"] not in seeds:
                continue
            expected += 1
            r = mine.get((e["seed"], e["window"]))
            if r is None:
                continue
            n += 1
            for k, v in e.items():
                values += 1
                bad += not _same(v, r.get(k, ""))
    mine = {(str(r["seed"]), str(r["tick"]), str(r["target"]), r["run"]): r for r in arows}
    with open(V12_ASSAYS_CSV, newline="") as f:
        for e in csv.DictReader(f):
            if e["seed"] not in seeds:
                continue
            expected += 1
            r = mine.get((e["seed"], e["tick"], e["target"], e["run"]))
            if r is None:
                continue
            n += 1
            for k, v in e.items():
                values += 1
                bad += not _same(v, r.get(k, ""))
    return n, values, bad, expected


# --- report --------------------------------------------------------------------------

def ci(diffs):
    diffs = [d for d in diffs if d == d]
    if not diffs:
        return float("nan"), float("nan"), 0
    if len(diffs) == 1:
        return diffs[0], float("nan"), 1
    return statistics.fmean(diffs), 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs)), len(diffs)


def clear(d, half, rule):
    if half != half:
        return False
    if rule == "null":
        return d - half <= 0 <= d + half
    return (d + half < 0) if rule == "lt" else (d - half > 0)


def phase_genes(base_rows, ticks):
    """{(seed, world): {"g_x": mean u, "s_x": mean u}} over phase-L windows with critters."""
    lo = ticks - PHASE_LEN
    acc = {}
    for r in base_rows:
        if int(r["tick_end"]) <= lo or r["g_w_soul"] == "":
            continue
        a = acc.setdefault((int(r["seed"]), r["world"]), {})
        for g in GENES:
            for p in ("g_", "s_"):
                if r[p + g] != "":
                    a.setdefault(p + g, []).append(float(r[p + g]))
    return {k: {kk: statistics.fmean(vv) for kk, vv in v.items()} for k, v in acc.items()}


def gene_diff(pg, world, a, b=None):
    """Per seed, real minus shadow (in reporting units) of gene a, or of (a - b)."""
    out = []
    for (s, w), m in pg.items():
        if w != world or "s_" + a not in m:
            continue
        ra, sa = gene_log(a, m["g_" + a]), gene_log(a, m["s_" + a])
        if b is None:
            out.append(ra - sa)
        else:
            out.append((ra - gene_log(b, m["g_" + b])) - (sa - gene_log(b, m["s_" + b])))
    return out


def cross_world(pg, a, b=None, prefix="g_"):
    """Per seed, restless minus still of gene a (reporting units), or minus the same for b."""
    seeds = sorted({s for s, w in pg if w == "restless"} & {s for s, w in pg if w == "still"})
    out = []
    for s in seeds:
        r, st_ = pg[(s, "restless")], pg[(s, "still")]
        if prefix + a not in r or prefix + a not in st_:
            continue
        d = gene_log(a, r[prefix + a]) - gene_log(a, st_[prefix + a])
        if b is not None:
            d -= gene_log(b, r[prefix + b]) - gene_log(b, st_[prefix + b])
        out.append(d)
    return out


def add_drift(arows):
    for r in arows:
        r["drift"] = (float(r["d19"]) - float(r["d10"])) / 90


def seed_means(arows, window, keep=None):
    acc = {}
    for r in arows:
        if keep is None or keep(r):
            acc.setdefault((r["seed"], r["run"]), []).append(float(r[window]))
    return {k: statistics.fmean(v) for k, v in acc.items()}


def paired(sm, a, b):
    seeds = sorted({s for s, r in sm if r == a} & {s for s, r in sm if r == b})
    return ci([sm[(s, a)] - sm[(s, b)] for s in seeds])


def mean_run(sm, run):
    vals = [v for (s, r), v in sm.items() if r == run]
    return statistics.fmean(vals) if vals else float("nan")


def identity(sm, run):
    floor, ceil = mean_run(sm, "none"), mean_run(sm, "S+M+L")
    return (floor - mean_run(sm, run)) / (floor - ceil) if floor != ceil else float("nan")


PART_REMOVED = {"soul": "M+L", "memory": "S+L", "mood": "S+M+Lplan", "plan": "S+M+Lmood"}
PART_WEIGHT = {"soul": "w_soul", "memory": "w_mem", "mood": "w_mood"}

# (id, label, kind, details, parts it needs alive)
PREDICTIONS = [
    ("P1", "the soul evolves slower than the mood: tau_soul - tau_mood, real - shadow (log10 ticks)",
     "gene2", ("tau_soul", "tau_mood"), ("soul", "mood")),
    ("P2", "...and slower than the plan: tau_soul - tau_plan, real - shadow (log10 ticks)",
     "gene2", ("tau_soul", "tau_plan"), ("soul", "plan")),
    ("P3", "the soul forgets faster where dangers move: tau_soul, restless - still (log10 ticks)",
     "cross", ("tau_soul", None, "lt"), ("soul",)),
    ("P4", "the soul's pace follows the world more than the mood's: (tau_soul r - s) - (tau_mood r - s)",
     "cross", ("tau_soul", "tau_mood", "lt"), ("soul", "mood")),
    ("P5", "evolution keeps the moment: w_mood, real - shadow (x)", "gene1", ("w_mood",), ()),
    ("P6", "evolution keeps the soul: w_soul, real - shadow (x)", "gene1", ("w_soul",), ()),
    ("P7", "in the instant the moment carries more than the soul: D(L) - D(S), ticks 1-20",
     "diff", ("t1_20", "L", "S", "lt"), ("soul", "moment")),
    ("P8", "the soul still acts after the moment has stopped: drift(S) - drift(L), px/tick",
     "diff", ("drift", "S", "L", "lt"), ("soul", "moment")),
    ("P9", "its own moment beats another's: D(S+M+L_other) - D(S+M+L), ticks 1-20",
     "diff", ("t1_20", "S+M+L_other", "S+M+L", "gt"), ("moment",)),
    ("P10", "a feeling is individual on its own: D(S+M+Lplan+mood_other) - D(S+M+L), ticks 1-20",
     "diff", ("t1_20", "S+M+Lplan+mood_other", "S+M+L", "gt"), ("mood",)),
    ("P11", "another's feeling is worse than none: D(S+M+Lplan+mood_other) - D(S+M+Lplan), ticks 1-20",
     "diff", ("t1_20", "S+M+Lplan+mood_other", "S+M+Lplan", "gt"), ("mood",)),
]
GENE_PREDICTIONS = ("P1", "P2", "P3", "P4", "P5", "P6")
CROSS_PREDICTIONS = ("P3", "P4")


# Added after the explore run (logged in PREDICTIONS_v13.md): patterns seen on the explore
# seeds, checked on the held-out seeds, not scored as predictions. Gene observations must hold
# in every world listed; "diff" observations use targets with a live moment, both worlds pooled.
# Rules: "lt" / "gt" = clearly below / above 0, "null" = the CI includes 0.
OBSERVATIONS = [
    ("O1", "evolution makes the mood fast: tau_mood, real - shadow (log10 ticks)", "gene",
     ("tau_mood", None, WORLDS, "lt")),
    ("O2", "...and the plan short: tau_plan, real - shadow (log10 ticks)", "gene", ("tau_plan", None, WORLDS, "lt")),
    ("O3", "...and memory long: tau_mem, real - shadow (log10 ticks)", "gene", ("tau_mem", None, WORLDS, "gt")),
    ("O4", "memory ends up slower than the mood: tau_mem - tau_mood, real - shadow", "gene",
     ("tau_mem", "tau_mood", WORLDS, "gt")),
    ("O5", "evolution turns the soul down where dangers move: w_soul, real - shadow (x)", "gene",
     ("w_soul", None, ("restless",), "lt")),
    ("O6", "the soul's own pace is not selected: tau_soul, real - shadow (log10 ticks)", "gene",
     ("tau_soul", None, WORLDS, "null")),
    ("O7", "memory alone carries more than the soul alone at first: D(M) - D(S), ticks 1-20", "diff",
     ("t1_20", "M", "S", "lt")),
    ("O8", "a borrowed plan alone harms less than a whole borrowed moment: "
           "D(S+M+Lmood+plan_other) - D(S+M+L_other), ticks 1-20", "diff",
     ("t1_20", "S+M+Lmood+plan_other", "S+M+L_other", "lt")),
]


def observations(pg, sm_live):
    print("OBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, kind, det in OBSERVATIONS:
        if kind == "gene":
            a, b, worlds, rule = det
            parts, oks = [], []
            for wd in worlds:
                d, h, n = ci(gene_diff(pg, wd, a, b))
                oks.append(clear(d, h, rule))
                parts.append(f"{wd} {fmt(d, h)}")
            ok, text = all(oks), "; ".join(parts)
        else:
            window, a, b, rule = det
            d, h, n = paired(sm_live[window], a, b)
            ok, text = clear(d, h, rule), f"{fmt(d, h)} px"
        held += ok
        print(f"  {oid} {lab}: {text} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.\n")


def fmt(d, half, unit=""):
    return f"{d:+.3f} +/-{half:.3f}{unit}" if abs(d) < 1 else f"{d:+.2f} +/-{half:.2f}{unit}"


def report(base_rows, arows, label, seeds, seconds, ticks, targets):
    add_drift(arows)
    worlds = sorted({r["world"] for r in base_rows}, key=WORLDS.index)
    print(f"Soul inheritance v13 (evolution sets soul, memory and moment), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), worlds {', '.join(worlds)}, {ticks} ticks, phase L = last {PHASE_LEN} ticks, "
          f"{targets} targets per assay time ({seconds:.0f}s)\n")
    smoke = label == "SMOKE TEST"
    pg = phase_genes(base_rows, ticks)
    names = [w for w, _, _ in WINDOWS] + ["drift"]
    present = [r for r in arows if int(r["present"]) == 1]
    sm_all = {w: seed_means(arows, w) for w in names}
    sm_live = {w: seed_means(present, w) for w in names}
    sm_world = {wd: {w: seed_means([r for r in arows if r["world"] == wd], w) for w in names} for wd in worlds}
    keys = {(r["world"], r["seed"], r["tick"], r["target"]) for r in arows}
    print(f"Targets: {len(keys)} ({len(keys) / max(1, len(seeds)):.1f} per seed over both worlds); "
          f"with a live moment: {len({(r['world'], r['seed'], r['tick'], r['target']) for r in present})}\n")

    flags = checks(base_rows, arows, pg, sm_all, sm_world, worlds, ticks)
    if smoke:
        print("Smoke test: gene results, predictions, identity tables and splits are not printed.")
        return
    predictions(pg, sm_live, sm_all, worlds, flags)
    observations(pg, sm_live)
    extras(base_rows, arows, pg, sm_all, sm_live, sm_world, worlds, ticks, names)


def checks(base_rows, arows, pg, sm_all, sm_world, worlds, ticks):
    print("MEASURE CHECKS")
    one = [r for r in arows if r["run"] == "S+M+L"]
    exact = [int(r["machinery_exact"]) for r in one]
    m1 = bool(exact) and all(exact)
    print(f"  1 machinery: S+M+L on stream A equals the reference for {sum(exact)} of {len(exact)} targets -> "
          f"{'OK' if m1 else 'FAILED'}")
    d, h, n = paired(sm_all["full"], "none", "S+M+L")
    m2 = (d > 0) if n == 1 else clear(d, h, "gt")
    print(f"  2 a mind matters: D(none) - D(S+M+L), full: {fmt(d, h)} px -> "
          f"{'OK' if m2 else 'FLAGGED: P7-P11 unreadable'}")
    m3 = True
    parts = []
    for g in GENES:
        d, h, n = ci(cross_world(pg, g, prefix="s_"))
        ok = n < 2 or clear(d, h, "null")
        m3 &= ok
        parts.append(f"{g} {fmt(d, h)}{'' if ok else ' (!)'}")
    print(f"  3 shadows do not tell the worlds apart (restless - still): {'; '.join(parts)} -> "
          f"{'OK' if m3 else 'FLAGGED: P3, P4 unreliable'}")

    lo = ticks - PHASE_LEN
    alive = {}
    for wd in worlds:
        sm = sm_world[wd]["t1_20"]
        status = []
        for part in ("soul", "memory", "mood", "plan"):
            d, h, n = paired(sm, PART_REMOVED[part], "S+M+L")
            shifts = clear(d, h, "gt")
            if part == "plan":
                rows = [r for r in base_rows if r["world"] == wd and int(r["tick_end"]) > lo]
                mv = sum(float(r["moves"]) for r in rows) or 1.0
                share = sum(float(r["focus_moves"]) for r in rows) / mv
                ok = share >= 0.10 and shifts
                status.append(f"plan: drives {share:.1%} of moves, removing it {fmt(d, h)} px"
                              f" -> {'alive' if ok else 'NOT ALIVE'}")
            else:
                vals = [gene_value(PART_WEIGHT[part], m["g_" + PART_WEIGHT[part]])
                        for (s, w), m in pg.items() if w == wd and "g_" + PART_WEIGHT[part] in m]
                wmean = statistics.fmean(vals) if vals else float("nan")
                ok = wmean >= 0.25 and shifts
                status.append(f"{part}: weight {wmean:.2f} x, removing it {fmt(d, h)} px"
                              f" -> {'alive' if ok else 'NOT ALIVE'}")
            alive[(wd, part)] = ok
        alive[(wd, "moment")] = alive[(wd, "mood")] or alive[(wd, "plan")]
        print(f"  4 parts alive in {wd} (ticks 1-20, all targets):")
        for s_ in status:
            print(f"      {s_}")
    pres = statistics.fmean(float(r["present"]) for r in one) if one else 0.0
    by_w = {wd: statistics.fmean(float(r["present"]) for r in one if r["world"] == wd) if
            any(r["world"] == wd for r in one) else float("nan") for wd in worlds}
    plans = {k: statistics.fmean(1.0 if r["plan"] == k else 0.0 for r in one) if one else 0.0
             for k in ("none", "stay", "go")}
    mood = statistics.fmean(float(r["mood_present"]) for r in one) if one else 0.0
    print(f"  5 a live moment at the assay start: {pres:.1%} of targets ("
          + ", ".join(f"{wd} {v:.1%}" for wd, v in by_w.items())
          + f"); plan none {plans['none']:.1%}, stay {plans['stay']:.1%}, go {plans['go']:.1%}; "
          f"mood present {mood:.1%}. P7-P11 are scored on targets with a live moment.")
    selection = {}
    for wd in worlds:
        moved = []
        for g in GENES:
            d, h, n = ci(gene_diff(pg, wd, g))
            if n >= 2 and (clear(d, h, "gt") or clear(d, h, "lt")):
                moved.append(g)
        selection[wd] = bool(moved)
        print(f"  6 selection acting in {wd}: genes clearly away from their shadows: "
              f"{', '.join(moved) if moved else 'none'} -> {'OK' if moved else 'FLAGGED: no selection seen'}")
    print()
    return {"m2": m2, "m3": m3, "alive": alive, "selection": selection}


def predictions(pg, sm_live, sm_all, worlds, flags):
    print("PREDICTIONS (from PREDICTIONS_v13.md; paired by seed, +/- 95% CI)")
    passed = scored = 0
    for pid, lab, kind, det, needs in PREDICTIONS:
        if kind in ("gene1", "gene2"):
            parts, oks = [], []
            for wd in worlds:
                diffs = gene_diff(pg, wd, det[0]) if kind == "gene1" else gene_diff(pg, wd, det[0], det[1])
                d, h, n = ci(diffs)
                oks.append(clear(d, h, "gt"))
                parts.append(f"{wd} {fmt(d, h)} (n={n})")
            ok, text = all(oks) and len(oks) == 2, "; ".join(parts)
        elif kind == "cross":
            a, b, rule = det
            d, h, n = ci(cross_world(pg, a, b))
            ok, text = clear(d, h, rule), f"{fmt(d, h)} (n={n})"
        else:
            window, a, b, rule = det
            d, h, n = paired(sm_live[window], a, b)
            da, ha, _ = paired(sm_all[window], a, b)
            unit = " px/tick" if window == "drift" else " px"
            ok, text = clear(d, h, rule), f"{fmt(d, h, unit)} (n={n}); all targets {fmt(da, ha, unit)}"
        status = "PASS" if ok else "FAIL"
        notes = []
        if kind == "diff" and not flags["m2"]:
            status = "UNREADABLE (check 2)"
        elif pid in GENE_PREDICTIONS and not all(flags["selection"].get(wd, False) for wd in worlds):
            status = "NO SELECTION SEEN (check 6)"
        else:
            if kind == "diff":
                dead = [p for p in needs if not any(flags["alive"].get((wd, p), False) for wd in worlds)]
                half = [f"{p} in {wd}" for p in needs for wd in worlds
                        if not flags["alive"].get((wd, p), False) and p not in dead]
                if dead:
                    status = f"EVOLVED AWAY ({', '.join(dead)})"
                elif half:
                    notes.append(f"part not alive in one world: {', '.join(half)}; see the per-world table")
            else:
                dead = [f"{p} in {wd}" for p in needs for wd in worlds if not flags["alive"].get((wd, p), False)]
                if dead:
                    status = f"EVOLVED AWAY ({', '.join(dead)})"
            if pid in CROSS_PREDICTIONS and not flags["m3"]:
                notes.append("unreliable: check 3 flagged")
        if status in ("PASS", "FAIL"):
            scored += 1
            passed += status == "PASS"
        print(f"  {pid} {lab}: {text} -> {status}" + (f" [{'; '.join(notes)}]" if notes else ""))
    print(f"\n  {passed} of {scored} scored predictions passed ({len(PREDICTIONS) - scored} not scored).\n")


def extras(base_rows, arows, pg, sm_all, sm_live, sm_world, worlds, ticks, names):
    print("PHASE L GENES (mean over seeds; real vs shadow; time genes as ticks at the mean log)")
    for wd in worlds:
        print(f"  {wd}:")
        for g in GENES:
            rs = [m["g_" + g] for (s, w), m in pg.items() if w == wd and "g_" + g in m]
            ss = [m["s_" + g] for (s, w), m in pg.items() if w == wd and "s_" + g in m]
            if not rs:
                continue
            ru, su = statistics.fmean(rs), statistics.fmean(ss) if ss else float("nan")
            d, h, n = ci(gene_diff(pg, wd, g))
            unit = "log10 ticks" if g in TIME_GENES else ("log10" if g == "learn_soul" else "x")
            print(f"    {g:<11} real {gene_value(g, ru):9.3f}  shadow {gene_value(g, su):9.3f}  "
                  f"real - shadow {fmt(d, h)} {unit}")

    print("\nGENES OVER TIME (pre-set report; mean u over seeds per 1,000 ticks, real / shadow)")
    for wd in worlds:
        print(f"  {wd}:")
        blocks = {}
        for r in base_rows:
            if r["world"] != wd or r["g_w_soul"] == "":
                continue
            b = (int(r["tick_end"]) - 1) // 1000
            for g in GENES:
                blocks.setdefault((b, g), [[], []])
                blocks[(b, g)][0].append(float(r["g_" + g]))
                if r["s_" + g] != "":
                    blocks[(b, g)][1].append(float(r["s_" + g]))
        nb = ticks // 1000
        print("    " + f"{'gene':<11}" + "".join(f"{(b + 1):>11}k" for b in range(0, nb, 2)))
        for g in GENES:
            cells = []
            for b in range(0, nb, 2):
                rv, sv = blocks.get((b, g), [[], []])
                cells.append(f"{statistics.fmean(rv):.2f}/{statistics.fmean(sv):.2f}" if rv and sv else "-")
            print("    " + f"{g:<11}" + "".join(f"{c:>12}" for c in cells))

    show = ["t1_20", "t21_50", "t51_100", "t101_200", "full"]
    for lab, sm in (("targets with a live moment, both worlds", sm_live), ("all targets, both worlds", sm_all)):
        print(f"\nIDENTITY BY WINDOW ({lab}; 1 = the original carrying on, 0 = an empty mind)")
        print(f"  {'run':<21}" + "".join(f"{w:>10}" for w in show))
        for run in RUNS:
            print(f"  {run:<21}" + "".join(f"{identity(sm[w], run):>10.2f}" for w in show))
    for wd in worlds:
        print(f"\nIDENTITY BY WINDOW ({wd}, all targets)")
        print(f"  {'run':<21}" + "".join(f"{w:>10}" for w in show))
        for run in RUNS:
            print(f"  {run:<21}" + "".join(f"{identity(sm_world[wd][w], run):>10.2f}" for w in show))

    print("\nPRE-SET SPLITS (predictions P7-P11 by subgroup, both worlds; reported, not scored)")
    splits = [(f"world {wd}", (lambda wd_: lambda r: r["world"] == wd_)(wd)) for wd in worlds] + [
        ("plan none", lambda r: r["plan"] == "none"), ("plan stay", lambda r: r["plan"] == "stay"),
        ("plan go", lambda r: r["plan"] == "go"), ("mood present", lambda r: int(r["mood_present"]) == 1),
        ("mood absent", lambda r: int(r["mood_present"]) == 0)]
    for lab, keep in splits:
        sub = [r for r in arows if keep(r)]
        nt = len({(r["world"], r["seed"], r["tick"], r["target"]) for r in sub})
        if not sub:
            print(f"  {lab}: no targets")
            continue
        ss = {w: seed_means(sub, w) for w in names}
        parts = []
        for pid, _, kind, det, _ in PREDICTIONS:
            if kind == "diff":
                window, a, b, _ = det
                d, h, _ = paired(ss[window], a, b)
                parts.append(f"{pid} {fmt(d, h)}")
        print(f"  {lab} ({nt} targets): " + "; ".join(parts))

    print("\nD over time (mean px, buckets of 10 ticks, targets with a live moment):")
    live = [r for r in arows if int(r["present"]) == 1]
    for run in ("none", "L", "S", "M", "S+M", "S+M+L_other", "S+M+Lplan+mood_other", "S+M+L"):
        rows = [r for r in live if r["run"] == run]
        if rows:
            buckets = [statistics.fmean(float(r[f"d{j:02d}"]) for r in rows) for j in range(ASSAY_LEN // BUCKET)]
            print(f"  {run:<21}" + " ".join(f"{x:5.0f}" for x in buckets))

    lo = ticks - PHASE_LEN
    print("\nBASE RUN, phase L (per world):")
    for wd in worlds:
        rows = [r for r in base_rows if r["world"] == wd and int(r["tick_end"]) > lo]
        tot = {k: sum(float(r[k]) for r in rows) for k in
               ("moves", "focus_moves", "steer_decisions", "mood_changed", "memory_changed", "alarm_steers",
                "stride_changed")}
        mv, dec = tot["moves"] or 1, tot["steer_decisions"] or 1
        pop = statistics.fmean(float(r["population"]) for r in rows) if rows else 0.0
        empty = len({r["seed"] for r in rows if float(r["population"]) == 0})
        print(f"  {wd}: population {pop:.1f} (runs with an empty window: {empty}); plans drove "
              f"{tot['focus_moves'] / mv:.1%} of moves; steering decisions {tot['steer_decisions'] / mv:.1%} of moves; "
              f"mood changed {tot['mood_changed'] / dec:.1%} and memory {tot['memory_changed'] / dec:.1%} of "
              f"decisions; mood changed the stride on {tot['stride_changed'] / mv:.1%} of moves")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v13: evolution sets soul, memory and moment")
    parser.add_argument("--confirm", action="store_true", help="run the held-out seeds 9000-9059 (once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None, help="comma-separated seeds (smoke test only)")
    parser.add_argument("--ticks", type=int, default=TOTAL_TICKS, help="only for the logged fallback")
    parser.add_argument("--targets", type=int, default=TARGETS, help="only for the logged fallback")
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
    ticks = args.ticks
    assay_ticks = ASSAY_TICKS if ticks == TOTAL_TICKS else tuple(ticks - 3_750 + 1_000 * i for i in range(4))

    jobs = [job(s, wd, ticks, assay_ticks, RUNS, args.targets) for s in seeds for wd in WORLDS]
    check_jobs = [] if args.seed_list or args.confirm else repro_jobs()
    start = time.time()
    base_rows, arows, crow, carow = [], [], [], []
    with multiprocessing.Pool(min(args.workers, len(jobs) + len(check_jobs))) as workers:
        results = workers.imap(run_seed, check_jobs + jobs)
        for i, (rows, a) in enumerate(results):
            if i < len(check_jobs):
                crow.extend(rows)
                carow.extend(a)
            else:
                base_rows.extend(rows)
                arows.extend(a)
    seconds = time.time() - start

    if check_jobs:
        n, values, bad, expected = check_against_v12(crow, carow, {0, 1})
        ok = bad == 0 and n == expected
        print(f"REPRODUCTION CHECK vs v12 (seeds 0-1; genes fixed at v12's values, still world, v12's assays): "
              f"{n} rows, {values} values, {bad} mismatches -> {'PASS' if ok else 'FAIL'}\n")
        if not ok:
            print("Reproduction check failed: no result is reported.")
            return

    report(base_rows, arows, label, seeds, seconds, ticks, args.targets)

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    stamp = int(time.time())
    for name, rows in (("assays", arows), ("windows", base_rows)):
        if not rows:
            continue
        path = os.path.join(args.out, f"soul_nature_{tag}_{name}_{stamp}.csv")
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n{name}: {path}")


if __name__ == "__main__":
    main()
