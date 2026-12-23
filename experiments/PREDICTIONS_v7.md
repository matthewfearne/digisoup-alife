# Soul inheritance v7: predictions

Written 2026-12-22, before v7 (`soul_lookahead.py`) existed or produced any result.

## Why v7

v6 gave souls a sense of *when*. Inherited timed souls clearly carried the blight's timing
(v6 P1 and O1, on both seed sets), but nothing could act on it. Selectivity, the time in the
blight zone while calm minus the time there while it strikes, was near zero in every
condition, `no_soul` included.

The reason is movement, not memory. Zones are 400 px wide. A critter moves 5-15 px per tick
and steers by memory on only about 32-38% of ticks, so steering out of a zone takes roughly
35-120 ticks. The blight strikes for 25. v6's timed souls steered by the *current* season, so
their knowledge of the blight season was used only once the blight had already begun, too
late to get out. v5's "superstition", avoiding the blight zone at all times, was the only
avoidance this movement allows.

v7 asks:

1. **Can inherited timing be used if souls look ahead?** Timed souls steer by the worst of
   the coming seasons, so they can leave before the blight strikes and come back after it.
2. **Is it the timing content?** A rotated control keeps the look-ahead and the layer but
   scrambles which season is which.
3. **Does the soul need to come from many lives?** A critter that learns timing only in its
   own life is compared with one that inherits it.
4. **Does the horizon have to cover the escape time?** A short look-ahead is compared with a
   long one.

## The world

v5's harsh world, exactly as in v6: ten-times upkeep (cold zones free), conserved sharing,
newborns at 150 energy paid by the parent, two toxic zones (3 per tick), a blight zone (8 per
tick for 25 ticks in every 250, starting at tick 125), and the change at tick 1500. Seasons
as in v6: 10 seasons of 25 ticks, season = (tick // 25) mod 10, the blight in season 5.
`src/` stays unchanged; v7 extends `soul_timing.py` by subclassing.

## Souls

**Untimed souls** are v5's. **Timed souls** are v6's: a where layer and a when layer per
season and zone, learned exactly as in v6. The only thing v7 changes is how a timed critter
steers.

- **Present (v6):** steer by where + when[current season].
- **Look-ahead, horizon H:** steer by where + the *minimum* of when[s], when[s+1], ...,
  when[s+H] (seasons mod 10), per zone. The minimum is "the worst that is coming". With
  H = 4 the window covers the current season and the next four, 125 ticks, which is longer
  than the slowest escape (about 120 ticks). With H = 2 it covers 75 ticks, enough for a
  quick escape but not a slow one.

Learning, forgetting, caution and flinching are unchanged; look-ahead changes only which
values the steering step reads. Blends average both layers and caution over 100 recently
dead souls, as in v6. A **rotated** blend shifts each source's when layer by a random number
of seasons (0-9, one draw per source) before blending, as in v6.

## Conditions (paired by seed)

| Condition | Soul | Steering | A newborn's soul |
| --- | --- | --- | --- |
| `no_soul` | none | random walk | None (reference) |
| `dead_100` | untimed | where | Blend of 100 recently dead souls (v5/v6) |
| `blank_timed` | timed | present | Starts blank (v6) |
| `dead_100_timed` | timed | present | Blend of 100 recently dead timed souls (v6) |
| `blank_timed_ahead` | timed | look-ahead, H = 4 | Starts blank |
| `dead_100_ahead` | timed | look-ahead, H = 4 | Blend of 100 recently dead timed souls |
| `dead_100_ahead2` | timed | look-ahead, H = 2 | Blend of 100 recently dead timed souls |
| `dead_100_ahead_rotated` | timed | look-ahead, H = 4 | As `dead_100_ahead`, each source rotated first |

"Recently dead" is the last 300 deaths, as in v5 and v6. The starting population and
spontaneous spawns start blank.

## Phases and measures

3000 ticks. Phase A is ticks 500-1499, B 1500-1999, C 2000-2999. All of v6's per-window
measures are kept. New ones, each a share of critter-time spent in the blight zone:

- **Far-season rate:** in seasons 8, 9 and 0, the part of the cycle furthest from the
  blight. No look-ahead window of H = 4 or less reaches season 5 from these seasons, so a
  soul that has learned the timing has no reason to avoid the zone then. This is the
  superstition measure: low far-season rate means avoiding the zone when it is safe.
- **Lead-in rate:** in seasons 1-4, the calm ticks before the blight.
- **Timing selectivity:** far-season rate minus blight-hit rate (season 5, while it
  strikes), per seed and condition, phase A. Positive means critters use the zone when it
  is long safe and are out of it when it strikes.

v6's blight-hit rate, calm-time rate, selectivity and timing knowledge are reported too.

## Rules

- **Reproduction check first.** `no_soul`, `dead_100`, `blank_timed` and `dead_100_timed`
  run v6's code paths and random draws, so on the explore seeds their per-window rows must
  equal v6's explore CSV (`results/soul_timing_explore_1797894466.csv`) in every column v6
  wrote. This is checked before any v7 result is read. If it fails, the code is fixed until
  it passes; nothing else changes.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it. If a seed
  takes more than 5 minutes on one core, the seed sets shrink to 0-19 and 3000-3039,
  decided before the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 3000-3059.** v5 confirmed on 1000-1059 and v6 on 2000-2059, so v7
  uses seeds no version has run. Report the result whatever it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | Look-ahead lets inherited timing act. | Phase A: `dead_100_ahead` has clearly higher timing selectivity than `dead_100_timed`. |
| P2 | It is the timing content, not the look-ahead. | Phase A: `dead_100_ahead` has clearly higher timing selectivity than `dead_100_ahead_rotated`. |
| P3 | Fewer strikes than present-season souls. | Phase A: `dead_100_ahead` has a clearly lower blight-hit rate than `dead_100_timed`. |
| P4 | Fewer strikes than the superstitious soul. | Phase A: `dead_100_ahead` has a clearly lower blight-hit rate than `dead_100`. |
| P5 | The superstition lifts. | Phase A: `dead_100_ahead` has a clearly higher far-season rate than `dead_100`. |
| P6 | Usable timing needs many lives. | Phase A: `dead_100_ahead` has a clearly lower blight-hit rate than `blank_timed_ahead`. |
| P7 | The horizon must cover the escape. | Phase A: `dead_100_ahead` has a clearly lower blight-hit rate than `dead_100_ahead2`. |
| P8 | Using timing pays. | Phase A: `dead_100_ahead` has a clearly higher population than `dead_100_timed`. |
| - | Exploratory, no prediction: `dead_100_ahead2` against `dead_100_timed` on selectivity and hit rate; `blank_timed_ahead` against `blank_timed`; lead-in rates for every condition; timing knowledge; population, toxic rate, deaths by cause; v6's selectivity measure. | Reported, not scored. |

Why some of these could fail:

- **P1-P4.** The inherited timing signal is small. In v6, `dead_100_timed`'s timing
  knowledge of the blight was about -0.10 to -0.15. If where-memory differences between
  neighbouring zones are much larger, adding it will rarely change which zone is best, and
  steering only 32-38% of ticks may still be too slow even with 125 ticks' warning.
- **P2.** Taking the minimum over five noisy seasons drags every zone's value down. A
  rotated blend with its blight dip smeared across seasons could produce a weaker but
  similar, timeless avoidance, making the two harder to tell apart.
- **P5.** v6's when layer measures how much better or worse a zone is than its where
  memory. The blight pulls the where memory down, so the calm seasons should come out
  positive. But the minimum over five seasons is biased low, which could cancel that lift
  and leave critters avoiding the zone even when it is far from striking.
- **P6.** In v6, a blank timed soul learned only a weak sense of timing in one life (P1),
  which makes P6 likely, unless a critter's own fresh memory of the last strike works
  better than a diluted inherited one.
- **P7.** If most critters near the blight zone sit near its edge, a 75-tick warning may be
  enough, and H = 2 could do as well as H = 4.
- **P8.** Population is noisy (v5 needed 60 seeds to see it), the blight is only one of
  several dangers, and in v6 an extra when layer *cost* blank lineages about 6-9 critters.
  P8 may fail on the 30 explore seeds and still pass on the 60 confirm seeds.

## Smoke test and changes before the explore run

**Reproduction check (code only).** `soul_lookahead.py` was run on explore seeds 0-1 with
only the four v6-twin conditions (`no_soul`, `dead_100`, `blank_timed`, `dead_100_timed`),
whose results are already known from v6. All 240 rows and 8880 values equalled v6's explore
CSV exactly.

**Base checks (code only, seed 0, blind).** With the horizon forced to 0, each new
condition equalled its v6 base condition row for row (`dead_100_ahead` and
`dead_100_ahead2` = `dead_100_timed`, `dead_100_ahead_rotated` = `dead_100_rotated`,
`blank_timed_ahead` = `blank_timed`). So a new condition differs from its base only in the
look-ahead. With its own horizon, each differed, so the look-ahead is switched on. A copy
of the rows with one value nudged by 1e-12 failed the comparison, so the check is not
vacuous. Only "equal" or "differs" was printed, not results.

**Smoke test (seed 9999, all 8 conditions, blind).** Every world ran 3000 ticks and was
alive at the end. Worlds took 7-20 seconds each (look-ahead worlds are the slowest), 109
seconds of one core per seed, under the 300-second shrink rule, so the seed sets stay at
0-29 and 3000-3059.

No changes were made to the design or the predictions.

## Explore result (seeds 0-29)

**Reproduction check: PASS.** All 3600 rows and 133200 values of `no_soul`, `dead_100`,
`blank_timed` and `dead_100_timed` equalled v6's explore CSV. Run time 292 s. CSV:
`results/soul_lookahead_explore_1798005813.csv`.

**3 of 8 predictions passed.** Paired by seed, +/- 95% CI:

| ID | Check | Result | |
| --- | --- | --- | --- |
| P1 | `dead_100_ahead` - `dead_100_timed`, timing selectivity, A | +0.0024 +/- 0.0031 | FAIL |
| P2 | `dead_100_ahead` - `dead_100_ahead_rotated`, timing selectivity, A | +0.0030 +/- 0.0036 | FAIL |
| P3 | `dead_100_ahead` - `dead_100_timed`, blight-hit rate, A | +0.0002 +/- 0.0052 | FAIL |
| P4 | `dead_100_ahead` - `dead_100`, blight-hit rate, A | -0.0069 +/- 0.0053 | PASS |
| P5 | `dead_100_ahead` - `dead_100`, far-season rate, A | -0.0046 +/- 0.0051 | FAIL (wrong direction) |
| P6 | `dead_100_ahead` - `blank_timed_ahead`, blight-hit rate, A | -0.0195 +/- 0.0101 | PASS |
| P7 | `dead_100_ahead` - `dead_100_ahead2`, blight-hit rate, A | -0.0044 +/- 0.0041 | PASS |
| P8 | `dead_100_ahead` - `dead_100_timed`, population, A | +1.37 +/- 4.38 | FAIL |

Phase A means, blight-hit / lead-in / far-season rate: `no_soul` 4.21% / 4.47% / 3.33%,
`dead_100` 1.80% / 2.19% / 1.78%, `blank_timed` 3.21% / 3.57% / 2.91%, `dead_100_timed`
1.09% / 1.33% / 1.06%, `blank_timed_ahead` 3.07% / 3.87% / 2.77%, `dead_100_ahead` 1.12% /
1.63% / 1.32%, `dead_100_ahead2` 1.56% / 1.84% / 1.62%, `dead_100_ahead_rotated` 1.70% /
2.22% / 1.60%.

**Look-ahead did not make inherited timing usable.** Look-ahead souls were hit by the blight
no less than present-season souls (P3), and timing selectivity did not rise (P1, P2). The
three passes don't show look-ahead working: `dead_100_ahead` beat `dead_100` (P4) and
`blank_timed_ahead` (P6), but present-season `dead_100_timed` was just as low (1.09%
against 1.12%), so the timed, inherited soul does that, not the look-ahead. P7 (H = 4 below
H = 2) passed narrowly, but `dead_100_ahead2` was not clearly worse than `dead_100_timed`
either (+0.0046 +/- 0.0070), so it may be noise.

Inherited timing did matter for look-ahead souls: `dead_100_ahead` was hit clearly less than
its rotated control (-0.0058 +/- 0.0055, exploratory). But no better than v6's souls without
look-ahead.

**The far-season measure is flawed.** `no_soul` critters have no sense of the season, yet
their blight-zone time cycles: 4.47% in the lead-in, 4.21% during the strike, 3.33% in the
far seasons. The blight kills critters standing in it, so the zone is emptier after every
strike and refills during the calm. The far-season rate is pushed down by deaths for every
condition, more where more critters stand in the blight zone. It is not a clean measure of
superstition, and timing selectivity (far minus hit) is negative at baseline. P1, P2 and P5
are weakened by this, though look-ahead and present-season souls have nearly the same hit
rate, so it can't explain the whole failure.

**Why look-ahead can't lift the superstition (found after the run, from the CSV).** The
where layer of an inherited soul fears the blight zone (relative fear, phase A) about as
much as the when layer marks the blight season: `dead_100_ahead` fear -0.259, timing
knowledge -0.194. The where layer learns on every tick, strikes included, so the blight's
cost is baked into it. The when layer stores only deviations from where. If they average
roughly zero over the ten seasons, as the learning rule implies (not measured), the calm
seasons get about +0.02 each: far too little to cancel a fear of -0.26. So in a calm season
the blight zone still looks bad, and look-ahead can only add avoidance before a strike,
never remove it after. The superstition comes from the soul's form: where carries the
average, including the danger, and when only adjusts around it.

Exploratory, not scored: `dead_100_ahead` - `dead_100` population -3.54 +/- 5.87 and toxic
rate +0.0006 +/- 0.0007 (neither clear); `blank_timed_ahead` - `blank_timed` hit rate
-0.0015 +/- 0.0098 (in-life look-ahead does nothing); `dead_100_ahead` - `dead_100_timed`
lead-in rate +0.0030 +/- 0.0070 (look-ahead souls did not leave earlier).

## Changes after the explore run

1. **One observation to check on the held-out seeds** (`OBSERVATIONS` in the script), not
   scored: O1 `dead_100_ahead` - `dead_100_ahead_rotated`, blight-hit rate, A: lower
   (explore -0.0058 +/- 0.0055).
2. **The report also prints the where-layer fear of the blight zone next to timing
   knowledge** for every condition, from columns v5 and v6 already wrote. It reads results
   only. The observation and this block were checked by re-printing the report from the
   explore CSV: same values as above.
3. **No change to the design, measures or predictions.** The far-season measure's flaw and
   the where/when form are not fixed in v7. A fix belongs in a new version with its own
   predictions: for example, a soul whose seasonal memory is a full value per season, not a
   deviation from an all-season average, and a measure of avoidance that blight deaths
   can't move, such as zone entries per living critter.

## Confirm result (held-out seeds 3000-3059, run once)

Run once, 632 s, on fresh seeds no version had used. CSV:
`results/soul_lookahead_confirm_1798008333.csv`. (The reproduction check runs on explore
only; v6 never ran these seeds.)

**1 of 8 predictions passed.** Paired by seed, +/- 95% CI:

| ID | Check | Result | |
| --- | --- | --- | --- |
| P1 | `dead_100_ahead` - `dead_100_timed`, timing selectivity, A | +0.0001 +/- 0.0025 | FAIL |
| P2 | `dead_100_ahead` - `dead_100_ahead_rotated`, timing selectivity, A | +0.0005 +/- 0.0022 | FAIL |
| P3 | `dead_100_ahead` - `dead_100_timed`, blight-hit rate, A | +0.0011 +/- 0.0033 | FAIL |
| P4 | `dead_100_ahead` - `dead_100`, blight-hit rate, A | +0.0002 +/- 0.0038 | FAIL |
| P5 | `dead_100_ahead` - `dead_100`, far-season rate, A | +0.0019 +/- 0.0027 | FAIL |
| P6 | `dead_100_ahead` - `blank_timed_ahead`, blight-hit rate, A | -0.0182 +/- 0.0058 | PASS |
| P7 | `dead_100_ahead` - `dead_100_ahead2`, blight-hit rate, A | -0.0016 +/- 0.0035 | FAIL |
| P8 | `dead_100_ahead` - `dead_100_timed`, population, A | +0.89 +/- 4.10 | FAIL |

**O1 did not hold:** `dead_100_ahead` - `dead_100_ahead_rotated`, blight-hit rate, A:
-0.0017 +/- 0.0030. The explore seeds' hint that inherited timing helps look-ahead souls
was not confirmed.

Phase A means, blight-hit / lead-in / far-season rate: `no_soul` 4.10% / 4.16% / 2.86%,
`dead_100` 1.20% / 1.51% / 1.10%, `dead_100_timed` 1.11% / 1.55% / 1.17%, `dead_100_ahead`
1.22% / 1.55% / 1.29%, `dead_100_ahead2` 1.37% / 1.54% / 1.30%, `dead_100_ahead_rotated`
1.39% / 1.82% / 1.41%, `blank_timed` 3.23% / 3.93% / 2.96%, `blank_timed_ahead` 3.04% /
3.57% / 2.66%.

**What v7 settles.** Looking ahead does not make inherited timing usable. Every comparison
between look-ahead souls and present-season, plain or rotated souls is near zero; the only
pass, P6, is the inheritance effect seen since v5 (an inherited soul beats a blank one). P4
and P7, which passed narrowly on the explore seeds, did not hold here.

The far-season measure's flaw repeated on fresh seeds: `no_soul`, which has no sense of
the season, spent 2.86% of far-season time in the blight zone against 4.10% during
strikes, because the blight kills whoever stands in it. Where-layer fear of the blight
(about -0.22 for inherited souls) was again larger than timing knowledge (about -0.12), as
the explanation in the explore result needs.

v8 fixes both: a soul that stores a full value per season, so a calm season can look safe,
and an avoidance measure that blight deaths can't move. Its predictions are written first,
in `PREDICTIONS_v8.md`.
