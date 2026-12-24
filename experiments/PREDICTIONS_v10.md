# Soul inheritance v10: predictions

Written 2026-12-24, before v10 (`soul_trap.py`) existed or produced any result.

## Why v10

v9 let three genes that shape how a soul is used evolve (season weight w, look-ahead H,
trust in ancestors). On both seed sets selection moved all three the same way in every
blight rhythm: w up, H down by 2-3 seasons, trust down. The evolved souls spent about a
fifth less time in cold zones, ate more, bred more, and none of 180 evolving runs ran out
of critters (6 of 180 fixed runs did). The blight's rhythm made no clear difference, so
what was selected was not knowledge of *when*.

v9 ended with a guess: the cold zone is a **trap**, and the gene changes are an escape
from it. v10 tests that guess.

Reading the code again before writing this, the guess as v9 stated it has a problem.
There are two ways the cold zone could be a trap:

1. **The repro trap (v9's stated guess).** In a cold zone DigiSoup sets
   `repro_chance = 0.05 x temp_tol`. It is never restored, and children copy it. But the
   line *sets* a value, it doesn't lower it further on each visit: one tick in a cold zone
   costs as much as a lifetime there. With critters spending 44-65% of their time in cold
   zones, almost every critter, evolved or fixed, has probably already paid it. If so, it
   can't explain why spending *less* time there pays.
2. **The idle trap.** Cold zones are the only place where living is free (upkeep is ten
   times dearer everywhere else), but no food grows there. A critter hiding in the cold
   stays alive but gains nothing, and breeding needs an energy surplus (reserve plus 150
   for the child). An inherited love of the cold keeps a lineage alive and childless.
   Spending less time there pays at once, in food and so in births.

v10 separates them by switching each one off.

## The world

v9's `short` world exactly: v5's harsh world with the blight in season 5 of every cycle
(25 ticks), ten-times upkeep, conserved sharing, newborns at 150 energy paid by the parent,
two toxic zones, one change at tick 1500. v9's rhythm made no clear difference, so v10 uses
only this one. `src/` stays unchanged; v10 extends `soul_evolving.py` by subclassing.

Four versions of the cold zone, a 2 x 2:

| World | Cold sets repro chance? | Cold free to live in? | Trap left |
| --- | --- | --- | --- |
| `harsh` | yes | yes | both (v9's `short`) |
| `norepro` | no: the repro line is skipped | yes | idle trap only |
| `costly` | yes | no: cold charges the normal upkeep, as a fertile zone does | repro trap only |
| `plain` | no | no | neither |

In `costly` and `plain` a cold zone is simply a zone with no food and normal upkeep. Hot
zones, fertile zones, toxic zones and the blight are unchanged in every world. The changes
use no random draws, so every world makes the same draws in the same order until the
critters' paths split.

## Souls, genes and conditions

Exactly v9's: v8's souls (where layer and full seasonal map, blended from 100 of the last
300 deaths), the genes w, H and trust with v9's starting draws and mutation, and inert
shadow copies of each as the drift control. Starting genes come from the gene generator
seeded by the seed alone, so all four worlds of a seed start with the same genes.

Each world runs twice per seed, as in v9:

| Condition | Genes |
| --- | --- |
| `<world>_evolve` | real and shadow genes, inherited and mutating |
| `<world>_fixed` | everyone w = 0, H = 0, trust = 1, no mutation: plain `dead_100` steering |

Eight runs per seed. `harsh_evolve` and `harsh_fixed` are v9's `short_evolve` and
`short_fixed` under new names.

## Phases and measures

As v9: 20,000 ticks, windows of 100 ticks, **phase L = ticks 15,000-19,999** for all
predictions.

All of v9's per-window measures are kept. New, per window, over living critters at the
window's end:

- `repro_mean`: mean repro chance.
- `cold_touched`: share of living critters whose repro chance has been set by a cold zone,
  their own or inherited. A critter is marked when it stands in a cold zone in a world
  where cold sets repro chance; a child inherits the mark. In `norepro` and `plain` it
  stays 0.
- `gene shift`: a gene's mean minus its shadow's mean, in the same run. Cross-world
  comparisons in v10 compare gene shifts, paired by seed, not raw gene means. Each world's
  own drift is then taken out, which v9's P2 and P3 did not do.

**Measure check (not a prediction):** as in v9, shadow genes should not differ between
worlds. For each shadow gene, `harsh_evolve` minus each of the other three `_evolve`
worlds should have a 95% CI that includes zero. v9 flagged one of six such tests, which
is about one chance in four by luck. If any of v10's nine flags, the log says which, and
the cross-world predictions (P4, P5, P6) are reported with the flag noted. Because they
compare gene shifts rather than raw means, they are not marked unreliable unless the
flagged shadow is the gene they use.

**Manipulation check (not a prediction):** cold zones should stop being a refuge in the
worlds that make them costly. `costly_fixed` cold-zone rate should be clearly below
`harsh_fixed`'s. If not, the cold change didn't take and the run is not interpreted.

## Rules

- **Reproduction checks first.**
  - On explore seeds 0 and 1, `harsh_evolve` and `harsh_fixed` must equal v9's
    `short_evolve` and `short_fixed` rows in v9's explore CSV
    (`results/soul_evolving_explore_1798090763.csv`) for all 20,000 ticks, in every column
    v9 wrote except the condition name. This is checked before any v10 result is read; if
    it fails, the code is fixed until it passes.
  - Base checks, before the smoke test: with the cold change switched off, `norepro`,
    `costly` and `plain` must each equal `harsh` row for row for 3000 ticks; with it
    switched on, each must differ.
  - A 1e-12 nudge to any value must make each check fail.
  - Unit checks: one tick in a cold zone sets repro chance in `harsh` and `costly` and
    leaves it untouched in `norepro` and `plain`; it costs no energy in `harsh` and
    `norepro` and the normal upkeep in `costly` and `plain`; the cold mark passes to a
    child.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it.
  - If a seed (eight runs) takes more than 20 minutes on one core, runs shorten to 15,000
    ticks with phase L at 10,000-14,999, decided before the explore run and logged.
  - If a `costly` or `plain` run has no critters for more than a tenth of its windows,
    cold upkeep in both those worlds halves, decided before the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 6000-6059.** v5-v9 confirmed on 1000-1059 to 5000-5059, so v10
  uses seeds no version has run. Report the result whatever it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.
  Pairs are by seed.

## Predictions

My bet, made before any v10 run: **it is the idle trap, not the repro trap.** v9's guess
as written is wrong in its mechanism.

| ID | Prediction | Check (phase L) |
| --- | --- | --- |
| P1 | Almost everyone has already paid the repro cost. | `cold_touched` is at least 0.9 in both `harsh_evolve` and `harsh_fixed`. |
| P2 | So the repro trap can't be what evolution escapes: removing it leaves the escape in place. | `norepro_evolve`: H is clearly below shadow H. |
| P3 | ...on season weight too. | `norepro_evolve`: w is clearly above shadow w. |
| P4 | Removing the free refuge removes most of the escape. | H shift (H minus shadow H) is clearly less negative in `costly_evolve` than in `harsh_evolve`. |
| P5 | ...and the pressure against trusting ancestors. | Trust shift is clearly higher (less negative) in `costly_evolve` than in `harsh_evolve`. |
| P6 | With neither trap, the genes move least. | H shift is clearly less negative in `plain_evolve` than in `harsh_evolve`. |
| P7 | The escape pays in births only where the refuge is free. | Births, evolve minus fixed, is clearly larger in `norepro` than in `costly`. |
| P8 | Evolved souls still hide less where hiding is free and childless. | `norepro`: cold-zone rate is clearly lower in `_evolve` than `_fixed`. |
| - | Exploratory, no prediction: gene means over time in every world; every gene shift in every world; population, births, deaths, cold-zone rate, food left and repro chance, evolve against fixed in every world; `norepro_fixed` against `harsh_fixed` on births; `cold_touched` in `costly`. | Reported, not scored. |

Why some of these could fail:

- **P1.** Newborns count in the denominator, and children copy the mark only if the
  parent had it. If evolved lineages avoid the cold from birth, a real share of them may
  never touch it, and then the repro trap could matter after all. That is exactly what P1
  tests.
- **P2 and P3.** If the repro cost is what makes cold-loving lineages lose, removing it
  takes away the pressure and the genes drift. Also, `norepro` breeds faster everywhere,
  so the world fills up and the pressures change in ways that may hide a gene shift.
- **P4, P5 and P6.** This is the riskiest group. The gene changes may not be about the
  cold at all. A shorter look-ahead and lower trust may pay for other reasons: fewer zones
  look bad (more food reachable), and newborns adapt to the changed world after tick 1500
  instead of carrying their ancestors' fears. If so, the shifts will be as large in
  `costly` and `plain` as in `harsh`. Also, a costly world is harder to live in, so
  populations are smaller and drift stronger, which widens the CIs.
- **P7.** In `costly` and `plain` evolve may beat fixed on births for those other reasons
  too, which would shrink the gap. And `norepro`'s higher breeding may make births limited
  by food rather than by repro chance, so the gain from foraging may be smaller there than
  in `harsh`.
- **P8.** In `norepro` the cold zone is free and repro chance stays high, so a critter
  waiting in the cold loses nothing but food. Fixed souls may not over-hide there, if
  food is easier to get than in `harsh`.

## Smoke test and checks

Run 2026-12-24, before the explore run. No v10 result was read.

- **Reproduction check** (seeds 0-1, all 20,000 ticks): `harsh_evolve` and `harsh_fixed`
  equal v9's `short_evolve` and `short_fixed` in v9's explore CSV on all 800 rows and
  38,400 values, every column v9 wrote except the condition name. A 1e-12 nudge to one
  value is caught.
- **Base checks** (seeds 0-1, 3000 ticks, evolving genes): with its cold rule switched to
  `harsh`'s, each of `norepro`, `costly` and `plain` equals `harsh` row for row; with its
  own rule, each differs. A 1e-12 nudge is caught.
- **Unit checks** (seed 9998), one tick standing in a cold zone with temp_tol 0.4:
  - `harsh`: repro chance set to 0.020, no energy lost, marked.
  - `norepro`: repro chance stays 0.050, no energy lost, not marked.
  - `costly`: repro chance set to 0.020, the normal upkeep (0.500) lost, marked.
  - `plain`: repro chance stays 0.050, the normal upkeep lost, not marked.
  - In every world a child is a v10 critter and copies its parent's mark, and after 600
    ticks every living critter, spontaneous spawns included, is a v10 critter.
- **Smoke test** (seed 9999, blind): all eight runs had critters in every window, so the
  cold-upkeep fallback did not trigger. A seed costs 1,080 s of one core, under the
  1,200 s limit, so runs stay at 20,000 ticks. At v9's speed on this PC the explore run
  should take about 70-75 minutes and the confirm run about 2.5 hours.

No change to the design.

## Explore result (seeds 0-29)

_To be filled in after the explore run._

## Changes after explore

_To be filled in, if any, before the confirm run._

## Confirm result (held-out seeds 6000-6059, run once)

_To be filled in after the confirm run._
