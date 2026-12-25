"""Soul inheritance experiment, v12: a fair test of the live moment.

Builds on v11 (soul_identity.py) by subclassing, with src/ and earlier scripts unchanged.
Design, strength gate and predictions are in PREDICTIONS_v12.md, written before this script.

v11's live state was a 20-tick focus most critters did not have when tested. v12's live state
is present in nearly every critter and acts on most moves:
  mood   alarm (rises with pain) and contentment (rises with meals), fading over ~30 ticks.
         Alarm raises the chance of steering; when choosing, alarm pushes the critter out of
         its own zone and contentment holds it there. On every move, alarm lengthens its
         stride and contentment shortens it, and alarm ends a plan to stay (added after the
         smoke test, logged in PREDICTIONS_v12.md: as first written, mood acted only at fresh
         decisions, which plans made so rare that it changed no target's path).
  plan   a goal zone (its own or a neighbour) held for PLAN_TICKS: head there, then stay.
         Ends when its ticks run out or on a flinch.
  hurt   this tick's pain flag, as in v11.
Soul and memory are exactly v11's.

With mood weights 0 and plans in v11's form (plan_mode "v11"), v12 makes the same random
draws in the same order as v11 and matches it run for run.

Run:
  python experiments/soul_moment.py                    # explore seeds 0-29
  python experiments/soul_moment.py --confirm          # held-out seeds 8000-8059, once
  python experiments/soul_moment.py --seed-list 9999   # smoke test and strength gate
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
import soul_identity as v11  # noqa: E402  (also imports v5 and points v5.HarshCritter at v11's)
from soul_identity import v5, N_ZONES, PAIN, ZONE_NEIGHBOURS, zone_of  # noqa: E402
from src.critter import HEIGHT, WIDTH  # noqa: E402

TOTAL_TICKS = v11.TOTAL_TICKS

# --- v12: the live moment ---------------------------------------------------------------
MOOD_JUMP = 0.5                    # a pain (alarm) or a meal (contentment) moves it half way to 1
MOOD_DECAY = math.exp(-1 / 30)     # otherwise it fades with a 30-tick time constant
MOOD_STEER = 0.6                   # extra chance of steering at full alarm (x2 by the gate rule)
FLEE = 6.0                         # own zone's value falls by FLEE x alarm when choosing (x2)
SATED = 6.0                        # own zone's value rises by SATED x contentment when choosing
STRIDE = 2.0                       # strides grow by STRIDE x alarm (agitated)  [added after smoke]
SETTLE = 0.75                      # strides shrink by SETTLE x contentment (settled)  [added after smoke]
ALARM_BREAKS = 0.25                # alarm at least this ends a stay plan  [added after smoke]
PLAN_TICKS = 40                    # a plan holds for at most this many ticks
MEAL = v11.BIG_EVENT               # a tick with gain above +2 is a meal
LIVE_PRESENT = 0.05                # a feeling at least this strong counts as present

# --- v12: the replacement test -----------------------------------------------------------
ASSAY_TICKS = v11.ASSAY_TICKS      # 1000, 1250, 2000, 2500
ASSAY_LEN = v11.ASSAY_LEN          # 200
TARGETS = 8
RUNS = ["none", "S", "M", "L", "S+M", "S+L", "M+L", "S+M+L",
        "S+M+L_other", "S+M+Lmood", "S+M+Lplan"]
WINDOWS = [("t1_20", 0, 20), ("t21_50", 20, 50), ("t51_100", 50, 100), ("t101_200", 100, 200),
           ("early", 0, 20), ("late", 20, 200), ("full", 0, 200)]
BUCKET = v11.BUCKET

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(8000, 8060)

_Critter11 = v11.Critter11


class Critter12(_Critter11):
    """v11's critter with a mood and a plan in its live state."""

    def __init__(self, x, y, genome, world, memory=None, caution=0.0):
        super().__init__(x, y, genome, world, memory, caution)
        self.alarm = 0.0
        self.content = 0.0

    # --- the live state, whole and in parts ---
    def get_live(self):
        return self.focus_target, self.focus_ticks, self.hurt, self.alarm, self.content

    def set_live(self, live):
        self.focus_target, self.focus_ticks, self.hurt = live[:3]
        self.alarm, self.content = (live[3], live[4]) if len(live) == 5 else (0.0, 0.0)

    def set_mood(self, alarm, content):
        self.alarm, self.content = alarm, content

    def set_plan(self, target, ticks):
        self.focus_target, self.focus_ticks = target, ticks

    # --- steering ---
    def _choose(self, here):
        w = self.world
        options = [here] + ZONE_NEIGHBOURS[here]
        pull = self._pull(options)
        bonus = w.sated * self.content - w.flee * self.alarm
        if bonus == 0:
            return super()._choose(here)                           # v11 exactly
        s, k = w.scale, w.epi_weight
        vals = {z: self.mem[z] * s + (k * pull[z] if pull is not None else 0.0) for z in options}
        if pull is not None:                                       # memory's effect, as v11 counts it
            soul_best = max(self.mem[z] for z in options)
            soul_tops = {z for z in options if self.mem[z] == soul_best}
            sm_best = max(vals.values())
            if {z for z in options if vals[z] == sm_best} != soul_tops:
                w.win["memory_changed"] += 1
        sm_best = max(vals.values())
        sm_tops = {z for z in options if vals[z] == sm_best}
        vals[here] += bonus
        best = max(vals.values())
        tops = [z for z in options if vals[z] == best]
        if set(tops) != sm_tops:
            w.win["mood_changed"] += 1
        w.win["steer_decisions"] += 1
        return random.choice(tops)

    def move(self, zones):
        if self.dead:
            return
        w = self.world
        start_energy = self.energy
        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])
        factor = 1.0 + w.stride * self.alarm - w.settle * self.content
        if factor != 1.0:                                          # mood sets the stride
            new_dist = max(1, round(move_dist * factor))
            if new_dist != move_dist:
                w.win["stride_changed"] += 1
            move_dist = new_dist
        here = zone_of(self.x, self.y)
        v11_plans = w.plan_mode == "v11"
        if (not v11_plans and self.focus_ticks > 0 and self.focus_target == here
                and w.stride + w.flee > 0 and self.alarm >= ALARM_BREAKS):
            self.focus_target, self.focus_ticks = None, 0          # alarm ends a plan to stay
            w.win["alarm_breaks"] += 1
        if v11_plans and self.focus_ticks > 0 and self.focus_target == here:
            self.focus_target, self.focus_ticks = None, 0          # v11: arrived

        if w.souls_on and self.hurt and random.random() < self.caution:
            angle = random.uniform(0, 2 * math.pi)                 # flinch
            self.x += math.cos(angle) * move_dist * v5.FLINCH_JUMP
            self.y += math.sin(angle) * move_dist * v5.FLINCH_JUMP
            self.focus_target, self.focus_ticks = None, 0
        elif self.focus_ticks > 0:
            if self.focus_target == here:                          # v12 only: staying put
                self._random_step(move_dist)
            else:
                self._head_for(self.focus_target, move_dist)       # heading for the goal
            self.focus_ticks -= 1
            w.win["focus_moves"] += 1
        else:
            p0 = v5.BASE_STEER + v5.CAUTION_STEER * self.caution
            extra = w.mood_steer * self.alarm
            p = p0 if extra == 0 else min(1.0, p0 + extra)
            u = random.random() if w.souls_on else None
            if w.souls_on and u < p:
                if u >= p0:
                    w.win["alarm_steers"] += 1                     # steered only because alarmed
                target = self._choose(here)
                if v11_plans:
                    if target == here:
                        self._random_step(move_dist)
                    else:
                        self._head_for(target, move_dist)
                        if w.focus_len > 1:
                            self.focus_target, self.focus_ticks = target, w.focus_len - 1
                else:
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
        super().learn(delta)                                       # soul and memory, as v11
        if delta < PAIN:
            self.alarm += MOOD_JUMP * (1 - self.alarm)
        else:
            self.alarm *= MOOD_DECAY
        if delta > MEAL:
            self.content += MOOD_JUMP * (1 - self.content)
        else:
            self.content *= MOOD_DECAY


# v5's World, spawns and reproduce() build critters through the module name HarshCritter
# (v11 pointed it at Critter11); pointing it at Critter12 makes every critter a v12 critter.
# Covered by the reproduction checks against v11 and v5.
v5.HarshCritter = Critter12


class World12(v11.World11):
    def __init__(self, seed, epi_weight=v11.EPI_WEIGHT, plan_len=PLAN_TICKS, plan_mode="v12",
                 mood=(MOOD_STEER, FLEE, SATED, STRIDE, SETTLE)):
        self.plan_mode = plan_mode
        self.mood_steer, self.flee, self.sated, self.stride, self.settle = mood
        super().__init__(seed, epi_weight, plan_len)

    def _close_window(self):
        extra = {"mood_changed": self.win["mood_changed"], "alarm_steers": self.win["alarm_steers"],
                 "stride_changed": self.win["stride_changed"], "alarm_breaks": self.win["alarm_breaks"]}
        super()._close_window()
        self.rows[-1].update(extra)


# --- the replacement test -------------------------------------------------------------

BLANK_LIVE = (None, 0, False, 0.0, 0.0)


def install(w2, ti, run, mind, other_live):
    """Replace target ti's mind in world copy w2: blank everything, then put back the parts
    the run keeps."""
    t = w2.critters[ti]
    t.set_soul(([0.0] * N_ZONES, 0.0))
    t.set_memory([])
    t.set_live(BLANK_LIVE)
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
        elif part != "none":
            raise ValueError(part)


def plan_kind(c):
    if c.focus_ticks <= 0:
        return "none"
    return "stay" if c.focus_target == zone_of(c.x, c.y) else "go"


def run_assays(world, seed, targets=TARGETS, runs=RUNS):
    """All replacement tests at this tick. Target, partner and stream choices are made as in
    v11, so with v11's 5 targets they pick the same critters and streams. Leaves the base
    world and the global random state exactly as it found them."""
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
            "plan": plan_kind(tgt), "plan_ticks": tgt.focus_ticks,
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
            out.append(row)
    random.setstate(state)
    return out


def run_seed(job):
    """job = (seed, assays, config, ticks). config keys: epi, plan_len, plan_mode, mood,
    targets."""
    seed, assays, cfg, ticks = job
    world = World12(seed, cfg["epi"], cfg["plan_len"], cfg["plan_mode"], cfg["mood"])
    assay_rows = []
    for _ in range(ticks):
        if assays and world.tick in ASSAY_TICKS:
            assay_rows.extend(run_assays(world, seed, cfg["targets"]))
        world.step()
    return world.rows, assay_rows


def config(mood_mult=1.0):
    return {"epi": v11.EPI_WEIGHT, "plan_len": PLAN_TICKS, "plan_mode": "v12",
            "mood": (MOOD_STEER * mood_mult, FLEE * mood_mult, SATED * mood_mult,
                     STRIDE * mood_mult, min(SETTLE * mood_mult, 0.75)), "targets": TARGETS}


# --- report --------------------------------------------------------------------------

def seed_means(arows, window, keep=None):
    """{(seed, run): mean D over that seed's targets} for one window, optionally only over
    targets for which keep(row) is true."""
    acc = {}
    for r in arows:
        if keep is None or keep(r):
            acc.setdefault((r["seed"], r["run"]), []).append(float(r[window]))
    return {k: statistics.fmean(v) for k, v in acc.items()}


def paired(sm, a, b):
    seeds = sorted({s for s, r in sm if r == a} & {s for s, r in sm if r == b})
    diffs = [sm[(s, a)] - sm[(s, b)] for s in seeds]
    if not diffs:
        return float("nan"), float("nan"), 0
    if len(diffs) == 1:
        return diffs[0], float("nan"), 1
    return statistics.fmean(diffs), 1.96 * statistics.stdev(diffs) / math.sqrt(len(diffs)), len(diffs)


def mean_over_seeds(sm, run):
    vals = [v for (s, r), v in sm.items() if r == run]
    return statistics.fmean(vals) if vals else float("nan")


def identity(sm, run):
    floor, ceil = mean_over_seeds(sm, "none"), mean_over_seeds(sm, "S+M+L")
    return (floor - mean_over_seeds(sm, run)) / (floor - ceil) if floor != ceil else float("nan")


def strength_ratio(sm):
    """Removing the live state vs removing memory from a full mind, ticks 1-20."""
    ceil = mean_over_seeds(sm, "S+M+L")
    live = mean_over_seeds(sm, "S+M") - ceil
    mem = mean_over_seeds(sm, "S+L") - ceil
    return live / mem if mem else float("nan"), live, mem


def clear(d, ci, rule):
    if rule == "null":
        return d - ci <= 0 <= d + ci
    return (d + ci < 0) if rule == "lt" else (d - ci > 0)


# (id, label, kind, details). kind "diff": (window, a, b, rule); "idmin": (window, run, min);
# "fade": (run, early window, late window); "idrange": (window, runs, lo, hi).
PREDICTIONS = [
    ("P1", "the moment carries the individual now: D(L) - D(none), ticks 1-20", "diff",
     ("t1_20", "L", "none", "lt")),
    ("P2", "...and a real share: identity of L, ticks 1-20, at least 0.25", "idmin", ("t1_20", "L", 0.25)),
    ("P3", "the moment fades: identity of L, ticks 101-200, under half of ticks 1-20", "fade",
     ("L", "t1_20", "t101_200")),
    ("P4", "soul + memory hold: identity of S+M, ticks 101-200, at least 0.75", "idmin",
     ("t101_200", "S+M", 0.75)),
    ("P5", "without its moment, not the same one at first: D(S+M) - D(S+M+L), ticks 1-20", "diff",
     ("t1_20", "S+M", "S+M+L", "gt")),
    ("P6", "own moment beats another's: D(S+M+L_other) - D(S+M+L), ticks 1-20", "diff",
     ("t1_20", "S+M+L_other", "S+M+L", "gt")),
    ("P7", "another's moment misleads: D(S+M+L_other) - D(S+M), ticks 1-20", "diff",
     ("t1_20", "S+M+L_other", "S+M", "gt")),
    ("P8", "feelings carry part: D(S+M+Lmood) - D(S+M), ticks 1-20", "diff",
     ("t1_20", "S+M+Lmood", "S+M", "lt")),
    ("P9", "the plan carries part: D(S+M+Lplan) - D(S+M), ticks 1-20", "diff",
     ("t1_20", "S+M+Lplan", "S+M", "lt")),
    ("P10", "soul and memory each carry a real share: identity of S and of M, full, 0.25-0.75", "idrange",
     ("full", ("S", "M"), 0.25, 0.75)),
]
LIVE_PREDICTIONS = {"P1", "P2", "P3", "P5", "P6", "P7", "P8", "P9"}


# Added after the explore run (logged in PREDICTIONS_v12.md): patterns seen on the explore
# seeds, checked on the held-out seeds, not scored as predictions. "drift" is how fast a copy
# strays from the original late in the test: (D at ticks 191-200 - D at ticks 101-110) / 90,
# px per tick. Rules: "lt" / "gt" = clearly below / above 0, "null" = the CI includes 0.
OBSERVATIONS = [
    ("O1", "the moment stops acting: late drift of L - late drift of none", "drift", "L", "none", "null"),
    ("O2", "the soul still acts late: late drift of S - late drift of none", "drift", "S", "none", "lt"),
    ("O3", "memory has stopped acting late too: late drift of M - late drift of none", "drift", "M", "none", "null"),
    ("O4", "the moment alone beats memory alone at first: D(L) - D(M), ticks 1-20", "t1_20", "L", "M", "lt"),
    ("O5", "another's moment is worse than an empty mind at first: D(S+M+L_other) - D(none), ticks 1-20",
     "t1_20", "S+M+L_other", "none", "gt"),
    ("O6", "adding the moment brings a full copy closer over the whole test: D(S+M+L) - D(S+M), full",
     "full", "S+M+L", "S+M", "lt"),
    ("O7", "mood's mark lasts: D(S+M+Lmood) - D(S+M), full", "full", "S+M+Lmood", "S+M", "lt"),
    ("O8", "the plan's mark does not last: D(S+M+Lplan) - D(S+M), full", "full", "S+M+Lplan", "S+M", "null"),
    ("O9", "plan and mood carry alike at first: D(S+M+Lplan) - D(S+M+Lmood), ticks 1-20",
     "t1_20", "S+M+Lplan", "S+M+Lmood", "null"),
    ("O10", "another's moment harms over the whole test: D(S+M+L_other) - D(S+M), full",
     "full", "S+M+L_other", "S+M", "gt"),
]


def add_drift(arows):
    for r in arows:
        r["drift"] = (float(r["d19"]) - float(r["d10"])) / 90


def score(sm_by_window, kind, det):
    """Returns (passed, text)."""
    if kind == "diff":
        window, a, b, rule = det
        d, ci, n = paired(sm_by_window[window], a, b)
        return clear(d, ci, rule), f"{d:+.1f} +/-{ci:.1f} (n={n})"
    if kind == "idmin":
        window, run, lo = det
        v = identity(sm_by_window[window], run)
        return v >= lo, f"{v:.2f}"
    if kind == "fade":
        run, w1, w2 = det
        e, l = identity(sm_by_window[w1], run), identity(sm_by_window[w2], run)
        return l < 0.5 * e, f"{e:.2f} -> {l:.2f}"
    window, runs, lo, hi = det
    vals = [identity(sm_by_window[window], r) for r in runs]
    return all(lo <= v <= hi for v in vals), ", ".join(f"{r} {v:.2f}" for r, v in zip(runs, vals))


SPLITS = [
    ("plan none", lambda r: r["plan"] == "none"),
    ("plan stay", lambda r: r["plan"] == "stay"),
    ("plan go", lambda r: r["plan"] == "go"),
    ("mood present", lambda r: int(r["mood_present"]) == 1),
    ("mood absent", lambda r: int(r["mood_present"]) == 0),
]


def report(base_rows, arows, label, seeds, seconds, cfg):
    add_drift(arows)
    names = [w for w, _, _ in WINDOWS] + ["drift"]
    print(f"Soul inheritance v12 (a fair test of the live moment), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {TOTAL_TICKS} ticks, assays at {', '.join(map(str, ASSAY_TICKS))}, "
          f"{ASSAY_LEN} ticks each ({seconds:.0f}s)")
    ms, fl, sa, st_, se = cfg["mood"]
    print(f"Mood weights: MOOD_STEER {ms}, FLEE {fl}, SATED {sa}, STRIDE {st_}, SETTLE {se}; "
          f"PLAN_TICKS {cfg['plan_len']}; "
          f"{cfg['targets']} targets per assay\n")
    keys = {(r["seed"], r["tick"], r["target"]) for r in arows}
    print(f"Targets: {len(keys)} ({len(keys) / max(1, len(seeds)):.1f} per seed)\n")
    sm = {w: seed_means(arows, w) for w in names}

    show = ["t1_20", "t21_50", "t51_100", "t101_200", "full"]
    smoke = label == "SMOKE TEST"
    if not smoke:
        table(arows, sm, show)

    one = [r for r in arows if r["run"] == "S+M+L"]
    flags = checks(base_rows, arows, sm, one, smoke, seeds)
    if smoke:
        return
    rest(arows, sm, show, names, flags)


def table(arows, sm, show):
    print(f"{'run':<13}" + "".join(f"{'D ' + w:>11}" for w in show) + "".join(f"{'I ' + w:>11}" for w in show)
          + f"{'died%':>8}")
    for run in RUNS:
        died = [1 if r["died"] != "" else 0 for r in arows if r["run"] == run]
        print(f"{run:<13}" + "".join(f"{mean_over_seeds(sm[w], run):>11.1f}" for w in show)
              + "".join(f"{identity(sm[w], run):>11.2f}" for w in show)
              + f"{(statistics.fmean(died) if died else 0):>8.1%}")
    print("\nD = mean px from the original's path. I = identity: 1 = as close as the original carrying on")
    print("(S+M+L), 0 = as far as an empty mind (none). Windows are tick ranges of the 200-tick test.\n")


def part_effect(arows, sm, part):
    """Share of targets whose ticks 1-20 path the part changed, and the part's effect as a
    share of the whole moment's: (D(S+M) - D(S+M+part)) / (D(S+M) - D(S+M+L))."""
    by = {}
    for r in arows:
        by.setdefault((r["seed"], r["tick"], r["target"]), {})[r["run"]] = float(r["t1_20"])
    changed = [abs(d["S+M"] - d[part]) > 1e-9 for d in by.values() if "S+M" in d and part in d]
    whole = mean_over_seeds(sm, "S+M") - mean_over_seeds(sm, "S+M+L")
    eff = mean_over_seeds(sm, "S+M") - mean_over_seeds(sm, part)
    return (statistics.fmean(changed) if changed else 0.0), (eff / whole if whole else float("nan")), eff


def checks(base_rows, arows, sm, one, smoke, seeds):
    print("MEASURE CHECKS")
    exact = [int(r["machinery_exact"]) for r in one]
    m1 = bool(exact) and all(exact)
    print(f"  1 machinery: S+M+L on stream A equals the reference for {sum(exact)} of {len(exact)} targets -> "
          f"{'OK' if m1 else 'FAILED'}")
    d, ci, n = paired(sm["full"], "none", "S+M+L")
    m2 = (d > 0) if n == 1 else (d - ci > 0)
    print(f"  2 a mind matters: D(none) - D(S+M+L), full: {d:+.1f} +/-{ci:.1f} -> "
          f"{'OK' if m2 else 'FLAGGED: P1-P10 unreadable'}")
    present = statistics.fmean(float(r["present"]) for r in one) if one else 0.0
    m3 = present >= 0.90
    print(f"  3 the moment is present: {present:.1%} of targets have a live state (needs 90%) -> "
          f"{'OK' if m3 else 'FLAGGED: live-state predictions are weak tests'}")
    ratio, live, mem = strength_ratio(sm["t1_20"])
    m4 = ratio >= 0.75
    print(f"  4 the moment is comparable to memory: removing it shifts ticks 1-20 by {live:.1f} px, removing")
    print(f"    memory by {mem:.1f} px: ratio {ratio:.2f} (needs 0.75) -> "
          f"{'OK' if m4 else 'FLAGGED: live-state predictions are weak tests'}")
    plans = {k: statistics.fmean(1.0 if r["plan"] == k else 0.0 for r in one) for k in ("none", "stay", "go")}
    print(f"    (plan at start: none {plans['none']:.1%}, stay {plans['stay']:.1%}, go {plans['go']:.1%}; "
          f"mood present {statistics.fmean(float(r['mood_present']) for r in one):.1%}; "
          f"mean alarm {statistics.fmean(float(r['alarm']) for r in one):.3f}, "
          f"contentment {statistics.fmean(float(r['content']) for r in one):.3f})")
    tot = {k: sum(float(r[k]) for r in base_rows) for k in
           ("moves", "focus_moves", "steer_decisions", "mood_changed", "memory_changed", "alarm_steers")}
    mv, dec = tot["moves"] or 1, tot["steer_decisions"] or 1
    print(f"    (base run: plans drove {tot['focus_moves'] / mv:.1%} of moves; {tot['steer_decisions'] / mv:.1%} of "
          f"moves were steering decisions; mood changed {tot['mood_changed'] / dec:.1%} of decisions, memory "
          f"{tot['memory_changed'] / dec:.1%}; alarm caused {tot['alarm_steers'] / dec:.1%} of decisions)")
    sc = sum(float(r.get("stride_changed", 0)) for r in base_rows)
    ab = sum(float(r.get("alarm_breaks", 0)) for r in base_rows)
    print(f"    (base run: mood changed the stride on {sc / mv:.1%} of moves; alarm ended {ab:.0f} stay plans)")
    parts_ok, part_flags = True, {}
    for part in ("S+M+Lmood", "S+M+Lplan"):
        share, rel, eff = part_effect(arows, sm["t1_20"], part)
        ok = share >= 0.25 and eff > 0 and rel >= 0.25     # the part must bring the copy closer
        parts_ok &= ok
        part_flags[part] = ok
        print(f"  5 part {part[5:]}: changed the path of {share:.1%} of targets (needs 25%); carries {rel:.2f} of "
              f"the moment's effect in ticks 1-20 ({eff:+.1f} px; needs 0.25) -> {'OK' if ok else 'FLAGGED'}")
    print()
    if smoke:
        gate = m3 and m4 and parts_ok
        print(f"STRENGTH GATE (seed {seeds[0]}): present {present:.1%}, ratio {ratio:.2f}, parts "
              f"{'OK' if parts_ok else 'FAIL'} -> {'PASS' if gate else 'FAIL'}")
        print("Smoke test: the distance table, predictions, splits and exploratory results are not printed.")
    return m2, m3, m4, part_flags


def rest(arows, sm, show, names, flags):
    m2, m3, m4, part_flags = flags
    print("PREDICTIONS (from PREDICTIONS_v12.md; paired by seed, +/- 95% CI)")
    passed = 0
    for pid, lab, kind, det in PREDICTIONS:
        ok, text = score(sm, kind, det)
        passed += ok
        print(f"  {pid} {lab}: {text} -> {'PASS' if ok else 'FAIL'}")
    print(f"\n  {passed} of {len(PREDICTIONS)} predictions passed.")
    if not m2:
        print("  (Measure check 2 flagged: P1-P10 are reported as unreadable.)")
    if not (m3 and m4):
        print(f"  (Measure check 3 or 4 flagged: {', '.join(sorted(LIVE_PREDICTIONS))} are weak tests.)")
    for part, pid in (("S+M+Lmood", "P8"), ("S+M+Lplan", "P9")):
        if not part_flags[part]:
            print(f"  (Measure check 5 flagged for {part[5:]}: {pid} is a weak test.)")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    held = 0
    for oid, lab, window, a, b, rule in OBSERVATIONS:
        d, ci, n = paired(sm[window], a, b)
        ok = clear(d, ci, rule)
        held += ok
        unit = " px/tick" if window == "drift" else ""
        print(f"  {oid} {lab}: {d:+.3f} +/-{ci:.3f}{unit} -> {'holds' if ok else 'not clear'}" if window == "drift"
              else f"  {oid} {lab}: {d:+.1f} +/-{ci:.1f} -> {'holds' if ok else 'not clear'}")
        _ = unit
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")

    print("\nPRE-SET SPLITS (reported, not scored)")
    for lab, keep in SPLITS:
        sub = [r for r in arows if keep(r)]
        nt = len({(r["seed"], r["tick"], r["target"]) for r in sub})
        if not sub:
            print(f"  {lab}: no targets")
            continue
        ss = {w: seed_means(sub, w, None) for w in names}
        parts = []
        for pid, _, kind, det in PREDICTIONS:
            _, text = score(ss, kind, det)
            parts.append(f"{pid} {text}")
        print(f"  {lab} ({nt} targets): " + "; ".join(parts))

    print("\nEXPLORATORY, not scored")
    print("  identity of each part of the moment, by window:")
    for run in ("L", "S+M+Lmood", "S+M+Lplan", "S+M+L_other", "S+M"):
        print(f"    {run:<13}" + "  ".join(f"{w} {identity(sm[w], run):.2f}" for w in show))
    for lab, a, b in [("S+M+L - S+M (adding the moment)", "S+M+L", "S+M"),
                      ("S+L - S (moment on top of soul)", "S+L", "S"),
                      ("M+L - M (moment on top of memory)", "M+L", "M"),
                      ("S+M+Lplan - S+M+Lmood (plan vs mood)", "S+M+Lplan", "S+M+Lmood")]:
        parts = []
        for w in show:
            d, ci, _ = paired(sm[w], a, b)
            parts.append(f"{w} {d:+.1f} +/-{ci:.1f}")
        print(f"  D({lab}): " + ", ".join(parts))
    print("\n  D over time (mean px, buckets of 10 ticks):")
    for run in ("none", "L", "S", "M", "S+M", "S+M+L_other", "S+M+L"):
        rows = [r for r in arows if r["run"] == run]
        if rows:
            buckets = [statistics.fmean(float(r[f"d{j:02d}"]) for r in rows) for j in range(ASSAY_LEN // BUCKET)]
            print(f"    {run:<12}" + " ".join(f"{x:5.0f}" for x in buckets))


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v12: a fair test of the live moment")
    parser.add_argument("--confirm", action="store_true", help="run the held-out seeds 8000-8059 (once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None, help="comma-separated seeds (smoke test only)")
    parser.add_argument("--mood-mult", type=float, default=1.0,
                        help="strength gate tuning only (seed 9999): multiply the mood weights")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", default=os.path.join(HERE, "results"))
    args = parser.parse_args()

    if args.seed_list:
        seeds, label = [int(s) for s in args.seed_list.split(",")], "SMOKE TEST"
    else:
        if args.mood_mult != 1.0:
            parser.error("--mood-mult is for the strength gate on the smoke seed only")
        seeds = list(CONFIRM_SEEDS if args.confirm else EXPLORE_SEEDS)
        label = "CONFIRM (held-out)" if args.confirm else "EXPLORE"
    if args.seeds:
        seeds = seeds[:args.seeds]
    cfg = config(args.mood_mult)

    if not args.seed_list and not args.confirm:
        # Reproduction check through v11 to v5 on seeds 0 and 1, before any result is read.
        off = {"epi": 0.0, "plan_len": 0, "plan_mode": "v11", "mood": (0.0,) * 5, "targets": TARGETS}
        with multiprocessing.Pool(2) as workers:
            rows = [r for rs, _ in workers.map(run_seed, [(s, False, off, TOTAL_TICKS) for s in (0, 1)])
                    for r in rs]
        n, values, bad, expected = v11.check_against_v5(rows, {0, 1})
        ok = bad == 0 and n == expected
        print(f"REPRODUCTION CHECK vs v5 dead_100 (seeds 0-1; memory, plans and mood off): {n} rows, "
              f"{values} values, {bad} mismatches -> {'PASS' if ok else 'FAIL'}\n")
        if not ok:
            print("Reproduction check failed: no result is reported.")
            return

    start = time.time()
    base_rows, arows = [], []
    jobs = [(s, True, cfg, TOTAL_TICKS) for s in seeds]
    with multiprocessing.Pool(min(args.workers, len(seeds))) as workers:
        for rows, a in workers.imap_unordered(run_seed, jobs):
            base_rows.extend(rows)
            arows.extend(a)
    seconds = time.time() - start

    report(base_rows, arows, label, seeds, seconds, cfg)

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    stamp = int(time.time())
    for name, rows in (("assays", arows), ("windows", base_rows)):
        if not rows:
            continue
        path = os.path.join(args.out, f"soul_moment_{tag}_{name}_{stamp}.csv")
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n{name}: {path}")


if __name__ == "__main__":
    main()
