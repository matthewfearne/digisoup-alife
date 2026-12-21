# Soul inheritance v2: predictions

Written 2026-12-21, before v2 (`soul_generations.py`) had been run on any seed.

## Setup in one paragraph

Each condition is a chain of 12 generations (0 to 11). Generation 0 is born blank
and learns for one life (300 ticks). Every later generation is a fresh population
with new genomes, seeded from the previous generation's souls. From generation 6 on,
the world changes: the toxic area moves and its old spot becomes fertile.
Conditions: `blank` (never inherits), `single` (one soul), `many` (average of 5),
`richest` (most experienced of 5), `other_world` (a soul from a parallel chain
raised in a different world).

## Rules

- Seeds 0-49 are for exploring and debugging.
- Seeds 1000-1099 are held out. They are run once, with `--confirm`, and the result
  is reported whatever it is.
- Any change to the design made after seeing the explore results is logged at the
  bottom of this file before the confirm run.
- "Clear" means the paired 95% confidence interval (paired by seed) excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | Inherited souls give a head start in every generation before the change. | In each of generations 1-5, `single` and `many` have clearly lower early toxic exposure (first 50 ticks) than `blank`. |
| P2 | A real soul beats a soul from another world. | Averaged over generations 1-5, `single` has clearly lower early toxic exposure than `other_world`. |
| P3 | Knowledge does not fade while the world stays the same. | The `many` pool's memory of the toxic area at generation 5 is not clearly less negative than at generation 1. |
| P4 | Fear outlives the danger. | At generation 11, five lives after the change, the `many` pool's memory of the old toxic spot is clearly more negative than `blank`'s. |
| P5 | Relearning after the change is fast. | At generation 7, `single` has clearly lower early exposure to the new toxic area than `blank`. |
| - | Exploratory, no prediction: `richest` versus `many`. | Reported, not scored. |

## Changes after the explore run

None. The explore run (seeds 0-49) passed 5 of 5 predictions; one cosmetic fix
to a printed label was made before it, and no design or parameter changed.

## Confirm run (held-out seeds 1000-1099, run once)

5 of 5 predictions passed:

| ID | Result (paired by seed, +/- 95% CI) |
| --- | --- |
| P1 | `single` and `many` below `blank` in 10 of 10 generation checks |
| P2 | single - other_world = -0.48 +/- 0.05 early toxic ticks |
| P3 | many danger memory, gen 5 - gen 1 = -1.53 +/- 0.06 (it grew stronger, not weaker) |
| P4 | many - blank, old-spot memory at gen 11 = -0.64 +/- 0.03 |
| P5 | single - blank at gen 7 = -0.86 +/- 0.09 early toxic ticks |

Exploratory: `richest` keeps its fear of the old spot almost undiminished for all
six generations after the change (-4.81 at gen 5, -4.05 at gen 11), and its survival
after the change trails `many` (58% vs 64% at gen 11).

Caveat: memory never decays in this model, so P3 and P4 partly reflect that.
A forgetting rate is the obvious next variable.
