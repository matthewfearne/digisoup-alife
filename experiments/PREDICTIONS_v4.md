# Soul inheritance v4: predictions

Written 2026-12-21, before v4 (`soul_fullsim.py`) produced any results. Smoke
tests on seed 9999, outside both seed sets, are used only to check that the code
runs and to time it.

## What v4 is

The soul now lives inside the main DigiSoup-ALife sim (`src/simulation.py` with
`src/critter.py`, the loop `main.py` runs). Critters keep all their original rules:
random-walk movement scaled by wanderlust, hot and cold zone costs, food in fertile
zones, predation below 100 energy, sharing above 200, reproduction with a mutating
genome and the 600 population cap, spontaneous spawns, and the 12 behaviour types.

Added on top:

- **A toxic zone.** One of the 25 zones drains 2 energy per tick. Halfway through the
  run (tick 1500 of 3000) it becomes fertile and a different zone turns toxic.
- **A soul per critter.** Memory of each of the 25 zones, learned from the energy
  that zone gave or took each tick (zone costs, toxic damage and food eaten, but not
  reproduction, sharing or predation), and caution, which rises with pain. Memories
  fade at 0.001 per tick, the sweet spot from v3.
- **Soul-driven movement.** Each tick a critter may steer toward the best-remembered
  neighbouring zone (more often when cautious), may flinch away after a painful tick
  (with probability equal to its caution), and otherwise random-walks as before.

Food lookup uses a spatial grid for speed, with the same eating rule (every food
item within eat range is eaten, +40 each). Storms are scheduled every 50,000 ticks
in the original and so never occur in a 3000-tick run.

## Conditions (each a separate run, paired by seed)

| Condition | Souls | How a newborn gets its soul |
| --- | --- | --- |
| `no_soul` | Off | Original movement, no learning (reference: DigiSoup as it was, plus the toxic zone) |
| `blank` | On | Every critter starts blank and learns only in its own life |
| `parent` | On | A child inherits its parent's soul at birth |
| `tendency_only` | On | A child inherits its parent's caution only |
| `reincarnated` | On | A child gets the soul of one recently dead critter (pool of the last 300 deaths) |
| `reincarnated_many` | On | A child gets the average of 5 recently dead souls |
| `other_world` | On | A child gets a dead soul from a parallel run in a different world |

The starting population and spontaneous spawns are blank in every condition.

## Phases

- A: ticks 500-1499 (settled, before the change)
- B: ticks 1500-1999 (just after the change)
- C: ticks 2000-2999 (late after the change)

## Rules

Explore on seeds 0-19. Log any design change below before confirming. Run held-out
seeds 1000-1039 once with `--confirm` and report the result whatever it is.
"Clear" means the paired 95% confidence interval excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | Inheriting a parent's soul cuts time in the toxic zone, even in the messy world. | Phase A: `parent` has a clearly lower toxic rate (share of critter-ticks in the toxic zone) than `blank`. |
| P2 | Reincarnation from the dead works too. | Phase A: `reincarnated` has a clearly lower toxic rate than `blank`. |
| P3 | A real soul beats a soul from another world. | Phase A: `parent` has a clearly lower toxic rate than `other_world`. |
| P4 | Inherited souls leave critters better fed. | Phase A: `parent` has clearly higher mean energy than `blank`. |
| P5 | Right after the change, inherited fear makes lineages avoid the now-safe old spot. | Phase B: `parent` has a clearly lower old-spot rate than `blank`. |
| P6 | With light forgetting, that avoidance fades within a few generations. | Phase C: `parent`'s old-spot rate is not clearly lower than `blank`'s. |
| P7 | Souls change the culture: steering toward food means more critters above the sharing threshold. | Phase A: the share of sharing types (giver, taker, balancer, defender) is clearly higher in `parent` than in `blank`. |
| - | Exploratory, no prediction: what souls do to DigiSoup at all (`no_soul` versus `blank`), the flinch reflex (`tendency_only`), the blend (`reincarnated_many`), population and causes of death. | Reported, not scored. |

## Found in the smoke test (seed 9999), before the explore run

- **Bug fixed: the learning signal.** The first version learned from a critter's raw
  energy change across move and eat. In this sim, neighbours share energy that can push
  a critter past the 300 cap, and `eat()` then clips it back to 300, so the raw change
  counted crowding as pain. Souls learned that busy fertile zones were worse than the
  empty toxic zone. The code now learns from exactly what the design above says: zone
  cost, toxic damage and +40 per food item eaten. No prediction was changed.
- **Property of the sim, not changed.** Sharing creates energy: above 200 energy a giver
  hands over 10 for a cost of 1, and other types 5 for 0.5. Within about 500 ticks the
  population sits at the 600 cap, mean energy is near 300, almost every critter is a
  sharing type, and nobody starves or is eaten; deaths are from old age. The design keeps
  DigiSoup's rules as they are, so this stays. It means P4 (energy) and P7 (sharing types)
  are unlikely to show an effect, and toxic damage costs little because neighbours top
  each other up. The predictions are left as written.
- Run time is about 40-75 s per world, 8 worlds per seed (7 conditions plus the donor run).

## Changes after the explore run

**Explore result (seeds 0-19): 1 of 7 passed.** P6 passed only because there was no effect
to fade. No design or prediction change was made. Inherited souls clearly carried more fear
and caution than blank ones, but behaviour did not change: learning within one life already
cut time in the toxic zone from 0.87% (`no_soul`) to 0.12% (`blank`), leaving almost nothing
for inheritance to improve. Inherited souls also left critters slightly worse fed.

The report gained a second scored section, **observations from the explore run, re-tested
on the held-out seeds**. These were formed after looking at the explore data, so they are not
part of the original seven predictions; the held-out run is their first fair test.

| ID | Observation (direction) | Explore value |
| --- | --- | --- |
| O1 | `parent` carries more fear of the toxic zone in memory than `blank`, phase A | -0.039 +/-0.012 |
| O2 | `reincarnated` carries more fear of the toxic zone than `blank`, phase A | -0.121 +/-0.037 |
| O3 | Souls of the dead carry more fear than parents' souls (`reincarnated` - `parent`), phase A | about -0.08 |
| O4 | Inheriting costs energy: `parent` lower mean energy than `blank`, phase A | -2.97 +/-0.71 |
| O5 | Even a soul from another world costs energy: `other_world` lower than `blank`, phase A | -2.04 +/-0.57 |
| O6 | `parent` still fears the old spot in memory late on, phase C | -0.017 +/-0.008 |
| O7 | The blend keeps avoiding the old spot late: `reincarnated_many` lower old-spot rate than `blank`, phase C | -0.0076 +/-0.0069 |
| O8 | Having a soul at all cuts time in the toxic zone: `blank` lower than `no_soul`, phase A | -0.0075 +/-0.0043 |
| O9 | Having a soul at all cuts deaths by predation: `blank` lower than `no_soul`, phase A | -0.89 +/-0.29 |

The simulation code was not changed between the explore and confirm runs.

## Confirm run (held-out seeds 1000-1039, run once)

**1 of 7 predictions passed, the same as the explore run, and all 9 observations from the
explore run held.** The run took 71 minutes on 16 threads.

| ID | Result (paired by seed, +/- 95% CI) | Outcome |
| --- | --- | --- |
| P1 | parent - blank, toxic rate, phase A = +0.0001 +/- 0.0003 | Fail: no difference |
| P2 | reincarnated - blank, toxic rate, phase A = -0.0000 +/- 0.0003 | Fail: no difference |
| P3 | parent - other_world, toxic rate, phase A = +0.0000 +/- 0.0003 | Fail: no difference |
| P4 | parent - blank, mean energy, phase A = -2.63 +/- 0.62 | Fail: clearly the opposite direction |
| P5 | parent - blank, old-spot rate, phase B = +0.0005 +/- 0.0024 | Fail: no difference |
| P6 | parent - blank, old-spot rate, phase C = -0.0027 +/- 0.0044 | Pass, but only because there was no avoidance to fade |
| P7 | parent - blank, sharing-type share, phase A = -0.0021 +/- 0.0015 | Fail: clearly the opposite direction, but small |

| ID | Observation | Held-out result | Outcome |
| --- | --- | --- | --- |
| O1 | `parent` carries more fear of the toxic zone than `blank` | -0.042 +/- 0.012 | Held |
| O2 | `reincarnated` carries more fear of the toxic zone than `blank` | -0.166 +/- 0.050 | Held |
| O3 | Souls of the dead carry more fear than parents' souls | -0.123 +/- 0.049 | Held |
| O4 | Inheriting costs energy (`parent` - `blank`) | -2.63 +/- 0.62 | Held |
| O5 | A soul from another world costs energy too | -1.46 +/- 0.30 | Held |
| O6 | `parent` still fears the old spot in memory late on | -0.020 +/- 0.006 | Held |
| O7 | The blend keeps avoiding the old spot late on | -0.0110 +/- 0.0047 | Held |
| O8 | Having a soul at all cuts time in the toxic zone | -0.0081 +/- 0.0032 | Held |
| O9 | Having a soul at all cuts deaths by predation | -0.91 +/- 0.29 per 100 ticks | Held |

Exploratory, from the held-out data only (not tested in advance, so each needs its own test):

- `other_world` critters spent more time on the old spot than `blank` ones, in phase B
  (+0.0039 +/- 0.0028) and phase C (+0.0069 +/- 0.0041). In the explore run the same
  direction was not clear of zero.
- Having a soul at all left critters better fed (`blank` - `no_soul`: +8.4 +/- 0.8 energy)
  and almost ended starvation (-0.49 +/- 0.08 deaths per 100 ticks).
- The single-seed hint from the viewer (seed 9999), that inherited souls walk into the new
  toxic zone more, did not hold: `parent` - `blank` in phase B = -0.0013 +/- 0.0028.
