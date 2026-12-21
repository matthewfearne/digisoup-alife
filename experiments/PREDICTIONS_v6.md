# Soul inheritance v6: predictions

Written 2026-12-22, before v6 (`soul_timing.py`) existed or produced any result.

## Why v6

v5's most interesting result was a superstition. A blend of 100 dead souls kept critters
out of the blight zone while it struck (P3), but cut their time there by the same amount
while it was calm and full of food (O5). The souls knew *where* the danger was, not
*when*, so they avoided the place at all times.

v6 asks three things:

1. **Is the superstition just missing information?** Give souls a sense of *when*. If
   inherited souls that can hold timing use the blight zone while it is calm and leave it
   while it strikes, the superstition came from the soul's form. If they still avoid it
   when calm, something about pooling many lives makes knowledge coarse.
2. **Do elders carry more superstition?** v2, v3 and v4 found that the most experienced
   souls hold fear the longest. v6 blends dead souls weighted by how long each one lived.
3. **Is "ninety stars drown ten locals" just arithmetic?** In v5 a blend is a straight
   average, so 90 sources outvote 10 almost by definition. v6 sweeps the local share
   from 10 to 90 out of 100 to find where local knowledge takes over.

An earlier idea was to answer question 3 with experience-weighted blends. It was dropped
before anything was written: star souls never lived, so any weight given to them would
decide the answer in advance.

## The world

v5's harsh world, unchanged: ten-times upkeep (cold zones free), conserved sharing,
newborns at 150 energy paid by the parent, two toxic zones (3 per tick), a blight zone
(8 per tick for 25 ticks in every 250, starting at tick 125), and the change at tick 1500
(the first toxic zone turns fertile, a new one turns toxic). `src/` stays unchanged; v6
extends `soul_harsh.py` by subclassing.

## Souls

**Untimed souls** are v5's souls exactly: one memory per zone, caution, the flinch reflex,
forgetting at 0.001 per tick, pain below -2 energy per tick.

**Timed souls** add a sense of the season and a memory for it.

- **Seasons.** The 250-tick blight cycle is split into 10 seasons of 25 ticks:
  season = (tick // 25) mod 10. Every critter with a timed soul knows the current season,
  like a body clock. The blight strikes in exactly one season (season 5). This alignment
  is deliberate: it gives timed souls their best chance, so a failure to use timing can't
  be blamed on a clock that doesn't fit.
- **Two layers of memory.** The *where* layer is v5's memory, learned the same way. The
  *when* layer holds, for each season and zone, how much better or worse that zone is in
  that season than the where layer says. Each tick, with g the where memory of the
  current zone before this tick's update:
  `when[season][zone] += 0.2 * ((delta - g) - when[season][zone])`.
  The when layer fades at the same rate as the where layer.
- **Steering.** A timed critter steers by where + when for the current season. Flinching
  and caution are unchanged.

**Blends** average both layers and caution over their sources, as in v5. An **aged** blend
weights each source by its age at death in ticks. A **rotated** blend first shifts each
source soul's when layer by a random number of seasons (0-9, one draw per source), so it
keeps the source's seasonal structure but loses which season is which.

**Star souls** are v5's: +1 for each food zone of a random other world, 0 elsewhere, no
caution. A galaxy of 1000 per run.

## Conditions (paired by seed)

| Condition | Soul | A newborn's soul |
| --- | --- | --- |
| `no_soul` | none | None, DigiSoup's random walk (reference) |
| `blank` | untimed | Starts blank |
| `dead_100` | untimed | Straight blend of 100 recently dead souls (v5's condition) |
| `blank_timed` | timed | Starts blank |
| `dead_100_timed` | timed | Straight blend of 100 recently dead timed souls |
| `dead_100_rotated` | timed | As `dead_100_timed`, but each source's when layer is rotated first |
| `dead_100_aged` | untimed | Blend of 100 recently dead souls, weighted by age at death |
| `mix_10` | untimed | 10 local dead souls + 90 star souls (v5's `stardust_100`) |
| `mix_30` | untimed | 30 local + 70 stars |
| `mix_50` | untimed | 50 local + 50 stars |
| `mix_70` | untimed | 70 local + 30 stars |
| `mix_90` | untimed | 90 local + 10 stars |

As in v5: "recently dead" is the last 300 deaths; if the pool holds fewer souls than asked
for, all of them are used, and if it is empty the newborn starts blank. The starting
population and spontaneous spawns start blank. For the mix sweep, `dead_100` is the
100-local end and `mix_10` the 10-local end.

## Phases and measures

3000 ticks. Phase A is ticks 500-1499, B is 1500-1999, C is 2000-2999. All of v5's
per-window measures are kept. New ones:

- **Blight selectivity**, per seed and condition: the phase-A blight calm-time rate minus
  the phase-A blight-hit rate. Positive means critters are in the zone more when it is
  safe than when it strikes. v5's superstition is low selectivity: both rates cut together.
- **Timing knowledge of the blight** (timed souls only): the mean over living critters of
  the when layer for the blight zone in season 5, minus its mean over the other nine
  seasons. Negative means the soul knows the blight season is the bad one.

## Rules

- **Reproduction check first.** `no_soul`, `blank`, `dead_100` and `mix_10` use v5's code
  paths and random draws, so on the explore seeds their per-window rows must equal v5's
  explore CSV (`results/soul_harsh_explore_1797849578.csv`) for `no_soul`, `blank`,
  `dead_100` and `stardust_100`. This is checked before any v6 result is read. If it
  fails, the code is fixed until it passes; nothing else changes.
- **Smoke test on seed 9999 only**, to check the code runs and to time it, not to tune
  anything. If a seed takes more than 5 minutes on one core, the seed sets shrink to 0-19
  and 2000-2039, decided before the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 2000-2059.** v5 confirmed on 1000-1059, so v6 uses seeds no
  version has run. Report the result whatever it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | Timing can be inherited. | Phase A: `dead_100_timed` has clearly more negative timing knowledge of the blight than `blank_timed`. |
| P2 | Knowing when ends the superstition. | Phase A: `dead_100_timed` has a clearly higher blight calm-time rate than `dead_100`. |
| P3 | ...and keeps the protection. | Phase A: `dead_100_timed` has a clearly lower blight-hit rate than `blank_timed`. |
| P4 | Timed inheritance is more precise. | Phase A: `dead_100_timed` has clearly higher blight selectivity than `dead_100`. |
| P5 | It is the timing content, not the extra layer. | Phase A: `dead_100_timed` has clearly higher blight selectivity than `dead_100_rotated`. |
| P6 | Timing needs many lives to learn. | Phase A, per seed: (`dead_100_timed` - `dead_100`) - (`blank_timed` - `blank`) in blight selectivity is clearly above zero. |
| P7 | Elders carry more superstition. | Phase A: `dead_100_aged` has a clearly lower blight calm-time rate than `dead_100`. |
| P8 | Elders hold old fear longer. | Phase C: `dead_100_aged` has a clearly lower old-spot rate than `dead_100`. |
| P9 | Stars still pull at half. | Phase A: `mix_50` has a clearly higher toxic rate than `dead_100`. |
| P10 | A local majority takes over. | Phase A: `mix_90` has a clearly lower toxic rate than `mix_50`. |
| - | Exploratory, no prediction: population for every condition (it needed 60 seeds in v5), `blank_timed` against `blank` on toxic rate and population, the full mix curve (10, 30, 50, 70, 90, 100 local) for toxic rate, caution and population, cold share, deaths by cause, and timing knowledge of the old spot. | Reported, not scored. |

Why some of these could fail:

- **P2 and P4.** The blight strikes for 25 ticks in every 250, and a critter lives only a
  few cycles, so each life adds little to the season-5 memory. If the blend dilutes it
  too much, timed souls may stay superstitious. That would be an interesting answer.
- **P3.** Timed critters that use the calm zone more will be standing in it more often
  when the blight starts, which pushes their hit rate up.
- **P6.** One life may see the blight often enough to learn its timing, so inheritance
  may add little to timing even when it adds to place.
- **P7 and P8.** These rest on v2-v4, where experience was counted differently. In v5's
  harsh world, the oldest souls may be the cold-zone resters who rarely went near the
  blight at all, which would push the other way.
- **P9 and P10.** If a straight average behaves close to linearly, P9 holds. If steering
  by the best neighbour makes it switch sharply, P9 could fail and P10 could still hold.

## Smoke test and changes before the explore run

**Reproduction check (code only).** `soul_timing.py` was run on explore seeds 0-1 with only
the four v5-twin conditions (`no_soul`, `blank`, `dead_100`, `mix_10`), whose results are
already known from v5. All 240 rows and 8400 values equalled v5's explore CSV exactly. A
copy of those rows with one value nudged by 1e-12 failed the check, so the check is not
vacuous.

**Smoke test (seed 9999, all 12 conditions, blind).** The smoke run prints only timing and
whether each world is alive at the end, not results. Every world ran 3000 ticks and was
alive at the end. Worlds took 8-14 seconds each, 133 seconds of one core per seed, under
the 300-second shrink rule, so the seed sets stay at 0-29 and 2000-2059.

No changes were made to the design or the predictions.

## Explore result (seeds 0-29)

(To be filled in.)

## Changes after the explore run

(To be filled in.)

## Confirm result (held-out seeds 2000-2059, run once)

(To be filled in.)
