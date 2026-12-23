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

**Reproduction check: PASS.** All 2700 rows and 105300 values of `no_soul`, `dead_100` and
`dead_100_ahead` equalled v7's explore CSV. Run time 251 s. CSV:
`results/soul_seasonal_explore_1798020446.csv`.

**Measure check: OK.** `no_soul` timing avoidance -0.00101 +/- 0.00131, which includes
zero. Unlike v7's occupancy measure, entry propensity shows no seasonal pattern without a
soul, so P3-P5 are not flagged.

**3 of 8 predictions passed.** Paired by seed, +/- 95% CI:

| ID | Check | Result | |
| --- | --- | --- | --- |
| P1 | `dead_100_seasonal` - `dead_100`, far-season entry propensity, A | +0.00044 +/- 0.00189 | FAIL |
| P2 | `dead_100_seasonal` - `dead_100_ahead`, far-season entry propensity, A | +0.00179 +/- 0.00353 | FAIL |
| P3 | `dead_100_seasonal` - `dead_100_ahead`, timing avoidance, A | +0.00413 +/- 0.00385 | PASS |
| P4 | `dead_100_seasonal` - `dead_100_seasonal_rotated`, timing avoidance, A | +0.00306 +/- 0.00347 | FAIL |
| P5 | `dead_100_seasonal` - `dead_100_seasonal_now`, timing avoidance, A | +0.00225 +/- 0.00466 | FAIL |
| P6 | `dead_100_seasonal` - `dead_100_seasonal_now`, blight-hit rate, A | -0.02236 +/- 0.00834 | PASS |
| P7 | `dead_100_seasonal` - `blank_seasonal`, blight-hit rate, A | -0.02542 +/- 0.01368 | PASS |
| P8 | `dead_100_seasonal` - `dead_100`, population, A | -20.85 +/- 5.76 | FAIL (clearly the other way) |

Phase A entry propensity, far / lead-in / strike: `no_soul` 0.663% / 0.764% / 0.682%,
`dead_100` 0.547% / 0.589% / 0.644%, `dead_100_ahead` 0.412% / 0.581% / 0.582%,
`blank_seasonal` 0.153% / 0.259% / 0.453%, `dead_100_seasonal` 0.591% / 0.347% / 0.307%,
`dead_100_seasonal_now` 1.359% / 1.331% / 0.617%, `dead_100_seasonal_rotated` 0.396% /
0.458% / 0.430%. Blight-hit rate: `dead_100` 1.80%, `dead_100_ahead` 1.12%,
`blank_seasonal` 3.95%, `dead_100_seasonal` 1.41%, `dead_100_seasonal_now` 3.64%,
`dead_100_seasonal_rotated` 1.28%.

**Inherited seasonal souls are the only ones whose means show the timing pattern**: they
step into the blight zone most in the far seasons, less in the lead-in and least during the
strike. Every other condition is flat or reversed (`dead_100_ahead` -0.168%). But seed by
seed the pattern is not clear: `dead_100_seasonal` timing avoidance +0.00244 +/- 0.00307
against zero. P3 passed partly because v7's deviation soul is reversed.

What is clear is the hold-back: against `dead_100`, inherited seasonal souls stepped into
the blight zone less in the lead-in (-0.00242 +/- 0.00178) and during the strike (-0.00337
+/- 0.00204), but not more in the far seasons (P1). So the superstition did not lift; the
seasonal soul added timed avoidance on top of it. Look-ahead mattered for the outcome: the
seasonal soul without it was hit far more (3.64% against 1.41%, P6), stepping in freely
in the lead-in (1.33%) and halving that only once the strike had begun, too late, as v6
found. Inherited timing was real content: timing knowledge -0.350 against -0.059 for the
rotated control (-0.292 +/- 0.106). But the rotated blend avoided strikes about as well
(1.28%), so on hit rate alone the timing content didn't show (P4 also failed).

**Seasonal souls cost the population heavily** (P8 the other way): -20.9 critters for
`dead_100_seasonal`, -13.9 for `dead_100_seasonal_now`, -25.0 for `blank_seasonal` against
`dead_100`. The cost comes from births, not deaths: `dead_100_seasonal` had 7.5 births per
window against 12.3 (0.138 per critter against 0.163), while deaths per critter were close.
It also left more food uneaten (965 against 800 on the map) and was eaten by predators
less. Cold-zone use was the same (67% against 65%), so that isn't it. Why seasonal souls
breed less is not established here. Each season's map learns from a tenth of the ticks, so
seasonal souls may know the food zones less well in any one season.

Exploratory, not scored: `dead_100_seasonal` - `dead_100` blight-hit rate -0.00398 +/-
0.00634 and toxic rate +0.00068 +/- 0.00081 (neither clear); `blank_seasonal` - `dead_100`
toxic rate +0.00197 +/- 0.00118 (a blank seasonal soul avoids toxic zones worse).

## Changes after the explore run

1. **Five observations to check on the held-out seeds** (`OBSERVATIONS` in the script), not
   scored:
   - O1 `dead_100_seasonal` timing avoidance above zero, one condition against zero, A
     (explore +0.00244 +/- 0.00307, not clear: the central question, checked on the larger
     seed set)
   - O2 `dead_100_seasonal` - `dead_100`, lead-in entry propensity, A: lower (-0.00242 +/-
     0.00178)
   - O3 `dead_100_seasonal` - `dead_100`, strike entry propensity, A: lower (-0.00337 +/-
     0.00204)
   - O4 `dead_100_seasonal` - `dead_100_seasonal_rotated`, timing knowledge, A: lower
     (-0.292 +/- 0.106)
   - O5 `dead_100_seasonal` - `dead_100`, births per window, A: lower (-4.78 +/- 1.19)
2. **The report also prints births (also per critter), deaths, cold-zone use and food left**
   for every condition, from columns v5 already wrote. It reads results only. The
   observations and this block were checked by re-printing the report from the explore CSV:
   same values as above.
3. **No change to the design, measures or predictions.**

## Confirm result (held-out seeds 4000-4059, run once)

Run once, 539 s, on fresh seeds no version had used. CSV:
`results/soul_seasonal_confirm_1798024130.csv`. (The reproduction check runs on explore
only; v7 never ran these seeds.)

**Measure check: FLAGGED.** `no_soul` timing avoidance -0.00119 +/- 0.00111, which just
excludes zero (explore: -0.00101 +/- 0.00131, just included it). On both seed sets a
critter with no soul stepped into the blight zone a little more often in the lead-in than
in the far seasons. Entry propensity is far less moved by the world than v7's occupancy
measure was, but not unmoved. As set out before the run, P3, P4 and P5 are reported as
unreliable.

**3 of 8 predictions passed.** Paired by seed, +/- 95% CI:

| ID | Check | Result | |
| --- | --- | --- | --- |
| P1 | `dead_100_seasonal` - `dead_100`, far-season entry propensity, A | -0.00135 +/- 0.00323 | FAIL |
| P2 | `dead_100_seasonal` - `dead_100_ahead`, far-season entry propensity, A | +0.00009 +/- 0.00379 | FAIL |
| P3 | `dead_100_seasonal` - `dead_100_ahead`, timing avoidance, A | +0.00092 +/- 0.00271 | FAIL (unreliable) |
| P4 | `dead_100_seasonal` - `dead_100_seasonal_rotated`, timing avoidance, A | +0.00061 +/- 0.00155 | FAIL (unreliable) |
| P5 | `dead_100_seasonal` - `dead_100_seasonal_now`, timing avoidance, A | +0.00324 +/- 0.00239 | PASS (unreliable) |
| P6 | `dead_100_seasonal` - `dead_100_seasonal_now`, blight-hit rate, A | -0.02150 +/- 0.00658 | PASS |
| P7 | `dead_100_seasonal` - `blank_seasonal`, blight-hit rate, A | -0.01671 +/- 0.00733 | PASS |
| P8 | `dead_100_seasonal` - `dead_100`, population, A | -26.78 +/- 4.61 | FAIL (clearly the other way) |

**Observations, 4 of 5 held:**
- O1 `dead_100_seasonal` timing avoidance above zero: +0.00179 +/- 0.00122, holds. But this
  is not evidence of timing: untimed `dead_100` scored +0.00194 on these seeds and the
  rotated control +0.00118 (on the explore seeds `dead_100` was -0.00042). The timing-
  avoidance measure swings between seed sets for souls with no timing at all.
- O2 lead-in entry propensity against `dead_100`: -0.00120 +/- 0.00194, not clear.
- O3 strike entry propensity against `dead_100`: -0.00202 +/- 0.00161, holds.
- O4 timing knowledge against the rotated control: -0.370 +/- 0.089, holds.
- O5 births per window against `dead_100`: -5.37 +/- 1.08, holds.

Phase A entry propensity, far / lead-in / strike: `no_soul` 0.565% / 0.684% / 0.607%,
`dead_100` 0.763% / 0.568% / 0.533%, `dead_100_ahead` 0.619% / 0.531% / 0.462%,
`blank_seasonal` 0.182% / 0.375% / 0.580%, `dead_100_seasonal` 0.627% / 0.448% / 0.284%,
`dead_100_seasonal_now` 1.014% / 1.159% / 0.545%, `dead_100_seasonal_rotated` 0.671% /
0.553% / 0.574%. Blight-hit rate: `dead_100` 1.31%, `dead_100_ahead` 1.46%,
`blank_seasonal` 2.81%, `dead_100_seasonal` 1.14%, `dead_100_seasonal_now` 3.29%,
`dead_100_seasonal_rotated` 1.03%. Population: `dead_100` 92.4, `dead_100_seasonal` 65.6,
`dead_100_seasonal_now` 66.3, `blank_seasonal` 59.1, `dead_100_seasonal_rotated` 73.9.

**What v8 settles, holding on both seed sets:**

1. **Inherited seasonal souls carry real timing** (O4, both sets) and **step into the blight
   zone less while it strikes** than plain souls (O3, both sets).
2. **Look-ahead matters once the soul's form is right**: without it, seasonal souls were
   hit about three times as often (P6, both sets), because they stepped in freely before
   the strike. v7's look-ahead did nothing for deviation souls; the form was the blocker.
3. **Many lives are needed**: an inherited seasonal soul is hit far less than a blank one
   (P7, both sets).
4. **The superstition did not lift.** Seasonal souls stepped into the blight zone no more
   than plain souls when it was safe (P1, P2, both sets).
5. **There is no net gain over the plain v5 soul.** Inherited seasonal souls were not
   clearly hit less than `dead_100` (explore -0.00398 +/- 0.00634, confirm -0.00178 +/-
   0.00392), and the rotated control did about as well. Avoiding the zone at all times,
   v5's way, already avoids most strikes.
6. **Seasonal souls cost the population heavily** (-21 and -27 critters, P8 the other way
   on both sets), through fewer births (O5), with deaths per critter close and more food
   left uneaten. Why is not established.
7. **Timing avoidance is too noisy to judge timing by.** It is not clearly zero without a
   soul, and souls with no timing scored on both sides of zero between seed sets. A
   future version should judge timing by the strike outcome (hit rate, strike entries) and
   by a design that cancels the world's own seasonal pattern, such as each soul's timing
   avoidance minus `no_soul`'s on the same seed.

In short: a soul can inherit *when*, and with the right form and look-ahead it acts on it at
the moment of danger. But in this world that buys nothing over a simple fear of the place,
and holding ten seasonal maps costs a lineage dearly in births.
