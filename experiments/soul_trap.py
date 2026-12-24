"""Soul inheritance experiment, v10: is the cold zone a trap, and which kind?

Builds on v9 (soul_evolving.py) and, through it, v5-v8: the same harsh DigiSoup world with
v9's evolving souls (genes w, H, trust and inert shadow copies), extended by subclassing,
with src/ and the earlier scripts unchanged. Design and predictions are in
PREDICTIONS_v10.md, written and committed before this script existed.

v9's `short` world (blight in season 5) with four cold-zone rules, a 2 x 2:

  world    cold sets repro chance   cold free to live in
  harsh    yes                      yes      (v9's short, exactly)
  norepro  no                       yes      (idle trap only)
  costly   yes                      no       (repro trap only)
  plain    no                       no       (neither)

"Not free" means a cold zone charges the normal upkeep, as a fertile zone does. Each world
runs evolving (`_evolve`) and with fixed genes w = 0, H = 0, trust = 1 (`_fixed`).

How the rules are switched, with no new random draws: v5's move() reads the zone once,
through get_zone(), only to apply zone costs. Critter10 notes whether that zone was cold,
reports a cold zone as "fertile" where cold is not free (so the normal upkeep is charged),
and after the move sets repro chance where v5's line was skipped (`costly`) or puts it
back where it must not change (`norepro`).

harsh_evolve and harsh_fixed are v9's short_evolve and short_fixed, so explore runs check
every row of them against v9's explore CSV before printing any result.

Run:
  python experiments/soul_trap.py --seed-list 9999   # smoke test: timing only, no results
  python experiments/soul_trap.py                    # explore seeds 0-29
  python experiments/soul_trap.py --confirm          # held-out seeds 6000-6059, once
"""

import argparse
import csv
import math
import multiprocessing
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import soul_evolving as v9  # noqa: E402
from soul_evolving import GENES, TICKS, WINDOW  # noqa: E402

PHASES = v9.PHASES

# --- v10: cold-zone rules -----------------------------------------------------------------
RULES = {               # world: (cold sets repro chance, cold free to live in)
    "harsh": (True, True),
    "norepro": (False, True),
    "costly": (True, False),
    "plain": (False, False),
}
WORLDS = tuple(RULES)
CONDITIONS = [f"{w}_{m}" for w in WORLDS for m in ("evolve", "fixed")]
V9_TWINS = {"harsh_evolve": "short_evolve", "harsh_fixed": "short_fixed"}
V9_EXPLORE_CSV = os.path.join(HERE, "results", "soul_evolving_explore_1798090763.csv")

EXPLORE_SEEDS = range(0, 30)
CONFIRM_SEEDS = range(6000, 6060)

_V9_CRITTER = v9.Critter9


class Critter10(_V9_CRITTER):
    """v9's Critter9 under a cold-zone rule. Draws no random numbers of its own."""

    cold_mark = False      # repro chance has been set by a cold zone (own or inherited)
    _in_cold = False

    def get_zone(self, zones):
        zone = super().get_zone(zones)
        self._in_cold = zone == "cold"
        if self._in_cold and not self.world.cold_free:
            return "fertile"                      # charged the normal upkeep, nothing else
        return zone

    def move(self, zones):
        self._in_cold = False
        before = self.genome["repro_chance"]
        super().move(zones)
        if self._in_cold:
            if self.world.cold_repro:
                # v5's line, which was skipped above if cold was reported as fertile
                self.genome["repro_chance"] = 0.05 * self.genome["temp_tol"]
                self.cold_mark = True
            else:
                self.genome["repro_chance"] = before

    def reproduce(self, critters, per_ud_events=None, ud=None):
        n = len(critters)
        super().reproduce(critters, per_ud_events, ud)
        if len(critters) > n:
            critters[-1].cold_mark = self.cold_mark


# v9's World9.__init__, step() and Critter9.reproduce build critters through the module
# name Critter9 (starting critters, spontaneous spawns, children). v10 points that name at
# Critter10 so every critter in a v10 world follows the cold rule. This changes no random
# draw; harsh worlds are still checked row for row against v9's CSV.
v9.Critter9 = Critter10


class World10(v9.World9):
    """v9's short world with heritable genes, under one of four cold-zone rules."""

    def __init__(self, seed, condition, rule=None):
        world, mode = condition.rsplit("_", 1)
        if world not in RULES or mode not in ("evolve", "fixed"):
            raise ValueError(condition)
        super().__init__(seed, f"short_{mode}")          # v9's short world, exactly
        self.condition = condition                       # the label written to every row
        self.world_name = world
        # `rule` overrides the world's rule (base checks only)
        self.cold_repro, self.cold_free = RULES[rule or world]

    def _close_window(self):
        super()._close_window()
        row = self.rows[-1]
        if self.critters:
            row["repro_mean"] = statistics.mean(c.genome["repro_chance"] for c in self.critters)
            row["cold_touched"] = sum(c.cold_mark for c in self.critters) / len(self.critters)
        else:
            row["repro_mean"] = row["cold_touched"] = ""
        for name in GENES:
            g, s = row["gene_" + name], row["shadow_" + name]
            row["shift_" + name] = "" if g == "" else g - s


# --- experiment ----------------------------------------------------------------------------

def run_world(job):
    seed, condition, ticks = job
    start = time.time()
    world = World10(seed, condition)
    for _ in range(ticks):
        world.step()
    return seed, condition, world.rows, time.time() - start


def phase_means(rows, metric, phase):
    return v9.phase_means(rows, metric, phase)


def paired(rows, phase, terms):
    """Paired by seed: sum of sign x phase mean of (metric, condition) over the terms.
    Returns mean and 95% CI half-width over seeds."""
    pms = [(sign, phase_means(rows, m, phase), c) for sign, m, c in terms]
    seeds = None
    for _, pm, c in pms:
        have = {s for s, cc in pm if cc == c}
        seeds = have if seeds is None else seeds & have
    seeds = sorted(seeds or ())
    vals = [sum(sign * pm[(s, c)] for sign, pm, c in pms) for s in seeds]
    if len(vals) < 2:
        return float("nan"), float("nan")
    return statistics.mean(vals), 1.96 * statistics.stdev(vals) / math.sqrt(len(vals))


def diff(m, ca, cb, mb=None):
    return [(1, m, ca), (-1, mb or m, cb)]


def diff_of_diffs(m, a1, a2, b1, b2):
    """(m[a1] - m[a2]) - (m[b1] - m[b2])"""
    return [(1, m, a1), (-1, m, a2), (-1, m, b1), (1, m, b2)]


# (id, label, terms, rule), all phase L, paired by seed. P1 is a threshold, scored apart.
P1_THRESHOLD = 0.9
PREDICTIONS = [
    ("P2", "norepro_evolve: H - shadow H", [(1, "shift_H", "norepro_evolve")], "lt"),
    ("P3", "norepro_evolve: w - shadow w", [(1, "shift_w", "norepro_evolve")], "gt"),
    ("P4", "H shift: costly_evolve - harsh_evolve", diff("shift_H", "costly_evolve", "harsh_evolve"), "gt"),
    ("P5", "trust shift: costly_evolve - harsh_evolve",
     diff("shift_trust", "costly_evolve", "harsh_evolve"), "gt"),
    ("P6", "H shift: plain_evolve - harsh_evolve", diff("shift_H", "plain_evolve", "harsh_evolve"), "gt"),
    ("P7", "births (evolve - fixed): norepro - costly",
     diff_of_diffs("births", "norepro_evolve", "norepro_fixed", "costly_evolve", "costly_fixed"), "gt"),
    ("P8", "norepro: cold-zone rate, evolve - fixed", diff("cold_rate", "norepro_evolve", "norepro_fixed"), "lt"),
]
CROSS_WORLD_PREDICTIONS = {"P4": "H", "P5": "trust", "P6": "H"}   # the shadow gene each one uses

# Added after the explore run (logged in PREDICTIONS_v10.md): patterns seen on the explore
# seeds, checked on the held-out seeds. Not scored as predictions. Same form as PREDICTIONS.
OBSERVATIONS = [
    ("O1", "harsh_evolve: H shift", [(1, "shift_H", "harsh_evolve")], "lt"),
    ("O2", "harsh_evolve: trust shift", [(1, "shift_trust", "harsh_evolve")], "lt"),
    ("O3", "costly_evolve: H shift", [(1, "shift_H", "costly_evolve")], "lt"),
    ("O4", "plain_evolve: w shift", [(1, "shift_w", "plain_evolve")], "gt"),
    ("O5", "costly_evolve: w shift", [(1, "shift_w", "costly_evolve")], "gt"),
    ("O6", "harsh: cold-zone rate, evolve - fixed", diff("cold_rate", "harsh_evolve", "harsh_fixed"), "lt"),
    ("O7", "harsh: eaten, evolve - fixed", diff("deaths_predation", "harsh_evolve", "harsh_fixed"), "gt"),
    ("O8", "harsh: repro chance, evolve - fixed", diff("repro_mean", "harsh_evolve", "harsh_fixed"), "gt"),
    ("O9", "births: norepro_fixed - harsh_fixed", diff("births", "norepro_fixed", "harsh_fixed"), "gt"),
    ("O10", "plain: eaten, evolve - fixed", diff("deaths_predation", "plain_evolve", "plain_fixed"), "lt"),
]
# O11 (a count, no CI): fewer evolving runs than fixed runs have a window with no critters.

EXPLORATORY = (
    [(f"{w}_evolve: {g} shift (gene - shadow)", [(1, f"shift_{g}", f"{w}_evolve")])
     for w in WORLDS for g in GENES]
    + [(f"{w}: {m}, evolve - fixed", diff(m, f"{w}_evolve", f"{w}_fixed"))
       for w in WORLDS for m in ("population", "births", "deaths_predation", "deaths_starved",
                                 "deaths_age", "cold_rate", "food", "repro_mean")]
    + [("births: norepro_fixed - harsh_fixed", diff("births", "norepro_fixed", "harsh_fixed")),
       ("cold_touched: costly_evolve", [(1, "cold_touched", "costly_evolve")]),
       ("cold_touched: costly_fixed", [(1, "cold_touched", "costly_fixed")])]
)


def check_against_v9(rows):
    """harsh_evolve / harsh_fixed rows must equal v9's short_evolve / short_fixed rows in
    every column v9 wrote except the condition name."""
    if not os.path.exists(V9_EXPLORE_CSV):
        return False, f"v9 explore CSV not found: {V9_EXPLORE_CSV}"
    with open(V9_EXPLORE_CSV, newline="") as f:
        ref_rows = list(csv.DictReader(f))
    cols = [k for k in ref_rows[0].keys() if k != "condition"]
    ref = {(r["seed"], r["condition"], r["window"]): r for r in ref_rows}
    checked = values = 0
    problems = []
    for r in rows:
        if r["condition"] not in V9_TWINS:
            continue
        key = (str(r["seed"]), V9_TWINS[r["condition"]], str(r["window"]))
        if key not in ref:
            problems.append(f"no v9 row for seed {r['seed']} {key[1]} window {r['window']}")
            continue
        checked += 1
        for k in cols:
            values += 1
            mine = r.get(k, "")
            if str(mine) != ref[key][k]:
                problems.append(f"seed {r['seed']} {r['condition']} window {r['window']} {k}: "
                                f"v10 {mine!r} v9 {ref[key][k]!r}")
    if checked == 0:
        return False, "no rows to check"
    if problems:
        return False, f"{len(problems)} mismatches, first: " + "; ".join(problems[:5])
    return True, f"{checked} rows, {values} values equal to v9's"


def _mean(pm, cond):
    vals = [v for (s, c), v in pm.items() if c == cond]
    return statistics.mean(vals) if vals else float("nan")


def empty_windows(rows):
    """Per (seed, condition): share of windows with zero mean population."""
    out = {}
    for r in rows:
        key = (r["seed"], r["condition"])
        n, z = out.get(key, (0, 0))
        out[key] = (n + 1, z + (float(r["population"]) == 0.0))
    return {k: z / n for k, (n, z) in out.items()}


def report(rows, label, seeds, seconds, conditions, ticks):
    lo, hi = PHASES["L"]
    print(f"Soul inheritance v10 (cold-zone trap test, evolving souls), {label}: seeds {seeds[0]}-{seeds[-1]} "
          f"({len(seeds)}), {ticks} ticks, phase L = ticks {lo}-{hi - 1} ({seconds:.0f}s)\n")
    cols = [("shift_w", "w shift", "{:+.3f}"), ("shift_H", "H shift", "{:+.2f}"),
            ("shift_trust", "tr shift", "{:+.3f}"), ("population", "pop", "{:.1f}"),
            ("births", "births", "{:.1f}"), ("cold_rate", "cold%", "{:.1%}"),
            ("repro_mean", "repro", "{:.4f}"), ("cold_touched", "touched", "{:.1%}"),
            ("food", "food", "{:.0f}"), ("blight_hit_rate", "bl hit%", "{:.2%}")]
    pms = {m: phase_means(rows, m, "L") for m, _, _ in cols}
    print(f"{'condition':<18}" + "".join(f"{lab:>10}" for _, lab, _ in cols))
    for cond in conditions:
        cells = []
        for m, _, fmt in cols:
            v = _mean(pms[m], cond)
            cells.append("-" if math.isnan(v) else fmt.format(v))
        print(f"{cond:<18}" + "".join(f"{x:>10}" for x in cells))
    print("\nPhase-L means. A gene's shift is its mean minus its inert shadow's mean in the same run.")
    print("repro = mean repro chance of living critters; touched = share whose repro chance a cold zone has set.\n")

    print("Gene means over time (evolving worlds; means over seeds, every 2,000 ticks):")
    marks = list(range(2000, ticks + 1, 2000))
    for cond in [c for c in conditions if c.endswith("_evolve")]:
        for g in GENES:
            series = []
            for t in marks:
                vals = [float(r["gene_" + g]) for r in rows
                        if r["condition"] == cond and r["tick_end"] == t and r["gene_" + g] != ""]
                series.append(f"{statistics.mean(vals):.2f}" if vals else "  - ")
            print(f"  {cond:<16} {g:<6}" + " ".join(f"{x:>5}" for x in series))
    print()

    if set(conditions) != set(CONDITIONS):
        print("(Not every condition was run, so the predictions are not checked.)")
        return

    print("MEASURE CHECK (from PREDICTIONS_v10.md, not a prediction): shadow genes should not differ between worlds")
    flagged = set()
    for g in GENES:
        for other in ("norepro_evolve", "costly_evolve", "plain_evolve"):
            d, ci = paired(rows, "L", diff(f"shadow_{g}", "harsh_evolve", other))
            ok = (d - ci) <= 0 <= (d + ci)
            if not ok:
                flagged.add(g)
            print(f"  shadow {g}: harsh_evolve - {other}: {d:+.4f} +/-{ci:.4f} -> {'OK' if ok else 'FLAGGED'}")
    if flagged:
        print(f"  Flagged shadow genes: {', '.join(sorted(flagged))}. Cross-world predictions on those genes "
              "are reported as unreliable.")

    print("\nMANIPULATION CHECK (not a prediction): cold zones stop being a refuge where they are costly")
    d, ci = paired(rows, "L", diff("cold_rate", "costly_fixed", "harsh_fixed"))
    manip_ok = d + ci < 0
    print(f"  cold-zone rate: costly_fixed - harsh_fixed: {d:+.4f} +/-{ci:.4f} -> {'OK' if manip_ok else 'FAILED'}")
    if not manip_ok:
        print("  The cold change didn't take: the run is not interpreted.")

    print("\nPREDICTIONS (from PREDICTIONS_v10.md; phase L, paired by seed, +/- 95% CI)")
    passed = 0
    touched = phase_means(rows, "cold_touched", "L")
    p1_vals = {c: _mean(touched, c) for c in ("harsh_evolve", "harsh_fixed")}
    ok = all(v >= P1_THRESHOLD for v in p1_vals.values())
    passed += ok
    print(f"  P1 cold_touched >= {P1_THRESHOLD} in both harsh worlds: "
          + ", ".join(f"{c} {v:.3f}" for c, v in p1_vals.items()) + f" -> {'PASS' if ok else 'FAIL'}")
    for pid, lab, terms, rule in PREDICTIONS:
        d, ci = paired(rows, "L", terms)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        passed += ok
        note = ""
        if pid in CROSS_WORLD_PREDICTIONS and CROSS_WORLD_PREDICTIONS[pid] in flagged:
            note = " (unreliable: measure check flagged this gene)"
        print(f"  {pid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'PASS' if ok else 'FAIL'}{note}")
    print(f"\n  {passed} of {len(PREDICTIONS) + 1} predictions passed.")

    print("\nOBSERVATIONS from the explore run, checked here (not scored as predictions; phase L)")
    held = 0
    for oid, lab, terms, rule in OBSERVATIONS:
        d, ci = paired(rows, "L", terms)
        ok = (d - ci > 0) if rule == "gt" else (d + ci < 0)
        held += ok
        print(f"  {oid} {lab}: {d:+.5f} +/-{ci:.5f} -> {'holds' if ok else 'not clear'}")
    empty = empty_windows(rows)
    crashed = lambda mode: sum(1 for (s, c), v in empty.items() if c.endswith(mode) and v > 0)  # noqa: E731
    n_evolve, n_fixed = crashed("_evolve"), crashed("_fixed")
    ok = n_evolve < n_fixed
    held += ok
    print(f"  O11 runs with a window of no critters, all evolving vs all fixed (a count, no CI): "
          f"{n_evolve} vs {n_fixed} -> {'holds' if ok else 'not clear'}")
    print(f"\n  {held} of {len(OBSERVATIONS) + 1} observations held.")

    print("\n  Births, deaths, cold-zone use and food left, phase-L means per window:")
    stats = {m: phase_means(rows, m, "L") for m in ("births", "deaths_predation", "deaths_starved",
                                                     "deaths_age", "deaths_danger", "cold_rate", "food")}
    for cond in conditions:
        mean = lambda m: _mean(stats[m], cond)  # noqa: E731
        print(f"    {cond:<16} births {mean('births'):5.1f}  eaten {mean('deaths_predation'):4.1f}  "
              f"starved {mean('deaths_starved'):4.1f}  old age {mean('deaths_age'):4.1f}  "
              f"danger {mean('deaths_danger'):4.2f}  cold {mean('cold_rate'):.1%}  food left {mean('food'):5.0f}")
    empty = empty_windows(rows)
    print("\n  Runs with a window of no critters, per condition: "
          + ", ".join(f"{c} {sum(1 for (s, cc), v in empty.items() if cc == c and v > 0)}" for c in conditions))

    print("\nEXPLORATORY, not scored (phase L)")
    for lab, terms in EXPLORATORY:
        d, ci = paired(rows, "L", terms)
        print(f"  {lab}: {d:+.5f} +/-{ci:.5f}")


def main():
    parser = argparse.ArgumentParser(description="Soul inheritance v10: the cold-zone trap")
    parser.add_argument("--confirm", action="store_true",
                        help="run the held-out seeds 6000-6059 (do this once)")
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
        for seed, cond, world_rows, secs in workers.imap_unordered(run_world, jobs):
            rows.extend(world_rows)
            timings.append((seed, cond, secs))
    seconds = time.time() - start

    os.makedirs(args.out, exist_ok=True)
    tag = "smoke" if smoke else ("confirm" if args.confirm else "explore")
    path = os.path.join(args.out, f"soul_trap_{tag}_{int(time.time())}.csv")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    empty = empty_windows(rows)
    if smoke:
        # Blind: timing and the share of windows with no critters, no results.
        print(f"Soul inheritance v10 SMOKE TEST, seeds {seeds}: {len(jobs)} worlds in {seconds:.0f}s wall time\n")
        for seed, cond, secs in sorted(timings):
            e = empty.get((seed, cond), 0.0)
            print(f"  seed {seed} {cond:<16} {secs:7.1f}s  windows with no critters {e:.1%}")
        per_seed = sum(t[2] for t in timings) / len(seeds)
        print(f"\n  {per_seed:.0f}s of one core per seed (all conditions); the shrink rule triggers above 1200s.")
        bad = [c for (s, c), e in empty.items() if c.split("_")[0] in ("costly", "plain") and e > 0.1]
        print("  Cold-upkeep fallback (a costly or plain run empty for more than a tenth of its windows): "
              + (f"TRIGGERED by {', '.join(sorted(set(bad)))}" if bad else "not triggered"))
        print(f"\nPer-window results (not to be read before the explore run): {path}")
        return

    if not args.confirm and any(c in V9_TWINS for c in conditions):
        ok, msg = check_against_v9(rows)
        print(f"REPRODUCTION CHECK against v9's explore CSV: {'PASS' if ok else 'FAIL'} ({msg})\n")
        if not ok:
            print("Stopping before any result is printed. Fix the code; change nothing else.")
            print(f"Per-window results: {path}")
            sys.exit(1)

    report(rows, label, seeds, seconds, conditions, TICKS)
    print(f"\nPer-window results: {path}")


if __name__ == "__main__":
    main()
