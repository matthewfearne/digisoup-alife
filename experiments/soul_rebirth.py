"""Soul inheritance experiment, v14: let evolution choose what crosses death.

Builds on v13 (soul_nature.py) by subclassing, with src/ and earlier scripts unchanged.
Design, checks and predictions are in PREDICTIONS_v14.md, written before this script.

In v1-v13 the soul crossed death and the moment (the working stand-in for consciousness)
never did: that line was a design choice. In v14 a newborn can receive any of three parts
from one dead critter, its past life: the soul (zone values and caution), the memories (its
last events, as many as it kept) and the moment it died with (alarm, contentment, plan goal and ticks left).
How much of each it takes is set by three inherited channel genes, each with a shadow copy
that does nothing:

  c_soul      its zone values and caution, times c_soul
  c_mem       its events, each event's gain times c_mem (event times moved forward by the
              time between the death and the birth, so they keep the age they had at death)
  c_moment    its alarm and contentment times c_moment, and its plan: the same goal, for
              round(ticks left x c_moment) ticks (Python's round: halves go to even)

0 passes nothing of that part, 1 passes it whole. Channel genes are drawn and mutated (sd
0.05, clipped to 0-1) with their own generator, seeded by the seed alone, so v13's gene
draws are unchanged. v13's eight mind genes evolve exactly as in v13.

Amendment (PREDICTIONS_v14.md, after the strength gate): memory size is a gene too. mem_keep
sets how many events a critter keeps, round(10 ** (0.5 + 2.5 u)), 3 to 1,000, with a shadow,
drawn and mutated like the channels with its own generator. v11-v13 kept 20. A newborn
receiving memories keeps the most recent that fit in its own size.

The world keeps the last 300 deaths, as v5 keeps 300 souls; a newborn's past life is one of
them picked with the world's random stream exactly as v5's dead_1 picks its one soul. Its
body and genes still come from its living parent. Starting critters and spawns have no past
life.

With channels fixed at c_soul = 1, c_mem = 0, c_moment = 0 and memory size at 20, v14 makes the same random draws in
the same order as v13's code run with dead_1 and matches it run for run.

Run:
  python experiments/soul_rebirth.py                    # explore seeds 0-29
  python experiments/soul_rebirth.py --confirm          # held-out seeds 10000-10059, once
  python experiments/soul_rebirth.py --seed-list 9999   # smoke test and strength gate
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
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import soul_nature as v13  # noqa: E402  (also imports v12, v11 and v5)
from soul_nature import v12, v11, v5, N_ZONES, GENES, TIME_GENES, WORLDS, gene_value, ci, clear, fmt  # noqa: E402
from soul_moment import zone_of  # noqa: E402
from src.critter import HEIGHT, WIDTH  # noqa: E402

# --- v14: channel genes ------------------------------------------------------------------
CHANNELS = ["c_soul", "c_mem", "c_moment"]
KEEP = "mem_keep"                  # amendment: memory size (events kept) is a gene
ALL_GENES = GENES + CHANNELS + [KEEP]
V13_KEEP = v11.EPI_KEEP            # 20 events: v11-v13's fixed memory size
MUT_SD = v13.MUT_SD
FIXED_V13 = (1.0, 0.0, 0.0)        # channels that make v14 equal v13 with dead_1
STORE_SIZE = v5.POOL_SIZE          # 300 deaths, as v5 keeps 300 souls
LIVE_PRESENT = v12.LIVE_PRESENT    # a feeling at least this strong counts as present

# --- worlds, phases, rebirth assays --------------------------------------------------------
TOTAL_TICKS = v13.TOTAL_TICKS      # 20,000
PHASE_LEN = v13.PHASE_LEN          # phase L = the last 5,000 ticks
ASSAY_TICKS = v13.ASSAY_TICKS      # 16,250, 17,250, 18,250, 19,250
REBIRTHS = 8
RUNS = ["none", "S", "M", "L", "S+M", "S+L", "M+L", "S+M+L", "L_other"]
WINDOWS = [("t1_20", 0, 20), ("t1_50", 0, 50), ("t1_200", 0, 200)]
ASSAY_LEN, BUCKET = v11.ASSAY_LEN, v11.BUCKET   # 200 ticks, buckets of 10
NEWBORN_ENERGY = 150.0
NEWBORN_SPREAD = 10.0              # the newborn appears 0-10 px from the parent
PARENT_MIN_AGE = v11.MIN_AGE       # 100
REMOVED = {"soul": "M+L", "memory": "S+L", "moment": "S+M"}
CHANNEL_OF = {"soul": "c_soul", "memory": "c_mem", "moment": "c_moment"}
GATE_SHARE = 0.25                  # strength gate: a part changes the path for >= 25% of rebirths
WEAK_LIVE = 0.25                   # check 4: under 25% live moments at death = weak moment tests

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(10_000, 10_060)


def clip(u):
    return min(1.0, max(0.0, u))


def keep_value(u):
    """Memory size in events from u in 0-1: 3 to 1,000 events, on a log scale."""
    return round(10 ** (0.5 + 2.5 * u))


def glog(name, u):
    """Reporting units: channels as they are (0-1), memory size in log10 events, mind genes as
    v13 reports them."""
    if name in CHANNELS:
        return u
    if name == KEEP:
        return 0.5 + 2.5 * u
    return v13.gene_log(name, u)


def live_moment(focus_ticks, alarm, content):
    return focus_ticks > 0 or alarm >= LIVE_PRESENT or content >= LIVE_PRESENT


class Critter14(v13.Critter13):
    """v13's critter with three channel genes, and a past life received at birth."""

    def __init__(self, x, y, genome, world, memory=None, caution=0.0):
        super().__init__(x, y, genome, world, memory, caution)
        w = world
        if w.channels == "evolve":
            rng, parent = w.chan_rng, w.parent
            if parent is not None:
                if w.mutate:
                    self.cu = [clip(g + rng.gauss(0.0, MUT_SD)) for g in parent.cu]
                    self.csu = [clip(g + rng.gauss(0.0, MUT_SD)) for g in parent.csu]
                else:
                    self.cu, self.csu = list(parent.cu), list(parent.csu)
            else:                                                  # starting critters and spawns
                self.cu = [rng.random() for _ in CHANNELS]
                self.csu = [rng.random() for _ in CHANNELS]
        else:
            self.cu, self.csu = list(w.channels), None
            if w.chan_draw_check:                                  # channel draws must not touch the world
                for _ in range(2 * len(CHANNELS)):
                    w.chan_rng.random()
        if w.keep_mode == "evolve":                                # amendment: memory size
            rng, parent = w.keep_rng, w.parent
            if parent is not None:
                if w.mutate:
                    self.ku = clip(parent.ku + rng.gauss(0.0, MUT_SD))
                    self.sku = clip(parent.sku + rng.gauss(0.0, MUT_SD))
                else:
                    self.ku, self.sku = parent.ku, parent.sku
            else:
                self.ku, self.sku = rng.random(), rng.random()
            self.epi_keep = keep_value(self.ku)
        else:
            self.ku, self.sku, self.epi_keep = None, None, int(w.keep_mode)
            if w.keep_draw_check:                                  # size draws must not touch the world
                for _ in range(2):
                    w.keep_rng.random()
        if w.parent is not None and w.past is not None:            # a child with a past life
            rec = w.past
            self.receive_soul(rec, self.cu[0])
            self.receive_memory(rec, self.cu[1])
            self.receive_moment(rec, self.cu[2])
            w.win["births_past"] += 1
            w.win["gap_sum"] += w.tick - rec["tick"]

    # --- receiving a past life, each part through its channel ---
    def receive_soul(self, rec, c):
        vals, caution = v5.blend([rec["soul"]])                   # exactly as v5's dead_1 makes it
        if c == 0:
            vals, caution = [0.0] * N_ZONES, 0.0
        elif c != 1:
            vals, caution = [v * c for v in vals], caution * c
        s = self._s()                                              # stored against its own scale
        self.mem = [v / s for v in vals]
        self.caution = caution

    def receive_memory(self, rec, c):
        """The past life's events, moved forward by the gap; only the most recent that fit in
        the newborn's own memory size are kept."""
        gap = self.world.tick - rec["tick"]
        mem = rec["mem"][-self.epi_keep:]
        if c == 0:
            self.episodes = []
        elif c == 1:
            self.episodes = [(z, te + gap, g) for z, te, g in mem]
        else:
            self.episodes = [(z, te + gap, g * c) for z, te, g in mem]

    def learn(self, delta):
        """v13's learn, line for line, with the critter's own memory size in place of v11's
        fixed 20 (the reproduction check covers the copy)."""
        s = self._s()
        z = zone_of(self.x, self.y)
        m = self.mem[z] * s
        m += self.learn_rate * (delta - m)
        self.mem[z] = m / s
        self.hurt = delta < v13.PAIN
        if self.hurt:
            self.caution += v5.CAUTION_GAIN * (1 - self.caution)
        else:
            self.caution *= v5.CAUTION_DECAY
        if delta > v11.BIG_EVENT or delta < -v11.BIG_EVENT:
            self.episodes.append((z, self.world.tick, delta))
            if len(self.episodes) > self.epi_keep:
                del self.episodes[0]
        if delta < v13.PAIN:
            self.alarm += v12.MOOD_JUMP * (1 - self.alarm)
        else:
            self.alarm *= self.mood_decay
        if delta > v12.MEAL:
            self.content += v12.MOOD_JUMP * (1 - self.content)
        else:
            self.content *= self.mood_decay

    def receive_moment(self, rec, c):
        target, ticks, alarm, content = rec["moment"]
        if c == 0:
            self.focus_target, self.focus_ticks, self.alarm, self.content = None, 0, 0.0, 0.0
            return
        n = ticks if c == 1 else round(ticks * c)
        self.focus_target, self.focus_ticks = (target, n) if n > 0 and target is not None else (None, 0)
        self.alarm, self.content = (alarm, content) if c == 1 else (alarm * c, content * c)

    def reproduce(self, critters, per_ud_events=None, ud=None):
        """v13's reproduce; the past life picked for this child is forgotten afterwards, so a
        spawn never receives one."""
        w = self.world
        try:
            super().reproduce(critters, per_ud_events, ud)
        finally:
            w.past = None


# v5's World, spawns and reproduce() build critters through the module name HarshCritter.
v5.HarshCritter = Critter14


class World14(v13.World13):
    def __init__(self, seed, kind="still", mode="evolve", mutate=True, draw_check=False,
                 channels="evolve", chan_draw_check=False, keep="evolve", keep_draw_check=False):
        self.channels = channels if channels == "evolve" else tuple(float(c) for c in channels)
        self.chan_draw_check = chan_draw_check
        self.chan_rng = random.Random(seed * 7_777_777 + 3)        # seed alone: same in both worlds
        self.keep_mode = keep if keep == "evolve" else int(keep)
        self.keep_draw_check = keep_draw_check
        self.keep_rng = random.Random(seed * 3_333_331 + 11)       # amendment: memory size's own generator
        self.past = None
        self.store = deque(maxlen=STORE_SIZE)                      # whole minds, in step with v5's pool
        self._old, self._t, self._recorded = None, 0, True
        super().__init__(seed, kind, mode, mutate, draw_check)
        self.condition = "dead_1"

    # --- the past life: v5's dead_1 pick, from the store of whole minds ---
    def child_soul(self, parent):
        if not self.pool:
            self.past = None
            return None, 0.0
        i = random.sample(range(len(self.pool)), 1)[0]             # v5's _local(1), the same draw
        self.past = self.store[i]
        return None, 0.0                                           # the child takes the parts itself

    # --- the tick ---
    def step(self):
        self._old, self._t, self._recorded = self.critters, self.tick, False
        super().step()
        self._record_deaths()

    def _record_deaths(self):
        """After v5's death loop: store each dead critter's whole mind, in the order v5 put
        their souls in its pool, using the pool's soul (taken at death) itself."""
        if self._recorded:
            return
        self._recorded = True
        alive = {id(c) for c in self.critters}
        dead = [c for c in self._old if id(c) not in alive]
        if not dead:
            return
        n, k = len(self.pool), len(dead)
        assert k <= n
        win = self.win
        for i, c in enumerate(dead):
            if c.cause:
                cause = c.cause
            elif c.dead:
                cause = "predation"
            elif c.age > c.max_age:
                cause = "age"
            else:
                kind = self.zone_kind(zone_of(c.x, c.y))
                cause = "danger" if kind == "toxic" or (kind == "blight" and self.blight_active) else "starved"
            live = live_moment(c.focus_ticks, c.alarm, c.content)
            self.store.append({
                "soul": self.pool[n - k + i], "mem": list(c.episodes),
                "moment": (c.focus_target if c.focus_ticks > 0 else None, c.focus_ticks, c.alarm, c.content),
                "tick": self._t, "cause": cause, "live": live,
            })
            win["dead_n"] += 1
            win["dead_live"] += live
            win["dead_plan"] += c.focus_ticks > 0
            win["dead_alarm_sum"] += c.alarm
            win["dead_content_sum"] += c.content
            win["dead_episodes_sum"] += len(c.episodes)
        assert len(self.store) == len(self.pool)

    def _close_window(self):
        self._record_deaths()                                      # this tick's deaths count in this window
        crit, win = self.critters, self.win
        extra = {}
        for i, g in enumerate(CHANNELS):
            extra["g_" + g] = statistics.fmean(c.cu[i] for c in crit) if crit else ""
            extra["s_" + g] = (statistics.fmean(c.csu[i] for c in crit)
                               if crit and self.channels == "evolve" else "")
        extra["g_" + KEEP] = statistics.fmean(c.ku for c in crit) if crit and self.keep_mode == "evolve" else ""
        extra["s_" + KEEP] = statistics.fmean(c.sku for c in crit) if crit and self.keep_mode == "evolve" else ""
        for k in ("dead_n", "dead_live", "dead_plan", "dead_alarm_sum", "dead_content_sum",
                  "dead_episodes_sum", "births_past", "gap_sum"):
            extra[k] = win[k]
        super()._close_window()
        self.rows[-1].update(extra)


# --- the rebirth test ----------------------------------------------------------------------

def make_newborn(w2, pi, x, y, nb_seed):
    """A newborn of parent pi in world copy w2: the parent's genome and genes (copied, not
    mutated), 150 energy, age 0, a blank mind. Its body draws (max age etc.) come from a
    generator fixed per rebirth, so every run of a rebirth has the same body."""
    p = w2.critters[pi]
    saved = (w2.parent, w2.past, w2.mutate)
    w2.parent, w2.past, w2.mutate = p, None, False
    random.seed(nb_seed)
    try:
        nb = Critter14(x, y, p.genome, w2)
    finally:
        w2.parent, w2.past, w2.mutate = saved
    nb.genome = dict(p.genome)                                     # the base class mutates a given genome
    nb.energy, nb.age = NEWBORN_ENERGY, 0
    return nb


def install(nb, run, rec, other):
    """Blank the newborn's mind, then give it the parts the run names, whole."""
    nb.set_soul(([0.0] * N_ZONES, 0.0))
    nb.set_memory([])
    nb.set_live(v12.BLANK_LIVE)
    for part in run.split("+"):
        if part == "S":
            nb.receive_soul(rec, 1.0)
        elif part == "M":
            nb.receive_memory(rec, 1.0)
        elif part == "L":
            nb.receive_moment(rec, 1.0)
        elif part == "L_other":
            nb.receive_moment(other, 1.0)
        elif part != "none":
            raise ValueError(part)
    return nb


def run_copy(world, stream, prep):
    """Deep-copy the world, add the newborn prep makes, run ASSAY_LEN ticks on chance stream
    `stream`. Returns the newborn's positions after each tick, the tick it died, its energy at
    the end (0 if it died)."""
    w2 = copy.deepcopy(world)
    nb = prep(w2)
    w2.critters.append(nb)
    random.seed(stream)
    path, died = [], None
    for k in range(ASSAY_LEN):
        w2.step()
        path.append((nb.x, nb.y))
        if died is None and nb not in w2.critters:
            died = k + 1
    return path, died, (0.0 if died else nb.energy)


def run_assays(world, seed, rebirths=REBIRTHS, runs=RUNS):
    """All rebirth tests at this tick. Leaves the base world and the global random state as
    it found them."""
    state = random.getstate()
    tick = world.tick
    pick = random.Random(seed * 1_000_003 + tick)
    store = list(world.store)
    alive = [i for i, c in enumerate(world.critters) if not c.dead]
    parents = [i for i in alive if world.critters[i].age >= PARENT_MIN_AGE]
    out = []
    if len(store) < 2 or not parents:
        random.setstate(state)
        return out
    order = ["S+M+L"] + [r for r in runs if r != "S+M+L"]          # the full rebirth on B first
    for n in range(rebirths):
        li = pick.randrange(len(store))
        oi = pick.choice([j for j in range(len(store)) if j != li])
        pi = pick.choice(parents)
        ang, rad = pick.uniform(0.0, 2 * math.pi), pick.uniform(0.0, NEWBORN_SPREAD)
        p = world.critters[pi]
        x = max(0, min(WIDTH, p.x + rad * math.cos(ang)))
        y = max(0, min(HEIGHT, p.y + rad * math.sin(ang)))
        rec, other = store[li], store[oi]
        nb_seed = seed * 100_019 + tick * 103 + n * 11 + 5
        a = seed * 100_003 + tick * 101 + n * 7 + 1
        b = a + 1

        def prep(run):
            return lambda w2: install(make_newborn(w2, pi, x, y, nb_seed), run, rec, other)

        ref, ref_died, ref_e = run_copy(world, a, prep("S+M+L"))
        check, _, _ = run_copy(world, a, prep("S+M+L"))
        exact = int(check == ref)
        goal = rec["moment"][0]
        gx, gy = v5.zone_centre(goal) if goal is not None else (None, None)
        info = {
            "past_cause": rec["cause"], "past_live": int(rec["live"]), "past_plan_ticks": rec["moment"][1],
            "past_goal": "" if goal is None else goal, "past_alarm": rec["moment"][2],
            "past_content": rec["moment"][3], "past_episodes": len(rec["mem"]), "past_gap": tick - rec["tick"],
            "other_live": int(other["live"]), "other_plan_ticks": other["moment"][1],
            "other_goal": "" if other["moment"][0] is None else other["moment"][0],
            "parent_age": p.age, "start_zone": zone_of(x, y),
            "start_goal_d": "" if goal is None else math.hypot(x - gx, y - gy),
            "ref_died": ref_died or "", "ref_energy200": ref_e, "machinery_exact": exact,
        }
        for i, g in enumerate(CHANNELS):
            info["parent_" + g] = p.cu[i]
        full_b = None
        for run in order:
            path, died, energy = run_copy(world, b, prep(run))
            if run == "S+M+L":
                full_b = path
            d = [math.hypot(q[0] - r[0], q[1] - r[1]) for q, r in zip(path, ref)]
            db = [math.hypot(q[0] - r[0], q[1] - r[1]) for q, r in zip(path, full_b)]
            row = {"seed": seed, "tick": tick, "rebirth": n, "run": run}
            for name, lo, hi in WINDOWS:
                row[name] = statistics.fmean(d[lo:hi])
            row["dB1_50"] = statistics.fmean(db[0:50])
            row["energy200"] = energy
            row["died"] = died or ""
            row["dead"] = int(died is not None)
            row["goal_d"] = ("" if goal is None else
                             statistics.fmean(math.hypot(q[0] - gx, q[1] - gy) for q in path[0:50]))
            row.update(info)
            for j in range(ASSAY_LEN // BUCKET):
                row[f"d{j:02d}"] = statistics.fmean(d[j * BUCKET:(j + 1) * BUCKET])
            out.append(row)
    random.setstate(state)
    return out


# --- runs ---------------------------------------------------------------------------------

def run_v13_dead1(job):
    """v13's own code (Critter13, World13) with v5's dead_1 inheritance, for the reproduction
    check. Assays off."""
    v5.HarshCritter = v13.Critter13
    try:
        world = v13.World13(job["seed"], job["kind"])
        world.condition = "dead_1"
        for _ in range(job["ticks"]):
            world.step()
    finally:
        v5.HarshCritter = Critter14
    return world.rows, []


def run_seed(job):
    if job.get("v13"):
        return run_v13_dead1(job)
    world = World14(job["seed"], job["kind"], job["mode"], job["mutate"], job["draw_check"],
                    job["channels"], job["chan_draw_check"], job.get("keep", "evolve"),
                    job.get("keep_draw_check", False))
    arows = []
    for _ in range(job["ticks"]):
        if world.tick in job["assay_ticks"]:
            arows.extend(run_assays(world, job["seed"], job["rebirths"], job["runs"]))
        world.step()
    for r in arows:
        r["world"] = job["kind"]
    return world.rows, arows


def job(seed, kind, ticks=TOTAL_TICKS, assay_ticks=ASSAY_TICKS, rebirths=REBIRTHS, runs=RUNS,
        channels="evolve", chan_draw_check=False, mode="evolve", mutate=True, draw_check=False, v13_ref=False,
        keep="evolve", keep_draw_check=False):
    return {"seed": seed, "kind": kind, "ticks": ticks, "assay_ticks": tuple(assay_ticks),
            "rebirths": rebirths, "runs": list(runs), "channels": channels, "chan_draw_check": chan_draw_check,
            "mode": mode, "mutate": mutate, "draw_check": draw_check, "v13": v13_ref,
            "keep": keep, "keep_draw_check": keep_draw_check}


REPRO_SEEDS, REPRO_TICKS = (0, 1), 3_000


def repro_jobs():
    """v13 with dead_1, v14 with channels 1/0/0 and memory size 20, and the same with channel
    and memory-size draws at every birth: seeds 0 and 1, both worlds, 3,000 ticks, mind genes
    evolving, assays off."""
    out = []
    for flavour in ("v13", "v14", "v14_draws"):
        for s in REPRO_SEEDS:
            for wd in WORLDS:
                out.append(job(s, wd, REPRO_TICKS, (), channels=FIXED_V13,
                               chan_draw_check=flavour == "v14_draws", v13_ref=flavour == "v13",
                               keep=V13_KEEP, keep_draw_check=flavour == "v14_draws"))
    return out


def compare_rows(expected, got):
    """Every column of every expected (v13) row against the matching v14 row. Returns (rows
    compared, values compared, mismatches, rows expected)."""
    mine = {(str(r["seed"]), r["world"], str(r["window"])): r for r in got}
    n = values = bad = 0
    for e in expected:
        r = mine.get((str(e["seed"]), e["world"], str(e["window"])))
        if r is None:
            continue
        n += 1
        for k, v in e.items():
            values += 1
            bad += not v13._same(v, r.get(k, ""))
    return n, values, bad, len(expected)


# --- report --------------------------------------------------------------------------------

def phase_genes(base_rows, ticks):
    """{(seed, world): {"g_x": mean u, "s_x": mean u}} over phase-L windows with critters."""
    lo = ticks - PHASE_LEN
    acc = {}
    for r in base_rows:
        if int(r["tick_end"]) <= lo or r["g_c_soul"] == "":
            continue
        a = acc.setdefault((int(r["seed"]), r["world"]), {})
        for g in ALL_GENES:
            for p in ("g_", "s_"):
                if r[p + g] != "":
                    a.setdefault(p + g, []).append(float(r[p + g]))
    return {k: {kk: statistics.fmean(vv) for kk, vv in v.items()} for k, v in acc.items()}


def gene_diff(pg, world, a, b=None):
    """Per seed, real minus shadow of gene a, or of (a - b), in reporting units."""
    out = []
    for (s, w), m in pg.items():
        if w != world or "s_" + a not in m:
            continue
        ra, sa = glog(a, m["g_" + a]), glog(a, m["s_" + a])
        if b is None:
            out.append(ra - sa)
        else:
            out.append((ra - glog(b, m["g_" + b])) - (sa - glog(b, m["s_" + b])))
    return out


def cross_world(pg, a, prefix="g_"):
    """Per seed, restless minus still of gene a (reporting units)."""
    seeds = sorted({s for s, w in pg if w == "restless"} & {s for s, w in pg if w == "still"})
    out = []
    for s in seeds:
        r, st_ = pg[(s, "restless")], pg[(s, "still")]
        if prefix + a in r and prefix + a in st_:
            out.append(glog(a, r[prefix + a]) - glog(a, st_[prefix + a]))
    return out


def seed_means(arows, measure, keep=None):
    """Per (seed, run) mean of a rebirth measure; both worlds of a seed pooled."""
    acc = {}
    for r in arows:
        if (keep is None or keep(r)) and r[measure] != "":
            acc.setdefault((r["seed"], r["run"]), []).append(float(r[measure]))
    return {k: statistics.fmean(v) for k, v in acc.items()}


def paired(sm, a, b):
    seeds = sorted({s for s, r in sm if r == a} & {s for s, r in sm if r == b})
    return ci([sm[(s, a)] - sm[(s, b)] for s in seeds])


def mean_run(sm, run):
    vals = [v for (s, r), v in sm.items() if r == run]
    return statistics.fmean(vals) if vals else float("nan")


MEASURES = [w for w, _, _ in WINDOWS] + ["dB1_50", "energy200", "dead", "goal_d"]

# (id, label, kind, details, parts whose channels it uses)
PREDICTIONS = [
    ("P1", "souls are passed on: c_soul, real - shadow", "gene", ("c_soul", None, "gt"), ("soul",)),
    ("P2", "moments are shut out: c_moment, real - shadow", "gene", ("c_moment", None, "lt"), ("moment",)),
    ("P3", "the soul crosses death more than the moment: c_soul - c_moment, real - shadow", "gene",
     ("c_soul", "c_moment", "gt"), ("soul", "moment")),
    ("P4", "the soul crosses death more than memories: c_soul - c_mem, real - shadow", "gene",
     ("c_soul", "c_mem", "gt"), ("soul", "memory")),
    ("P5", "souls are passed on less where dangers keep moving: c_soul, restless - still", "cross",
     ("c_soul", "lt"), ("soul",)),
    ("P6", "a past life's soul helps a newborn: energy at tick 200, S - none", "rebirth",
     ("energy200", "S", "none", "gt"), ()),
    ("P7", "a past life's moment harms a newborn: energy at tick 200, L - none", "rebirth",
     ("energy200", "L", "none", "lt"), ()),
    ("P8", "a past life's memories help a newborn: energy at tick 200, M - none", "rebirth",
     ("energy200", "M", "none", "gt"), ()),
]
MOMENT_PREDICTIONS = ("P2", "P3", "P7")


def report(base_rows, arows, label, seeds, seconds, ticks, rebirths):
    worlds = sorted({r["world"] for r in base_rows}, key=WORLDS.index)
    print(f"Soul inheritance v14 (evolution chooses what crosses death), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), worlds {', '.join(worlds)}, {ticks} ticks, phase L = last {PHASE_LEN} ticks, "
          f"{rebirths} rebirths per assay time ({seconds:.0f}s)\n")
    smoke = label == "SMOKE TEST"
    pg = phase_genes(base_rows, ticks)
    keys = {(r["world"], r["seed"], r["tick"], r["rebirth"]) for r in arows}
    print(f"Rebirths: {len(keys)} ({len(keys) / max(1, len(seeds)):.1f} per seed over both worlds)\n")
    sm_all = {m: seed_means(arows, m) for m in MEASURES}
    sm_world = {wd: {m: seed_means([r for r in arows if r["world"] == wd], m) for m in MEASURES} for wd in worlds}
    gate(arows, seeds)
    flags = checks(base_rows, arows, pg, sm_world, worlds, ticks)
    if smoke:
        print("Smoke test: gene results, predictions and rebirth tables are not printed.")
        return
    predictions(pg, sm_all, worlds, flags)
    extras(base_rows, arows, pg, sm_all, sm_world, worlds, ticks)
    observations(base_rows, arows, pg, sm_all, ticks)


def gate(arows, seeds):
    """The strength gate (PREDICTIONS_v14.md): per seed, each part, removed alone from a full
    rebirth, changes the newborn's path in ticks 1-50 for at least 25% of rebirths and moves it
    away from the full rebirth's path on average."""
    print("STRENGTH GATE (per seed; both worlds' rebirths together)")
    for s in seeds:
        rows = [r for r in arows if r["seed"] == s]
        full = {(r["world"], r["tick"], r["rebirth"]): r for r in rows if r["run"] == "S+M+L"}
        parts = []
        for part, run in REMOVED.items():
            sub = [r for r in rows if r["run"] == run]
            if not sub:
                parts.append(f"{part}: no rebirths")
                continue
            changed = sum(1 for r in sub if float(r["dB1_50"]) > 0) / len(sub)
            away = statistics.fmean(float(r["t1_50"]) - float(full[(r["world"], r["tick"], r["rebirth"])]["t1_50"])
                                    for r in sub)
            ok = changed >= GATE_SHARE and away > 0
            parts.append(f"{part}: changes the path for {changed:.0%} of {len(sub)}, moves it {away:+.1f} px"
                         f" -> {'passes' if ok else 'FAILS'}")
        print(f"  seed {s}: " + "; ".join(parts))
    print()


def checks(base_rows, arows, pg, sm_world, worlds, ticks):
    print("MEASURE CHECKS")
    full = [r for r in arows if r["run"] == "S+M+L"]
    exact = [int(r["machinery_exact"]) for r in full]
    m1 = bool(exact) and all(exact)
    print(f"  1 machinery: S+M+L on stream A equals the reference for {sum(exact)} of {len(exact)} rebirths -> "
          f"{'OK' if m1 else 'FAILED'}")
    m2, parts = True, []
    for g in CHANNELS:
        d, h, n = ci(cross_world(pg, g, prefix="s_"))
        ok = n < 2 or clear(d, h, "null")
        m2 &= ok
        parts.append(f"{g} {fmt(d, h)}{'' if ok else ' (!)'}")
    print(f"  2 channel shadows do not tell the worlds apart (restless - still): {'; '.join(parts)} -> "
          f"{'OK' if m2 else 'FLAGGED: P5 unreliable'}")
    matters = {}
    for wd in worlds:
        status = []
        for part, run in REMOVED.items():
            d, h, n = paired(sm_world[wd]["t1_50"], run, "S+M+L")
            ok = (d > 0) if n == 1 else clear(d, h, "gt")
            matters[(wd, part)] = ok
            status.append(f"{part} {fmt(d, h)} px -> {'can matter' if ok else 'CANNOT MATTER'}")
        print(f"  3 each part can matter when it crosses, {wd} (D without it - D full, ticks 1-50): "
              + "; ".join(status))
    lo = ticks - PHASE_LEN
    weak = {}
    for wd in worlds:
        rows = [r for r in base_rows if r["world"] == wd and int(r["tick_end"]) > lo]
        nd = sum(int(r["dead_n"]) for r in rows)
        share = sum(int(r["dead_live"]) for r in rows) / nd if nd else 0.0
        plan = sum(int(r["dead_plan"]) for r in rows) / nd if nd else 0.0
        alarm = sum(float(r["dead_alarm_sum"]) for r in rows) / nd if nd else 0.0
        content = sum(float(r["dead_content_sum"]) for r in rows) / nd if nd else 0.0
        weak[wd] = share < WEAK_LIVE
        print(f"  4 what the dead carry, {wd}, phase L: {nd} deaths, {share:.1%} with a live moment "
              f"({plan:.1%} with a plan; mean alarm {alarm:.3f}, contentment {content:.3f})"
              f" -> {'WEAK: moment predictions are weak tests here' if weak[wd] else 'OK'}")
    selection = {}
    for wd in worlds:
        moved = []
        for g in ALL_GENES:
            d, h, n = ci(gene_diff(pg, wd, g))
            if n >= 2 and (clear(d, h, "gt") or clear(d, h, "lt")):
                moved.append(g)
        selection[wd] = bool(moved)
        print(f"  5 selection acting in {wd}: genes clearly away from their shadows: "
              f"{', '.join(moved) if moved else 'none'} -> {'OK' if moved else 'FLAGGED: no selection seen'}")
    print()
    return {"m1": m1, "m2": m2, "matters": matters, "weak": weak, "selection": selection}


def predictions(pg, sm_all, worlds, flags):
    print("PREDICTIONS (from PREDICTIONS_v14.md; paired by seed, +/- 95% CI)")
    passed = scored = 0
    for pid, lab, kind, det, needs in PREDICTIONS:
        notes = []
        if kind == "gene":
            a, b, rule = det
            parts, oks = [], []
            for wd in worlds:
                d, h, n = ci(gene_diff(pg, wd, a, b))
                oks.append(clear(d, h, rule))
                parts.append(f"{wd} {fmt(d, h)} (n={n})")
            ok, text = all(oks) and len(oks) == 2, "; ".join(parts)
        elif kind == "cross":
            a, rule = det
            d, h, n = ci(cross_world(pg, a))
            ok, text = clear(d, h, rule), f"{fmt(d, h)} (n={n})"
        else:
            measure, a, b, rule = det
            d, h, n = paired(sm_all[measure], a, b)
            ok, text = clear(d, h, rule), f"{fmt(d, h)} energy (n={n})"
        status = "PASS" if ok else "FAIL"
        if kind in ("gene", "cross"):
            if not all(flags["selection"].get(wd, False) for wd in worlds):
                status = "NO SELECTION SEEN (check 5)"
            else:
                cannot = [f"{p} in {wd}" for p in needs for wd in worlds if not flags["matters"].get((wd, p), False)]
                if cannot and kind == "gene":
                    status = f"CANNOT MATTER ({', '.join(cannot)})"
                if kind == "cross" and not flags["m2"]:
                    notes.append("unreliable: check 2 flagged")
        elif not flags["m1"]:
            status = "UNREADABLE (check 1)"
        if pid in MOMENT_PREDICTIONS:
            weak = [wd for wd in worlds if flags["weak"].get(wd)]
            if weak:
                notes.append(f"weak test: few live moments at death in {', '.join(weak)}")
        if status in ("PASS", "FAIL"):
            scored += 1
            passed += status == "PASS"
        print(f"  {pid} {lab}: {text} -> {status}" + (f" [{'; '.join(notes)}]" if notes else ""))
    print(f"\n  {passed} of {scored} scored predictions passed ({len(PREDICTIONS) - scored} not scored).\n")


def extras(base_rows, arows, pg, sm_all, sm_world, worlds, ticks):
    print("PHASE L GENES (mean over seeds; real vs shadow; channels in 0-1, mind genes in v13's units)")
    for wd in worlds:
        print(f"  {wd}:")
        for g in CHANNELS + GENES + [KEEP]:
            rs = [m["g_" + g] for (s, w), m in pg.items() if w == wd and "g_" + g in m]
            ss = [m["s_" + g] for (s, w), m in pg.items() if w == wd and "s_" + g in m]
            if not rs:
                continue
            ru, su = statistics.fmean(rs), statistics.fmean(ss) if ss else float("nan")
            d, h, n = ci(gene_diff(pg, wd, g))
            if g in CHANNELS:
                print(f"    {g:<11} real {ru:9.3f}  shadow {su:9.3f}  real - shadow {fmt(d, h)}")
            elif g == KEEP:
                print(f"    {g:<11} real {keep_value(ru):9d}  shadow {keep_value(su):9d}  "
                      f"real - shadow {fmt(d, h)} log10 events")
            else:
                unit = "log10 ticks" if g in TIME_GENES else ("log10" if g == "learn_soul" else "x")
                print(f"    {g:<11} real {gene_value(g, ru):9.3f}  shadow {gene_value(g, su):9.3f}  "
                      f"real - shadow {fmt(d, h)} {unit}")
    print("  pairs of channels, real - shadow:")
    for wd in worlds:
        parts = []
        for a, b in (("c_soul", "c_moment"), ("c_soul", "c_mem"), ("c_mem", "c_moment")):
            d, h, n = ci(gene_diff(pg, wd, a, b))
            parts.append(f"{a} - {b} {fmt(d, h)}")
        print(f"    {wd}: " + "; ".join(parts))
    print("  restless - still, real: " + "; ".join(
        f"{g} {fmt(*ci(cross_world(pg, g))[:2])}" for g in CHANNELS))

    print("\nGENES OVER TIME (pre-set report; mean u over seeds per 1,000 ticks, real / shadow)")
    for wd in worlds:
        print(f"  {wd}:")
        blocks = {}
        for r in base_rows:
            if r["world"] != wd or r["g_c_soul"] == "":
                continue
            b = (int(r["tick_end"]) - 1) // 1000
            for g in ALL_GENES:
                blocks.setdefault((b, g), [[], []])
                if r["g_" + g] == "":
                    continue
                blocks[(b, g)][0].append(float(r["g_" + g]))
                if r["s_" + g] != "":
                    blocks[(b, g)][1].append(float(r["s_" + g]))
        nb = ticks // 1000
        print("    " + f"{'gene':<11}" + "".join(f"{(b + 1):>11}k" for b in range(0, nb, 2)))
        for g in CHANNELS + GENES + [KEEP]:
            cells = []
            for b in range(0, nb, 2):
                rv, sv = blocks.get((b, g), [[], []])
                cells.append(f"{statistics.fmean(rv):.2f}/{statistics.fmean(sv):.2f}" if rv and sv else "-")
            print("    " + f"{g:<11}" + "".join(f"{c:>12}" for c in cells))

    print("\nREBIRTH RUNS (mean over seeds, both worlds; D in px from the full rebirth's path)")
    print(f"  {'run':<9}" + "".join(f"{m:>11}" for m in MEASURES))
    for run in RUNS:
        print(f"  {run:<9}" + "".join(f"{mean_run(sm_all[m], run):>11.2f}" for m in MEASURES))
    for wd in worlds:
        print(f"  {wd}:")
        for run in RUNS:
            print(f"    {run:<9}" + "".join(f"{mean_run(sm_world[wd][m], run):>11.2f}" for m in MEASURES))

    print("\nWHAT EACH PART DOES TO A NEWBORN (paired by seed, both worlds)")
    for part, alone in (("soul", "S"), ("memory", "M"), ("moment", "L")):
        e = fmt(*paired(sm_all["energy200"], alone, "none")[:2])
        dd = fmt(*paired(sm_all["dead"], alone, "none")[:2])
        rem = fmt(*paired(sm_all["t1_50"], REMOVED[part], "S+M+L")[:2])
        print(f"  {part}: alone vs none, energy {e}, died {dd}; removed from a full rebirth, D ticks 1-50 {rem} px")
    print(f"  all three vs none: energy {fmt(*paired(sm_all['energy200'], 'S+M+L', 'none')[:2])}, "
          f"died {fmt(*paired(sm_all['dead'], 'S+M+L', 'none')[:2])}")
    print(f"  the moment of a different death vs its own: energy "
          f"{fmt(*paired(sm_all['energy200'], 'L_other', 'L')[:2])}")

    print("\nDISTANCE TO THE PAST LIFE'S GOAL, ticks 1-50 (rebirths whose past life had a plan)")
    sm_goal = sm_all["goal_d"]
    print(f"  L {mean_run(sm_goal, 'L'):.1f} px, L_other {mean_run(sm_goal, 'L_other'):.1f}, "
          f"none {mean_run(sm_goal, 'none'):.1f}; L - L_other {fmt(*paired(sm_goal, 'L', 'L_other')[:2])} px; "
          f"L - none {fmt(*paired(sm_goal, 'L', 'none')[:2])} px")

    print("\nPRE-SET SPLITS (P6-P8 and the goal distance by subgroup; reported, not scored)")
    splits = [(f"world {wd}", (lambda wd_: lambda r: r["world"] == wd_)(wd)) for wd in worlds] + [
        ("past life died of age", lambda r: r["past_cause"] == "age"),
        ("past life died to a predator", lambda r: r["past_cause"] == "predation"),
        ("past life died another way", lambda r: r["past_cause"] not in ("age", "predation")),
        ("past life's moment live", lambda r: int(r["past_live"]) == 1),
        ("past life's moment not live", lambda r: int(r["past_live"]) == 0)]
    for lab, keep in splits:
        sub = [r for r in arows if keep(r)]
        nt = len({(r["world"], r["seed"], r["tick"], r["rebirth"]) for r in sub})
        if not sub:
            print(f"  {lab}: no rebirths")
            continue
        se = seed_means(sub, "energy200")
        sg = seed_means(sub, "goal_d")
        parts = [f"{pid} {fmt(*paired(se, spec[1], spec[2])[:2])}"
                 for pid, _, kind, spec, _ in PREDICTIONS if kind == "rebirth"]
        parts.append(f"goal L - L_other {fmt(*paired(sg, 'L', 'L_other')[:2])} px")
        print(f"  {lab} ({nt} rebirths): " + "; ".join(parts))

    lo = ticks - PHASE_LEN
    print("\nBASE RUN, phase L (per world):")
    for wd in worlds:
        rows = [r for r in base_rows if r["world"] == wd and int(r["tick_end"]) > lo]
        pop = statistics.fmean(float(r["population"]) for r in rows) if rows else 0.0
        empty = len({r["seed"] for r in rows if float(r["population"]) == 0})
        births = sum(int(r["births"]) for r in rows)
        bp = sum(int(r["births_past"]) for r in rows)
        gap = sum(float(r["gap_sum"]) for r in rows) / bp if bp else float("nan")
        nd = sum(int(r["dead_n"]) for r in rows) or 1
        cause = {k: sum(int(r["deaths_" + k]) for r in rows) / nd for k in ("age", "predation", "starved", "danger")}
        epi = sum(float(r["dead_episodes_sum"]) for r in rows) / nd
        print(f"  {wd}: population {pop:.1f} (runs with an empty window: {empty}); births {births}, "
              f"{bp / births if births else 0:.1%} with a past life, mean {gap:.0f} ticks after its death; deaths "
              + ", ".join(f"{k} {v:.1%}" for k, v in cause.items()) + f"; events held at death {epi:.1f}")

    memory_split(base_rows, arows, pg, ticks)


# Registered after the explore run (seeds 0-29), before the confirm run; checked on confirm.
OBSERVATIONS = [
    ("O1", "the soul's channel is not selected: c_soul, real - shadow", "gene", ("c_soul", WORLDS, "null")),
    ("O2", "memory's channel is not selected: c_mem, real - shadow", "gene", ("c_mem", WORLDS, "null")),
    ("O3", "the moment's channel is not selected: c_moment, real - shadow", "gene", ("c_moment", WORLDS, "null")),
    ("O4", "memory is made slow, as in v13: tau_mem, real - shadow (log10 ticks)", "gene",
     ("tau_mem", WORLDS, "gt")),
    ("O5", "the mood is made fast where dangers stay put, as in v13: tau_mood, real - shadow (log10 ticks)", "gene",
     ("tau_mood", ("still",), "lt")),
    ("O6", "a past life's soul makes a newborn less likely to die by tick 200: died, S - none", "rebirth",
     ("dead", "S", "none", "lt")),
    ("O7", "a past life's moment sends the newborn towards the past life's goal: distance, L - L_other (px)",
     "rebirth", ("goal_d", "L", "L_other", "lt")),
    ("O8", "the moment alone carries more of the past life's path than soul and memory together: "
           "D ticks 1-50, L - S+M (px)", "rebirth", ("t1_50", "L", "S+M", "lt")),
    ("O9", "memory pulls more where lineages evolved large memories: pull on both, ticks 1-200, large - small (px)",
     "split", ("pull on both, ticks 1-200", "gt")),
    ("O10", "a whole past life neither helps nor harms a newborn: energy at tick 200, S+M+L - none", "rebirth",
     ("energy200", "S+M+L", "none", "null")),
]


def observations(base_rows, arows, pg, sm_all, ticks):
    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions)")
    split = memory_split(base_rows, arows, pg, ticks, quiet=True)
    held = 0
    for oid, lab, kind, det in OBSERVATIONS:
        if kind == "gene":
            g, worlds, rule = det
            parts, oks = [], []
            for wd in worlds:
                d, h, n = ci(gene_diff(pg, wd, g))
                oks.append(clear(d, h, rule))
                parts.append(f"{wd} {fmt(d, h)}")
            ok, text = all(oks), "; ".join(parts)
        elif kind == "rebirth":
            m, a, b, rule = det
            d, h, n = paired(sm_all[m], a, b)
            ok, text = clear(d, h, rule), fmt(d, h)
        else:
            m, rule = det
            if split is None:
                ok, text = False, "too few pairs"
            else:
                dl, hl, _ = ci(split["large"][m])
                ds, hs, _ = ci(split["small"][m])
                d, h = dl - ds, math.sqrt(hl ** 2 + hs ** 2)
                ok, text = clear(d, h, rule), fmt(d, h)
        held += ok
        print(f"  {oid} {lab}: {text} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS)} observations held.")


MEM_PULLS = [("alone", "none", "M"), ("on the soul", "S", "S+M"), ("on the moment", "L", "M+L"),
             ("on both", "S+L", "S+M+L")]


def memory_split(base_rows, arows, pg, ticks, quiet=False):
    """Pre-set report (PREDICTIONS_v14.md, added before explore): memory's results split at the
    median of the seed-world pairs' evolved memory size. Returns {half: {measure: values}}."""
    if not quiet:
        print("\nMEMORY BY EVOLVED MEMORY SIZE (pre-set split at the median over seed-world pairs; "
              "reported, not scored)")
    lo = ticks - PHASE_LEN
    size, death_epi = {}, {}
    for (s, w), m in pg.items():
        if "g_" + KEEP in m:
            size[(s, w)] = 0.5 + 2.5 * m["g_" + KEEP]                 # log10 events at the mean u
    for (s, w) in size:
        rows = [r for r in base_rows if int(r["seed"]) == s and r["world"] == w and int(r["tick_end"]) > lo]
        nd = sum(int(r["dead_n"]) for r in rows)
        death_epi[(s, w)] = sum(float(r["dead_episodes_sum"]) for r in rows) / nd if nd else float("nan")
    acc = {}
    for r in arows:
        acc.setdefault((int(r["seed"]), r["world"]), []).append(r)
    pairs = sorted(k for k in size if k in acc)
    if len(pairs) < 4:
        if not quiet:
            print("  too few seed-world pairs to split")
        return None
    order = sorted(pairs, key=lambda k: size[k])
    half = len(order) // 2
    groups = {"small": order[:half], "large": order[half:]}

    def pair_value(k, kind, *a):
        rows = acc[k]
        by = {}
        for r in rows:
            by.setdefault(r["run"], {})[(r["tick"], r["rebirth"])] = r
        if kind == "pull":
            col, without, with_ = a
            keys = sorted(set(by.get(without, {})) & set(by.get(with_, {})))
            return statistics.fmean(float(by[without][t][col]) - float(by[with_][t][col]) for t in keys)
        if kind == "gate":
            sub = list(by.get(REMOVED["memory"], {}).values())
            return sum(1 for r in sub if float(r["dB1_50"]) > 0) / len(sub)
        if kind == "p8":
            keys = sorted(set(by.get("M", {})) & set(by.get("none", {})))
            return statistics.fmean(float(by["M"][t]["energy200"]) - float(by["none"][t]["energy200"]) for t in keys)
        if kind == "cmem":
            m = pg[k]
            return m["g_c_mem"] - m["s_c_mem"]
        raise ValueError(kind)

    measures = [(f"pull {lab}, ticks {w}", ("pull", col, a, b))
                for lab, a, b in MEM_PULLS for w, col in (("1-50", "t1_50"), ("1-200", "t1_200"))]
    measures += [("share of rebirths where removing memory changes the path (1-50)", ("gate",)),
                 ("P8 energy at tick 200, M - none", ("p8",)),
                 ("c_mem, real - shadow", ("cmem",))]
    vals = {g: {lab: [pair_value(k, *spec) for k in ks] for lab, spec in measures} for g, ks in groups.items()}
    if quiet:
        return vals
    for g, ks in groups.items():
        sizes = [10 ** size[k] for k in ks]
        epis = [death_epi[k] for k in ks if death_epi[k] == death_epi[k]]
        print(f"  {g} half ({len(ks)} pairs): evolved size {min(sizes):.0f}-{max(sizes):.0f} events "
              f"(median {statistics.median(sizes):.0f}); events held at death {statistics.fmean(epis):.1f}")
        for lab, _ in measures:
            d, h, n = ci(vals[g][lab])
            unit = "" if lab.startswith(("share", "c_mem")) else (" energy" if lab.startswith("P8") else " px")
            print(f"    {lab}: {fmt(d, h)}{unit}")
    print("  large - small:")
    for lab in ("pull on both, ticks 1-50", "pull on both, ticks 1-200", "P8 energy at tick 200, M - none",
                "c_mem, real - shadow"):
        dl, hl, _ = ci(vals["large"][lab])
        ds, hs, _ = ci(vals["small"][lab])
        print(f"    {lab}: {fmt(dl - ds, math.sqrt(hl ** 2 + hs ** 2))}")
    print("  (pairs from one seed share starting draws, so these CIs are somewhat too narrow; "
          "the split is by an evolved trait, so it shows association, not cause)")
    return vals


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v14: evolution chooses what crosses death")
    parser.add_argument("--confirm", action="store_true", help="run the held-out seeds 10000-10059 (once)")
    parser.add_argument("--seeds", type=int, default=None, help="use only the first N seeds of the set")
    parser.add_argument("--seed-list", type=str, default=None, help="comma-separated seeds (smoke test only)")
    parser.add_argument("--ticks", type=int, default=TOTAL_TICKS, help="only for the logged fallback")
    parser.add_argument("--rebirths", type=int, default=REBIRTHS, help="only for the logged fallback")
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

    jobs = [job(s, wd, ticks, assay_ticks, args.rebirths) for s in seeds for wd in WORLDS]
    check_jobs = [] if args.seed_list or args.confirm else repro_jobs()
    start = time.time()
    base_rows, arows, checked = [], [], []
    with multiprocessing.Pool(min(args.workers, len(jobs) + len(check_jobs))) as workers:
        results = workers.imap(run_seed, check_jobs + jobs)
        for i, (rows, a) in enumerate(results):
            if i < len(check_jobs):
                checked.append(rows)
            else:
                base_rows.extend(rows)
                arows.extend(a)
    seconds = time.time() - start

    if check_jobs:
        k = len(REPRO_SEEDS) * len(WORLDS)
        ref = [r for rows in checked[:k] for r in rows]
        ok = True
        for name, rows in (("channels 1/0/0", checked[k:2 * k]), ("same, channel and memory-size draws at every birth",
                                                                     checked[2 * k:])):
            n, values, bad, expected = compare_rows(ref, [r for rr in rows for r in rr])
            good = bad == 0 and n == expected
            ok &= good
            print(f"REPRODUCTION CHECK vs v13's code with dead_1 ({name}; seeds 0-1, both worlds, "
                  f"{REPRO_TICKS} ticks, mind genes evolving): {n} rows, {values} values, {bad} mismatches -> "
                  f"{'PASS' if good else 'FAIL'}")
        print()
        if not ok:
            print("Reproduction check failed: no result is reported.")
            return

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if args.seed_list else ("confirm" if args.confirm else "explore")
    stamp = int(time.time())
    for name, rows in (("assays", arows), ("windows", base_rows)):
        if not rows:
            continue
        path = os.path.join(args.out, f"soul_rebirth_{tag}_{name}_{stamp}.csv")
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"{name}: {path}")
    print()

    report(base_rows, arows, label, seeds, seconds, ticks, args.rebirths)


if __name__ == "__main__":
    main()
