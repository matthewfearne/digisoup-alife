# Soul inheritance v9: predictions

Written 2026-12-24, before v9 (`soul_evolving.py`) existed or produced any result.

## Why v9

v1-v8 tested souls that I designed. v8 settled the last design question: a soul can inherit
*when*, and with full seasonal values and look-ahead it acts at the moment of danger (v8 P6
and P7, both seed sets). But in v5's world that bought nothing over a plain fear of the
place, and steering by seasonal maps cost a lineage 21-27 critters through fewer births.

Two things were never tested:

1. **Whether the world would choose that form.** Every soul so far had a fixed form. v9 lets
   the form be inherited and mutate, so natural selection inside the sim picks it.
2. **Whether timing pays in a world built for it.** In v5's world escaping a zone takes
   about 35-120 ticks against a 25-tick blight, so knowing *when* can't do much. v9 adds
   a world where the blight lasts longer than an escape, and one where it lasts as long
   but strikes at random times, so timing can't be learned.

The question: **what kind of inheritance does a world produce?**

## The world

v5's harsh world, exactly as in v6-v8: ten-times upkeep (cold zones free), conserved
sharing, newborns at 150 energy paid by the parent, two toxic zones (3 per tick), a blight
zone (8 per tick while it strikes; it grows food like a fertile zone), one change at tick
1500. Seasons as in v6: 10 seasons of 25 ticks, season = (tick // 25) mod 10, cycle 250
ticks. No blight before tick 125 in any world. `src/` stays unchanged; v9 extends
`soul_seasonal.py` by subclassing.

Three blight rhythms:

| World | Blight | Can timing be learned? | Can a critter escape in time? |
| --- | --- | --- | --- |
| `short` | season 5 of every cycle (25 ticks), exactly v5-v8 | yes | rarely (escape 35-120 ticks) |
| `long` | seasons 3-7 of every cycle (125 ticks) | yes | yes |
| `long_random` | 5 seasons per cycle (125 ticks), starting at a random season each cycle, wrapping round within the cycle (start 8 means seasons 8, 9, 0, 1, 2) | no: every season is struck in half the cycles | yes |

`long` and `long_random` have the same blight exposure; they differ only in whether it is
predictable. The random starts come from their own seeded generator, so they don't touch
the world's other random draws.

## Souls and genes

Every critter has v8's soul: a where layer and a full seasonal map, both learned every
tick exactly as in v8, and blended from the last 300 deaths (100 sources) at birth, as in
`dead_100_seasonal`. What changes is that three numbers controlling how the soul is used
are now **genes**:

| Gene | Range | What it does |
| --- | --- | --- |
| `w`, season weight | 0-1 | Steering value per zone = (1 - w) x where + w x (worst seasonal value over the coming H seasons). w = 0 is v5's `dead_100` steering; w = 1 with H = 4 is v8's `dead_100_seasonal`. |
| `H`, horizon | 0-9 (integer) | How many seasons ahead the seasonal part looks, as in v7/v8. |
| `trust` | 0-1 | A newborn's inherited soul (where, seasons and caution) is the blend times `trust`. trust = 1 is full inheritance; trust = 0 is a blank soul. |

- **Starting genes:** the 50 starting critters draw w and trust uniformly from 0-1 and H
  uniformly from 0-9. The draws come from a gene generator seeded by the seed alone, so
  the starting genes are the same in all three worlds of a seed. Spontaneous spawns
  (about 0.1 per 100 ticks, against about 12 births) draw fresh genes the same way.
- **Inheritance:** a child copies its parent's genes, then mutates: w and trust each get
  Gaussian noise (sd 0.05), clipped to 0-1; H moves up or down by 1 with chance 0.2,
  clipped to 0-9. All gene draws use the gene generator, never the world's.
- **Shadow genes (the drift control):** every critter also carries shadow copies of w, H
  and trust. They start from their own independent draws, are inherited and mutate in
  exactly the same way, but do nothing. They ride the same family trees as the real
  genes, so they show how far gene means move by chance and by hitchhiking on lineages
  that win for other reasons. A real gene that ends up clearly away from its shadow was
  moved by selection.

DigiSoup's own genome (repro chance, temperature tolerance and so on) is copied unchanged,
as in v5-v8. Nothing about learning changes: learning rate, forgetting, caution, flinching
and pain threshold are v5's.

## Conditions (paired by seed)

Each world runs twice per seed:

| Condition | Genes |
| --- | --- |
| `<world>_evolve` | real and shadow genes as above |
| `<world>_fixed` | everyone has w = 0, H = 0, trust = 1, no mutation: plain `dead_100` steering with v8's souls (the seasonal map is learned but unused) |

Six runs per seed: `short_evolve`, `short_fixed`, `long_evolve`, `long_fixed`,
`long_random_evolve`, `long_random_fixed`.

## Phases and measures

20,000 ticks per run (lifespans are 500-1000 ticks, so about 35-50 generations). Windows
of 100 ticks as before. **Phase L (late) is ticks 15,000-19,999**; it is the phase all
predictions use. Phase A (500-1499) is kept for the reproduction check and exploratory
use.

All of v8's per-window measures are kept. New, per window, over living critters: the mean
of w, H and trust, and the mean of their shadows (evolve runs only).

**Measure check (not a prediction):** shadow genes feel no selection, so their phase-L
means should not differ between worlds. For each shadow gene, `long_evolve` minus
`short_evolve` and `long_evolve` minus `long_random_evolve` should have 95% CIs that
include zero. If any doesn't, the cross-world comparisons (P2, P3) are flagged in the log
before any prediction is read and reported as unreliable.

## Rules

- **Reproduction checks first.**
  - `short_fixed` runs v8's `dead_100` code path and random draws (the gene generator is
    separate, and trust = 1 multiplies by exactly one). So on the explore seeds, its rows
    for ticks up to 3000 must equal `dead_100`'s rows in v8's explore CSV
    (`results/soul_seasonal_explore_1798020446.csv`) in every column v8 wrote. This is
    checked before any v9 result is read; if it fails, the code is fixed until it passes.
  - Base check, seeds 0-1, before the smoke test: a `short` world with every critter's
    genes set to w = 1, H = 4, trust = 1 and mutation off must equal v8's
    `dead_100_seasonal` for 3000 ticks.
  - A 1e-12 nudge to any value must make each check fail.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it.
  - If a seed (six runs) takes more than 15 minutes on one core, runs shorten to 15,000
    ticks with phase L at 10,000-14,999, decided before the explore run and logged.
  - If any `long` or `long_random` run has no critters left at any point, the blight's
    damage in both long worlds drops from 8 to 4 per tick, decided before the explore run
    and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 5000-5059.** v5-v8 confirmed on 1000-1059 to 4000-4059, so v9
  uses seeds no version has run. Report the result whatever it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.
  Pairs are by seed: the same layout and the same starting genes.

## Predictions

| ID | Prediction | Check (phase L) |
| --- | --- | --- |
| P1 | Selection shapes the soul's form where timing pays. | `long_evolve`: mean w is clearly higher than mean shadow w. |
| P2 | Timing is chosen only where it can be learned. | Mean w: `long_evolve` clearly higher than `long_random_evolve`. |
| P3 | ...and where it can be acted on. | Mean w: `long_evolve` clearly higher than `short_evolve`. |
| P4 | Where timing can't pay, it is selected away. | `short_evolve`: mean w is clearly lower than mean shadow w. |
| P5 | Look-ahead evolves where the blight is long and regular. | `long_evolve`: mean H is clearly higher than mean shadow H. |
| P6 | Inheritance is kept in the harsh world. | `short_evolve`: mean trust is clearly higher than mean shadow trust. |
| P7 | Evolving the form pays where timing pays. | `long`: population is clearly higher in `_evolve` than `_fixed`. |
| P8 | ...through fewer strikes. | `long`: blight-hit rate is clearly lower in `_evolve` than `_fixed`. |
| - | Exploratory, no prediction: gene means over time in every world; w, H and trust against their shadows in every world; trust in the long worlds; population, births, deaths and blight-hit rate of `_evolve` against `_fixed` in every world; entry propensity in every season group. | Reported, not scored. |

Why some of these could fail:

- **P1 and P5.** About 35-50 generations with 60-100 critters is short, and drift in a
  population this small is strong. Selection can work fast on the wide starting variation,
  but only if a gene's effect on births and deaths is large enough to beat chance. H only
  matters when w is well above zero, so if w stays low, H drifts.
- **P2.** A seasonal map in `long_random` still learns something: after a strike the
  where layer and every season fear the zone a little. Steering by those blurred seasons
  may cost little, so w may not fall far, and the gap to `long` may not be clear.
- **P3.** `short` can't drive w down if seasonal steering costs nothing, and `long` may
  not drive it up if fear of the place is good enough there too: the blight zone is one
  of 25, and avoiding it all the time loses only one zone's food.
- **P4.** This is the riskiest. It assumes v8's birth cost came from seasonal steering
  itself. If it came from something else, or a partial w costs little, w drifts and the
  check isn't clear.
- **P6.** trust scales caution as well as knowledge, and high caution makes critters
  steer more and flinch more. If that costs more than the knowledge gains, trust may not
  rise, or may even fall.
- **P7 and P8.** Early on, evolve runs are full of badly suited genes (low trust, odd
  horizons). Phase L should be past that, but the gain from using one extra zone half the
  time may be too small to show up as population. `_fixed` critters already avoid the
  blight zone by fear, so their hit rate may already be low.

## Smoke test and checks

_To be filled in after the smoke test._

## Explore result (seeds 0-29)

_To be filled in after the explore run._

## Changes after explore

_None yet._

## Confirm result (held-out seeds 5000-5059, run once)

_To be filled in after the confirm run._
