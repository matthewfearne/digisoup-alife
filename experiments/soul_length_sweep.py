"""Run-length sweep for the v1 soul experiment (soul_inheritance.py).

Asks what longer lives change: first the new critters' test life (parent life fixed at
300 ticks), then the parents' life (test life fixed at 200 ticks). Uses v1's world and
rules unchanged; only PARENT_TICKS and TEST_TICKS vary.

Run:
  python experiments/soul_length_sweep.py             # 50 seeds per setting, a few minutes
  python experiments/soul_length_sweep.py --seeds 10  # quick look
"""

import argparse
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soul_inheritance as si  # noqa: E402


def run(parent_ticks, test_ticks, seeds):
    si.PARENT_TICKS = parent_ticks
    si.TEST_TICKS = test_ticks
    rows, infos = [], []
    for seed in range(seeds):
        r, i = si.run_seed(seed)
        rows += r
        infos.append(i)

    def mean(world, group, metric):
        return statistics.mean(r[metric] for r in rows if r["world"] == world and r["group"] == group)

    blank_tox = mean("same", "blank", "toxic_ticks")
    single = si.paired(rows, "same", "single", "blank", "toxic_ticks")
    many = si.paired(rows, "same", "many", "blank", "toxic_ticks")
    pattern = si.paired(rows, "same", "single", "scrambled", "toxic_ticks")
    old = si.paired(rows, "changed", "many", "scrambled", "old_spot_ticks")
    print(f"parent {parent_ticks:>5} test {test_ticks:>4} | "
          f"parents met toxic {statistics.mean(i['met_toxic'] for i in infos):4.0%} "
          f"caution {statistics.mean(i['pool_caution'] for i in infos):.2f} "
          f"parent surv {statistics.mean(i['parent_survival'] for i in infos):4.0%} | "
          f"blank toxic {blank_tox:5.2f} "
          f"single {single[0] / blank_tox:+5.0%} many {many[0] / blank_tox:+5.0%} "
          f"single-vs-scrambled {pattern[0]:+.2f}+/-{pattern[1]:.2f} | "
          f"surv blank {mean('same', 'blank', 'survival'):4.0%} many {mean('same', 'many', 'survival'):4.0%} | "
          f"old-spot many-vs-scr {old[0]:+.2f}+/-{old[1]:.2f}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Run-length sweep for the v1 soul experiment")
    parser.add_argument("--seeds", type=int, default=50)
    args = parser.parse_args()
    print("TEST LENGTH (parent phase fixed at 300)")
    for t in (50, 200, 800):
        run(300, t, args.seeds)
    print("\nPARENT LENGTH (test phase fixed at 200)")
    for p in (100, 300, 1000):
        run(p, 200, args.seeds)


if __name__ == "__main__":
    main()
