# Soul inheritance v8: predictions

Written 2026-12-23, before v8 (`soul_seasonal.py`) existed or produced any result.

## Why v8

v6 and v7 gave souls a sense of *when*. Inherited souls carried the blight's timing (v6 P1
and O1, both seed sets), but neither steering by the current season (v6) nor looking ahead
(v7, 1 of 8 on the confirm seeds) made that knowledge usable. v7 found two reasons:

1. **The soul's form.** A v6/v7 timed soul has a *where* layer, learned on every tick
   including strikes, and a *when* layer that stores only deviations from where. The
   blight's cost is baked into where: inherited souls fear the blight zone (relative fear
   about -0.22 to -0.26) more than the when layer marks the blight season (about -0.12 to
   -0.19). With deviations averaging roughly zero over ten seasons, each calm season gets
   only a small lift, far too little to cancel the fear. So the blight zone looks bad in
   every season, and timing can only add avoidance before a strike, never remove it after.
2. **The measure.** v7's far-season rate counted critters standing in the blight zone. The
   blight kills whoever stands in it, so the zone is emptier after every strike, even for
   `no_soul` critters, which have no sense of the season (far-season 2.86-3.33% against
   4.10-4.21% during strikes, both seed sets). The measure moved without any soul at all.

v8 fixes both, and asks again: once a soul *can* hold "the blight zone is good when calm,
deadly when struck", and avoidance is measured cleanly, is inherited timing usable?

## The world

v5's harsh world, exactly as in v6 and v7: ten-times upkeep (cold zones free), conserved
sharing, newborns at 150 energy paid by the parent, two toxic zones (3 per tick), a blight
zone (8 per tick for 25 ticks in every 250, starting at tick 125; it grows food like a
fertile zone), and the change at tick 1500. Seasons as in v6: 10 seasons of 25 ticks,
season = (tick // 25) mod 10, the blight in season 5. `src/` stays unchanged; v8 extends
`soul_lookahead.py` by subclassing.

## Souls

**Untimed souls** are v5's. **Deviation souls** are v6/v7's timed souls: where + when, with
when stored as deviations from where.

**Seasonal souls** (new) hold a full value for every season and zone:

- Each tick, only the current season's value for the current zone learns, from the same
  signal the where layer uses: `seas[season][zone] += 0.2 * (delta - seas[season][zone])`.
  Each season's map is learned only from ticks in that season, so a calm season's value
  for the blight zone is its calm value: food, no strike.
- **Steering uses only the seasonal values.** With look-ahead horizon H, a critter steers
  by the minimum of seas[s], seas[s+1], ..., seas[s+H] per zone (seasons mod 10), as in
  v7; with H = 0, by seas[s].
- The where layer is still learned exactly as before, because caution, the flinch reflex
  and v5's fear measures use it, but it no longer steers.
- Seasonal values fade at the same rate as the where layer.

Blends average the seasonal values and caution over 100 recently dead souls, as in v6. A
**rotated** blend shifts each source's seasons by a random number (0-9, one draw per
source) before blending, as in v6. Nothing else changes: learning rate, forgetting,
caution, flinching, pain threshold and steering frequency are v5's.

## Conditions (paired by seed)

| Condition | Soul | Steering | A newborn's soul |
| --- | --- | --- | --- |
| `no_soul` | none | random walk | None (reference) |
| `dead_100` | untimed | where | Blend of 100 recently dead souls (v5-v7) |
| `dead_100_ahead` | deviation | where + worst when, H = 4 | Blend of 100 recently dead souls (v7) |
| `blank_seasonal` | seasonal | worst season, H = 4 | Starts blank |
| `dead_100_seasonal` | seasonal | worst season, H = 4 | Blend of 100 recently dead seasonal souls |
| `dead_100_seasonal_now` | seasonal | current season, H = 0 | Blend of 100 recently dead seasonal souls |
| `dead_100_seasonal_rotated` | seasonal | worst season, H = 4 | As `dead_100_seasonal`, each source rotated first |

"Recently dead" is the last 300 deaths, as before. The starting population and spontaneous
spawns start blank.

## Phases and measures

3000 ticks. Phase A is ticks 500-1499, B 1500-1999, C 2000-2999. All of v7's per-window
measures are kept. New:

- **Entry propensity**, for a group of seasons: of the critter-ticks that start in one of
  the four zones next to the blight zone, the share that end that tick inside the blight
  zone. Counted only for critters alive at the start of the tick. A critter that dies in
  the blight zone was not outside it, so blight deaths can't move this directly; it
  measures the choice to step in. Reported for the far seasons (8, 9, 0), the lead-in
  (1-4) and the strike (5).
- **Timing avoidance:** far-season entry propensity minus lead-in entry propensity, per
  seed and condition, phase A. Positive means critters step into the blight zone freely
  when it is long safe and hold back in the seasons before it strikes.
- **Measure check (not a prediction):** for `no_soul`, which has no sense of the season,
  timing avoidance should be indistinguishable from zero (its 95% CI over seeds includes
  zero). If it isn't, the measure is flagged in the log before any prediction is read,
  and the predictions that use it are reported as unreliable.

The blight-hit rate (share of critter-time in the blight zone while it strikes) is kept as
the outcome: it is what avoidance is for.

## Rules

- **Reproduction check first.** `no_soul`, `dead_100` and `dead_100_ahead` run v7's code
  paths and random draws, so on the explore seeds their per-window rows must equal v7's
  explore CSV (`results/soul_lookahead_explore_1798005813.csv`) in every column v7 wrote.
  This is checked before any v8 result is read. If it fails, the code is fixed until it
  passes; nothing else changes.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it. If a seed
  takes more than 5 minutes on one core, the seed sets shrink to 0-19 and 4000-4039,
  decided before the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 4000-4059.** v5-v7 confirmed on 1000-1059, 2000-2059 and
  3000-3059, so v8 uses seeds no version has run. Report the result whatever it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | Seasonal souls lift the superstition. | Phase A: `dead_100_seasonal` has clearly higher far-season entry propensity than `dead_100`. |
| P2 | ...where v7's form could not. | Phase A: `dead_100_seasonal` has clearly higher far-season entry propensity than `dead_100_ahead`. |
| P3 | Timing becomes usable. | Phase A: `dead_100_seasonal` has clearly higher timing avoidance than `dead_100_ahead`. |
| P4 | It is the timing content. | Phase A: `dead_100_seasonal` has clearly higher timing avoidance than `dead_100_seasonal_rotated`. |
| P5 | Once the form is right, look-ahead matters. | Phase A: `dead_100_seasonal` has clearly higher timing avoidance than `dead_100_seasonal_now`. |
| P6 | ...and it means fewer strikes. | Phase A: `dead_100_seasonal` has a clearly lower blight-hit rate than `dead_100_seasonal_now`. |
| P7 | Usable timing needs many lives. | Phase A: `dead_100_seasonal` has a clearly lower blight-hit rate than `blank_seasonal`. |
| P8 | Using the calm zone pays. | Phase A: `dead_100_seasonal` has a clearly higher population than `dead_100`. |
| - | Exploratory, no prediction: entry propensity in every season group for every condition; blight-hit rate of `dead_100_seasonal` against `dead_100` and `dead_100_ahead`; toxic rate and population of every condition against `dead_100`; timing knowledge; where-layer fear; v7's occupancy rates. | Reported, not scored. |

Why some of these could fail:

- **P1 and P2.** Each season's map learns from only a tenth of a critter's ticks, so
  seasonal values are thin and noisy, and a blend of 100 may still be dominated by
  critters that died in or near the blight zone. And in the harsh world nearly every
  zone costs energy, so an unvisited zone (value 0) can look as good as a calm, fertile
  blight zone: a seasonal soul may have no strong pull toward it, only no push away.
- **P3.** `dead_100_ahead` steers with where, which fears the blight; a seasonal soul
  doesn't. If seasonal souls simply enter the blight zone more in *every* season, far and
  lead-in entries rise together and timing avoidance doesn't change.
- **P4.** A rotated blend smears the blight dip across all seasons, which looks like a
  weak, timeless fear. With noisy seasonal values the true timing may not stand out
  clearly from that smear.
- **P5 and P6.** v6 found escape takes about 35-120 ticks against a 25-tick strike, so
  steering by the current season alone should not help. But a seasonal soul without
  look-ahead still sees season 5 as bad and might leave quickly enough from the zone's
  edge. And if look-ahead souls stay out from season 1, they give up four seasons of
  food, which could cost more than the strikes it saves.
- **P7.** A blank seasonal critter learns ten thin maps in one life; inheritance should
  matter more than ever. It could fail only if blank critters are kept away by caution
  and the flinch reflex, which don't depend on seasonal values.
- **P8.** Population is noisy (v5 needed 60 seeds), v6 found an extra layer costs blank
  lineages, and a seasonal soul may lose some of the where layer's toxic avoidance,
  because its toxic-zone values are also learned a season at a time. P8 may fail on the
  30 explore seeds and still pass on the 60 confirm seeds, or fail on both.

## Smoke test and changes before the explore run

**Reproduction check (code only).** `soul_seasonal.py` was run on explore seeds 0-1 with
only the three v7-twin conditions (`no_soul`, `dead_100`, `dead_100_ahead`), whose results
are already known from v7. All 180 rows and 7020 values equalled v7's explore CSV exactly.

**Base checks (code only, seed 0, blind).** With the seasonal soul switched off (and the v7
base's own horizon), each seasonal condition equalled its v7 base row for row
(`blank_seasonal` = `blank_timed_ahead`, `dead_100_seasonal` = `dead_100_ahead`,
`dead_100_seasonal_now` = `dead_100_timed`, `dead_100_seasonal_rotated` =
`dead_100_ahead_rotated`). With it on, each differed. A copy of the rows with one value
nudged by 1e-12 failed the comparison, so the check is not vacuous. Every row carries the
three entry-propensity columns. Only "equal", "differs" or "present" was printed.

**Unit checks (code only, no simulation run).** One tick of learning changed only the
current season's value for the critter's own zone (to -1.0 for a pain of -5, as the rule
gives), and also updated the where layer and caution. With a planted dip in season 5 and
a high value in season 4, a seasonal critter's steering read -9 from season 1 (the dip is
inside its 4-season look-ahead), 0 from season 8 (it isn't), +4 in season 4 without
look-ahead and -9 in season 5; the where layer was restored after each move.

**Smoke test (seed 9999, all 7 conditions, blind).** Every world ran 3000 ticks and was
alive at the end. Worlds took 7-20 seconds each, 99 seconds of one core per seed, under the
300-second shrink rule, so the seed sets stay at 0-29 and 4000-4059.

No changes were made to the design or the predictions.

## Explore result (seeds 0-29)

(To be filled in.)

## Changes after the explore run

(To be filled in.)

## Confirm result (held-out seeds 4000-4059, run once)

(To be filled in.)
