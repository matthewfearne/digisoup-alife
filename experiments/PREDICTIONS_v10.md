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

Run 2026-12-24, 3,136 s. CSV: `results/soul_trap_explore_1798115191.csv`.

**Reproduction check: PASS.** On all 30 seeds, `harsh_evolve` and `harsh_fixed` equal v9's
`short_evolve` and `short_fixed` (12,000 rows, 576,000 values).
**Measure check: OK** (all nine shadow comparisons include zero).
**Manipulation check: OK.** Fixed souls' cold-zone time fell from 67% in `harsh` to 19% in
`costly` (-0.48 +/-0.03).

**4 of 8 predictions passed.**

| | Result | |
|---|---|---|
| P1 at least 90% have paid the repro cost | `harsh_evolve` 0.897, `harsh_fixed` 0.882 | FAIL, narrowly |
| P2 H falls in `norepro` | -2.70 +/-0.99 | **PASS** |
| P3 w rises in `norepro` | +0.276 +/-0.100 | **PASS** |
| P4 H shift smaller in `costly` than `harsh` | +1.11 +/-1.26 | FAIL (right way, not clear) |
| P5 trust shift smaller in `costly` | +0.050 +/-0.160 | FAIL |
| P6 H shift smaller in `plain` than `harsh` | +2.20 +/-1.60 | **PASS** |
| P7 births gain larger in `norepro` than `costly` | +1.69 +/-2.20 | FAIL (right way, not clear) |
| P8 evolved souls hide less in `norepro` | -0.195 +/-0.049 | **PASS** |

Phase-L gene shifts (gene minus its shadow) in each world:

| World | w shift | H shift | trust shift |
|---|---|---|---|
| `harsh` (both traps) | +0.18 clear | -2.46 clear | -0.15 clear |
| `norepro` (idle trap only) | +0.28 clear | -2.70 clear | -0.09 not clear |
| `costly` (repro trap only) | +0.18 clear | -1.35 clear | -0.10 not clear |
| `plain` (neither) | +0.13 clear, just | -0.26 not clear | +0.00 |

What the explore seeds show:

1. **The repro trap isn't what drives the escape.** With the repro cut removed (`norepro`),
   look-ahead falls as far as in `harsh` and season weight rises further (P2, P3), and
   evolved souls still hide about a fifth less (P8). P1 missed its threshold by a hair: 88-
   90% of critters in `harsh` have had their repro chance cut. Evolved critters in `harsh`
   do keep a slightly higher repro chance (O8, +0.004), so a small part of the cut is
   avoided, but it isn't needed for the gene shifts.
2. **The look-ahead drop needs a cold zone that matters.** With neither trap (`plain`) H
   doesn't move (-0.26, not clear) and trust doesn't either. In `costly` H falls about half
   as far as in `harsh` (-1.35, clear against zero but not clearly smaller than `harsh`'s).
   So the free refuge carries most of it, but not all.
3. **Season weight rises everywhere.** w is clearly above its shadow in all four worlds,
   even `plain`. Whatever selects for it, it isn't the cold zone.
4. **Births.** On these seeds evolving beat fixed on births in no world clearly (`harsh`
   +1.6 +/-1.9). v9 found it clearly on both its seed sets. Removing the repro cut raises
   births a lot (`norepro_fixed` vs `harsh_fixed`, +3.0 +/-1.9).
5. **Where cold is costly, nobody hides.** Cold-zone time is 18-21% in `costly` and
   `plain` for evolved and fixed souls alike, and fixed souls there are eaten more than
   evolved ones in `plain` (O10). Runs with a window of no critters: 0 of 120 evolving
   against 11 of 120 fixed, 10 of them in the free-cold worlds.

**A possible mechanism (a hypothesis, not tested):** look-ahead steers by the worst value
over the coming seasons. A free cold zone is the one place where a tick costs nothing, so
its value stays near zero while every other zone carries upkeep and, in some season, the
blight or toxic damage. The longer the horizon, the more every other zone looks bad and
the more the cold zone wins. A shorter horizon is less pessimistic, so critters leave the
cold and forage. Where the cold zone costs upkeep like any other, it is not a safe zero,
and the long horizon no longer funnels critters into it.

## Changes after explore

Made 2026-12-24, after reading the explore result and before the confirm run. No change to
worlds, genes, conditions, measures or predictions.

- Added eleven observations to the script, to be checked on the confirm seeds. They are
  not scored as predictions:
  - O1-O5, gene shifts: H and trust fall in `harsh`; H falls in `costly`; w rises in
    `plain` and `costly`.
  - O6, evolved souls hide less in `harsh`; O7, they are eaten more there; O8, they keep a
    higher repro chance there.
  - O9, more births in `norepro_fixed` than `harsh_fixed`.
  - O10, in `plain`, evolved souls are eaten less than fixed ones.
  - O11, fewer evolving runs than fixed runs have a window with no critters (a count, no
    CI).
- Re-printing the report from the explore CSV gives the same reproduction, measure and
  manipulation checks and predictions as above, and all 11 observations hold. They hold by
  construction, since they were chosen from these seeds.

## Confirm result (held-out seeds 6000-6059, run once)

Run 2026-12-25, once, unchanged from the explore run: 60 seeds x 8 conditions, 20,000
ticks, 6,841 s. CSV: `results/soul_trap_confirm_1798122778.csv`.

**Manipulation check: OK.** Fixed souls' cold-zone time fell from 62% in `harsh` to 19% in
`costly` (-0.43 +/-0.03).

**Measure check: FLAGGED** on three of nine comparisons: shadow H, `harsh` against
`norepro` (-0.72 +/-0.71) and `costly` (-0.99 +/-0.73), and shadow trust, `harsh` against
`plain` (-0.09 +/-0.08). In this seed set the `harsh` runs' shadow H drifted lower than
the others'. As set out in advance, the cross-world predictions on H and trust (P4, P5,
P6) are reported as unreliable. Three flags in nine tests would be rare by luck if the tests
were independent (about 1 in 100), but they all share the same `harsh` runs, so one
unusual drift there flags several at once. Either way, drift in H, a coarse gene that
moves in whole steps, is wider than the 95% CIs assume.

**4 of 8 predictions passed**, the same number as on explore but not the same set.

| | Explore (0-29) | Confirm (6000-6059) |
|---|---|---|
| P1 at least 90% have paid the repro cost | FAIL 0.897 / 0.882 | FAIL 0.919 / 0.891 |
| P2 H falls in `norepro` | PASS | **PASS** -2.33 +/-0.67 |
| P3 w rises in `norepro` | PASS | **PASS** +0.154 +/-0.081 |
| P4 H shift smaller in `costly` than `harsh` | FAIL | FAIL +0.87 +/-1.03 (unreliable) |
| P5 trust shift smaller in `costly` | FAIL | FAIL -0.017 +/-0.115 (unreliable) |
| P6 H shift smaller in `plain` than `harsh` | PASS | FAIL +0.64 +/-1.03 (unreliable) |
| P7 births gain larger in `norepro` than `costly` | FAIL | **PASS** +1.41 +/-1.29 |
| P8 evolved souls hide less in `norepro` | PASS | **PASS** -0.190 +/-0.037 |

Phase-L gene shifts on the confirm seeds:

| World | w shift | H shift | trust shift |
|---|---|---|---|
| `harsh` | +0.20 clear | -1.58 clear | -0.06 not clear |
| `norepro` | +0.15 clear | -2.33 clear | -0.09 not clear |
| `costly` | +0.12 clear | -0.70 not clear | -0.07 not clear |
| `plain` | +0.08 not clear | -0.94 clear | -0.07 not clear |

Evolve minus fixed, confirm seeds: births +2.2 +/-1.3 (`harsh`), +1.7 +/-1.0 (`norepro`),
+0.3 +/-0.8 (`costly`), +0.1 +/-0.9 (`plain`); cold-zone rate -0.18 and -0.19 where cold is
free, -0.02 and -0.03 where it is costly.

**7 of 11 observations held.** Not clear: O2 (trust falls in `harsh`), O3 (H falls in
`costly`), O4 (w rises in `plain`), O8 (evolved souls keep a higher repro chance in
`harsh`). Held: O1 (H falls in `harsh`), O5 (w rises in `costly`), O6 and O7 (in `harsh`
evolved souls hide less and are eaten more), O9 (removing the repro cut raises births),
O10 (in `plain` evolved souls are eaten less), O11 (runs with a window of no critters:
2 of 240 evolving against 9 of 240 fixed, all in the free-cold worlds).

**What v10 settles (held on both seed sets):**
1. **The repro cut is not what evolution escapes.** With it removed, look-ahead still falls
   and season weight still rises (P2, P3), and evolved souls still hide about a fifth less
   (P8). P1 missed its 90% threshold both times, by a little: 88-92% of critters in `harsh`
   have paid the cut. v9's guess, as v9 worded it, was wrong in its mechanism.
2. **The free refuge is where the bolder soul pays.** Only where the cold zone is free do
   evolved souls hide much less than fixed ones (about 18-19 points, against 2-3 where it
   is costly), and only there do they clearly out-breed them (confirm; P7). Crashed runs
   were all in the free-cold worlds, mostly fixed.
3. **Season weight rises with or without a cold trap** (clear in `harsh`, `norepro` and
   `costly` on both seed sets; in `plain` clear only on explore). It is not about the cold.

**Not settled:**
- **Whether the look-ahead drop needs the refuge.** It was largest in the free-cold worlds
  on both seed sets (-2.3 to -2.7 against -0.3 to -1.4), but on the confirm seeds H also
  fell clearly in `plain`, and none of the cross-world comparisons was clear there, with
  the shadow-H drift flagged. Looking ahead less seems to pay a little everywhere and a lot
  where there is a free place to hide.
- **Trust.** The drop that v9 found in `short` on both seed sets was not clear here on the
  confirm seeds in any world. It is a small effect at best.
- **The mechanism.** The pessimistic look-ahead pulling critters into the free cold zone
  is still a hypothesis.
