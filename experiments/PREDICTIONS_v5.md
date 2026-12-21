# Soul inheritance v5: predictions

Written 2026-12-21, before v5 (`soul_harsh.py`) existed or produced any result.

## Why v5

v4 found that in DigiSoup as it is, one life is enough. Sharing creates energy, nobody
goes short, and a blank critter learns the danger after one or two painful ticks. So
inherited souls carried fear and caution but changed almost nothing. v5 asks three things:

1. Does inheritance matter in a **harsh** world, where energy is scarce and must be earned?
2. What happens when a newborn's soul is a blend of **tens or hundreds** of souls?
3. A human body is built partly from **stardust**: atoms made in stars that were never
   alive. If a soul were a pattern carried by matter, what would a star's soul add?

## The world: harsher and more varied

The base is the full DigiSoup sim as in v4 (`src/critter.py`, extended by subclassing,
`src/` unchanged), with these changes:

**Harsher:**
- **Living costs 10 times more.** Each critter's `energy_cost`, and the hot-zone cost that
  scales with it, is multiplied by 10. Cold zones still cost nothing, as in DigiSoup.
- **Sharing moves energy instead of creating it.** Gift sizes are DigiSoup's (giver 10,
  taker 2, others 5), but the giver now loses what it gives.
- **Children's energy comes from the parent.** A child starts with DigiSoup's 150 energy,
  but the parent pays all of it, and needs more than 250 to reproduce so that it stays at or
  above DigiSoup's predation line (100) after paying. (In DigiSoup, the parent pays 20.)
  This was changed after the viability check; see below.
- Predation, food, ageing, cold zones, the 600 cap and spontaneous spawns are unchanged.

**More varied** (five kinds of place instead of three):
- Hot, cold and fertile zones as in DigiSoup.
- **Two toxic zones**, each draining 3 energy per tick.
- **One blight zone**: a food zone that turns deadly (8 energy per tick) for 25 ticks
  every 250 ticks, starting at tick 125 (so it never coincides with the change at 1500).
  It is a rare danger: a critter lives 500-1000 ticks and sees it only a few times.
- At tick 1500 the world changes: the first toxic zone becomes fertile (the old spot),
  and a new zone turns toxic.

## Souls

As in v4: memory of each of the 25 zones, learned from zone cost, toxic and blight damage,
and food eaten (not sharing, predation or reproduction), plus caution, which rises with
pain. Memories fade at 0.001 per tick. Movement as in v4: steer by memory, flinch after
pain, otherwise DigiSoup's random walk. The pain threshold is -2 energy per tick (v4: -1),
so the higher cost of living alone never counts as pain; only toxic and blight damage do.

**A star's soul.** A star is where energy comes from, and it never feels anything. So a
star soul is a pattern no living thing learned: the map of where energy is born in some
other world (+1 for each of its food zones, 0 elsewhere), with zero caution, because a
star has never felt pain. Each run has a galaxy of 1000 star souls, each made from a
different random world.

**Blends** average memories and caution over their sources, as in v2-v4.

## Conditions (paired by seed)

| Condition | A newborn's soul |
| --- | --- |
| `no_soul` | None: DigiSoup's movement, no learning (reference) |
| `blank` | Souls on, starts blank |
| `parent` | Its parent's soul |
| `dead_1` | One recently dead local soul |
| `dead_10` | A blend of 10 recently dead local souls |
| `dead_100` | A blend of 100 recently dead local souls |
| `strangers_100` | 10 local dead souls blended with 90 dead souls from a different world |
| `stardust_100` | 10 local dead souls blended with 90 star souls |
| `stars_100` | 100 star souls, nothing that ever lived |

"Recently dead" is the last 300 deaths. If the pool holds fewer souls than asked for, all
of them are used; if it is empty, the newborn starts blank. Strangers come from a parallel
run of a different world under the `blank` condition. The starting population and
spontaneous spawns start blank in every condition.

The comparisons that answer the stardust question: `stardust_100` against `dead_10` shows
what 90 star souls add to 10 local ones; `strangers_100` against `dead_10` shows what 90
foreign *living* souls add; `dead_100` against `dead_10` shows what 90 more local souls add.

## Phases and measures

3000 ticks. Phase A is ticks 500-1499, B is 1500-1999, C is 2000-2999. Per 100-tick window:
population, mean energy, food, births, deaths by cause, share of critter-time in the toxic
zones, on the old spot (after the change), and in the blight zone while it is blighted
("blight-hit rate") and while it is calm, mean caution, and relative fear of the toxic
zones, the old spot and the blight zone.

## Rules

- **Viability check, before any soul condition is looked at.** Seed 9999 (outside both
  seed sets) is run under `no_soul` and `blank` only, to check that the harsh world neither
  dies out (population 0 for 100 ticks or more) nor sits at the 600 cap through phase A,
  and to time it. If it fails, only the upkeep multiplier is changed, using those two runs,
  and the change is logged below.
- Explore on seeds 0-29. Log any change below before confirming. Run held-out seeds
  1000-1059 once with `--confirm` and report the result whatever it is. If the seed-9999
  timing shows a seed takes more than 4 minutes on one core, the sets shrink to 0-19 and
  1000-1039, decided before the explore run and logged.
- "Clear" means the paired 95% confidence interval excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | In a harsh world, inheritance helps. | Phase A: `parent` has a clearly higher mean population than `blank`. |
| P2 | More souls help. | Phase A: `dead_100` has a clearly higher mean population than `dead_1`. |
| P3 | A big blend carries knowledge of a rare danger. | Phase A: `dead_100` has a clearly lower blight-hit rate than `blank`. |
| P4 | With many souls, fear outlives the danger. | Phase C: `dead_100` has a clearly lower old-spot rate than `blank`. |
| P5 | Star souls carry no pain, and it shows. | Phase A: `stardust_100` has clearly lower mean caution than `dead_10`. |
| P6 | What a star adds is boldness. | Phase A: `stardust_100` has a clearly higher toxic rate than `dead_10`. |
| P7 | Strangers carry pain that stars don't. | Phase A: `strangers_100` has clearly higher mean caution than `stardust_100`. |
| P8 | A soul made only of stars is bolder than a blank one. | Phase A: `stars_100` has a clearly higher toxic rate than `blank`. |
| - | Exploratory, no prediction: souls at all in a harsh world (`no_soul` against `blank`), the dose of souls (1, 10, 100), deaths by cause, energy, and whether avoiding the blight costs food. | Reported, not scored. |

## Viability check and changes before the explore run

**First check (seed 9999, `no_soul` and `blank` only): a cannibal loop.** With the first
birth rule (a child starts with 60 energy, the parent needs more than 90), every window had
almost exactly as many deaths by predation as births, the population sat at 3-13 critters,
and uneaten food piled up past 3000. Any DigiSoup critter below 100 energy eats whoever it
meets. A newborn at 60 was prey, and paying for it dropped the parent below 100, so the
parent ate its own child on the next tick.

The pre-declared rule allowed only the upkeep multiplier to change, but upkeep was not the
cause. The birth rule was changed instead, to the smallest fix that still conserves
energy: a child starts with DigiSoup's 150 energy, paid in full by the parent, who needs more
than 250 so that it stays at or above the predation line after paying. This was decided from
the `no_soul` and `blank` runs only. The soul conditions were run for 300 ticks to check
the code, with no results printed.

**Second check: viable.** Under both `no_soul` and `blank`, the population moved between
about 50 and 105 (v4 sat at the 600 cap), mean energy stayed around 145-175 (v4: near 300),
and critters died of all four causes: predation, starvation, danger and old age. A world
took 5-6 seconds, about a minute per seed, so the seed sets stay at 0-29 and 1000-1059.

## Explore result (seeds 0-29)

**6 of 8 predictions passed.** Paired by seed, +/- 95% CI:

| ID | Check | Result | |
| --- | --- | --- | --- |
| P1 | `parent` - `blank`, population, A | +2.89 +/- 7.00 | FAIL (not clear) |
| P2 | `dead_100` - `dead_1`, population, A | +3.43 +/- 5.06 | FAIL (not clear) |
| P3 | `dead_100` - `blank`, blight-hit rate, A | -0.0164 +/- 0.0085 | PASS |
| P4 | `dead_100` - `blank`, old-spot rate, C | -0.0584 +/- 0.0197 | PASS |
| P5 | `stardust_100` - `dead_10`, caution, A | -0.0365 +/- 0.0125 | PASS |
| P6 | `stardust_100` - `dead_10`, toxic rate, A | +0.0076 +/- 0.0011 | PASS |
| P7 | `strangers_100` - `stardust_100`, caution, A | +0.0183 +/- 0.0089 | PASS |
| P8 | `stars_100` - `blank`, toxic rate, A | +0.0072 +/- 0.0013 | PASS |

Unexpected in the exploratory lines: `blank` had a clearly *lower* population than
`no_soul` (-8.08 +/- 5.20), `stars_100` a higher one than `blank` (+6.68 +/- 4.91), and
`dead_100` avoided the blight zone just as much when it was calm (-0.0167 +/- 0.0090) as
when it was striking.

A dig on explore seeds 0-15 (scratch script, phase A) explained the first of these. Souls
learn that cold zones are the best place to be, because in v5 they are the only zones that
cost nothing to live in, and inheritance strengthens that:

| condition | cold | hot | fertile | blight | toxic | mean repro_chance |
| --- | --- | --- | --- | --- | --- | --- |
| `no_soul` | 18.3% | 9.7% | 67.2% | 4.3% | 0.6% | 0.041 |
| `blank` | 35.1% | 8.0% | 52.3% | 4.3% | 0.3% | 0.038 |
| `parent` | 45.9% | 8.3% | 42.9% | 2.7% | 0.2% | 0.037 |
| `dead_100` | 63.1% | 6.8% | 27.3% | 2.6% | 0.2% | 0.032 |
| `stardust_100` | 32.6% | 20.7% | 42.0% | 3.8% | 0.9% | 0.035 |
| `stars_100` | 30.1% | 20.2% | 44.1% | 4.6% | 1.1% | 0.035 |

DigiSoup's cold zones also permanently lower a critter's `repro_chance`, and children inherit
it, so a lineage that rests in the cold breeds more slowly. Star souls value every kind of
zone about the same (their memory of cold, hot and fertile zones averages +0.15 to +0.22),
so they spread out, hot and toxic zones included.

## Changes after the explore run

1. **Two new measures:** the share of critter-time in cold zones (`cold_rate`) and in hot
   zones (`hot_rate`), added to the CSV and the report table. They only count; they don't
   touch the random stream, so every other number is unchanged.
2. **Ten observations to check on the held-out seeds** (`OBSERVATIONS` in the script),
   chosen from the explore results and the dig above. They are not predictions and are
   not scored; they say whether each pattern repeats on seeds the code has never run:
   - O1 `blank` - `no_soul`, cold share, A: higher (souls learn to rest in the cold)
   - O2 `dead_100` - `blank`, cold share, A: higher (inheritance strengthens it)
   - O3 `blank` - `no_soul`, population, A: lower
   - O4 `dead_100` - `blank`, predation deaths, A: lower
   - O5 `dead_100` - `blank`, blight calm-time rate, A: lower (the blight zone is avoided even when safe)
   - O6 `stars_100` - `blank`, caution, A: higher (star souls get hurt into caution)
   - O7 `stars_100` - `blank`, danger deaths, A: higher
   - O8 `stars_100` - `blank`, hot share, A: higher
   - O9 `stars_100` - `blank`, population, A: higher
   - O10 `strangers_100` - `dead_10`, toxic rate, A: higher
3. The explore run was re-run with these added, to record the observations' explore values.
   Its predictions output matched the first run exactly. Explore values (all ten clear):
   O1 +0.1674 +/- 0.0329, O2 +0.2922 +/- 0.0293, O3 -8.08 +/- 5.20, O4 -3.15 +/- 0.68,
   O5 -0.0167 +/- 0.0090, O6 +0.0493 +/- 0.0094, O7 +0.56 +/- 0.15, O8 +0.1262 +/- 0.0166,
   O9 +6.68 +/- 4.91, O10 +0.0014 +/- 0.0008.

Nothing else changed. The confirm run comes next, once.

## Confirm result (held-out seeds 1000-1059, run once)

**8 of 8 predictions passed, and all 10 observations held.** Paired by seed, +/- 95% CI:

| ID | Check | Explore (30 seeds) | Confirm (60 seeds) | |
| --- | --- | --- | --- | --- |
| P1 | `parent` - `blank`, population, A | +2.89 +/- 7.00 | +4.15 +/- 3.88 | PASS |
| P2 | `dead_100` - `dead_1`, population, A | +3.43 +/- 5.06 | +7.51 +/- 4.54 | PASS |
| P3 | `dead_100` - `blank`, blight-hit rate, A | -0.0164 +/- 0.0085 | -0.0219 +/- 0.0063 | PASS |
| P4 | `dead_100` - `blank`, old-spot rate, C | -0.0584 +/- 0.0197 | -0.0488 +/- 0.0124 | PASS |
| P5 | `stardust_100` - `dead_10`, caution, A | -0.0365 +/- 0.0125 | -0.0498 +/- 0.0119 | PASS |
| P6 | `stardust_100` - `dead_10`, toxic rate, A | +0.0076 +/- 0.0011 | +0.0075 +/- 0.0008 | PASS |
| P7 | `strangers_100` - `stardust_100`, caution, A | +0.0183 +/- 0.0089 | +0.0279 +/- 0.0076 | PASS |
| P8 | `stars_100` - `blank`, toxic rate, A | +0.0072 +/- 0.0013 | +0.0072 +/- 0.0007 | PASS |

P1 and P2 failed on the explore seeds and passed on the held-out seeds. The direction was
the same both times; the held-out set has twice as many seeds, which narrowed the intervals
enough to clear zero. They are the weakest of the eight.

| ID | Observation | Confirm | |
| --- | --- | --- | --- |
| O1 | `blank` - `no_soul`, cold share, A | +0.1573 +/- 0.0172 | holds |
| O2 | `dead_100` - `blank`, cold share, A | +0.2848 +/- 0.0216 | holds |
| O3 | `blank` - `no_soul`, population, A | -8.50 +/- 4.52 | holds |
| O4 | `dead_100` - `blank`, predation deaths, A | -3.62 +/- 0.57 | holds |
| O5 | `dead_100` - `blank`, blight calm-time rate, A | -0.0208 +/- 0.0056 | holds |
| O6 | `stars_100` - `blank`, caution, A | +0.0456 +/- 0.0064 | holds |
| O7 | `stars_100` - `blank`, danger deaths, A | +0.46 +/- 0.08 | holds |
| O8 | `stars_100` - `blank`, hot share, A | +0.1142 +/- 0.0102 | holds |
| O9 | `stars_100` - `blank`, population, A | +7.58 +/- 3.42 | holds |
| O10 | `strangers_100` - `dead_10`, toxic rate, A | +0.0023 +/- 0.0007 | holds |

Exploratory, not scored: `dead_10` - `dead_1` population +8.35 +/- 4.21, but `dead_100` -
`dead_10` -0.84 +/- 3.73, so the gain from more souls levels off by 10. `dead_100` - `blank`
population +9.54 +/- 4.30. `stardust_100` - `dead_10` population -1.16 +/- 4.46, not clear.

Looked at after the confirm run, not tested in advance (phase A means per 100 ticks, from the
confirm CSV): births per critter were 0.154 for `dead_100`, 0.193 for `blank`, 0.198 for
`stars_100` and 0.216 for `no_soul`. Local dead souls live slowly (rest in the cold, breed
less, die less, live longer); star souls live fast (roam, breed more, die more). Both end up
with more critters than `blank`.
