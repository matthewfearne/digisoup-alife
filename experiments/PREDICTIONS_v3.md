# Soul inheritance v3: predictions

Written 2026-12-21, before v3 (`soul_forgetting.py`) had been run on any seed.

## What changes from v2

v2 had three known weaknesses. v3 changes these and nothing else:

1. **Forgetting.** In v2, memories never decayed. v3 adds a forgetting rate: every
   zone memory fades toward neutral each tick, so older memories weigh less than
   recent ones. Four rates are run side by side: 0 (no forgetting, as in v2), 0.001,
   0.003 and 0.01 per tick. Over a 300-tick life, an unrefreshed memory keeps 100%,
   74%, 41% and 5% of its strength respectively. Souls stop fading at death.
2. **A fairer fear measure.** v2 measured fear as the raw memory of a spot, which
   made any well-travelled soul look fearful. v3 measures **relative fear**: the
   soul's memory of the spot minus its average memory of every other zone.
   Negative means the spot is feared more than an ordinary zone.
3. **Caution gets its own effect.** In v2, caution only worked through memory, so
   a tendency without memories could do nothing. v3 adds a flinch reflex: after a
   tick that hurt, a critter escapes to a random neighbouring zone with probability
   equal to its caution, whatever its memory says. The `tendency_only` condition
   (caution kept, memory wiped) returns to test it.

Sharper measures are added too: entries into the toxic area and ticks per visit.

Everything else is as in v2: 12 generations of 300 ticks, the world changes at
generation 6, and conditions `blank`, `single`, `many`, `richest`, `other_world`
and `tendency_only` are paired by seed.

## Rules

Same as v2: explore on seeds 0-49, log any design change below before confirming,
run held-out seeds 1000-1099 once with `--confirm`, and report the result whatever
it is. "Clear" means the paired 95% confidence interval excludes zero.

## Predictions

| ID | Prediction | Check |
| --- | --- | --- |
| P1 | The head start survives light forgetting. | At forgetting 0.001, `single` has clearly lower early toxic exposure than `blank`, averaged over generations 1-5. |
| P2 | Heavy forgetting shrinks the head start. | The `single` minus `blank` gap in early exposure (generations 1-5) is clearly smaller at forgetting 0.01 than at 0. |
| P3 | Forgetting stops fear compounding. | At forgetting 0.003, the `many` pool's relative fear of the toxic spot is not clearly stronger at generation 5 than at generation 1. |
| P4 | Forgetting lets the old fear fade faster. | At generation 11, the `many` pool's relative fear of the old spot is clearly weaker at forgetting 0.003 than at 0. |
| P5 | The richest soul's near-permanent fear was an artefact of never forgetting. | At forgetting 0.003, `richest` relative fear of the old spot at generation 11 is clearly less than half its generation 5 value. |
| P6 | A tendency without memories now does something. | At forgetting 0, `tendency_only` has clearly fewer ticks per toxic visit than `blank`, averaged over generations 1-5. |
| P7 | The fixed measure shows no false fear from another-world souls. | At forgetting 0, the `other_world` pool's relative fear of the old spot at generation 11 is not clearly below zero. |
| P8 | v2's main result still holds under the fixed measure. | At forgetting 0 and generation 11, `many` has clearly stronger relative fear of the old spot than `blank`. |
| - | Exploratory, no prediction: which forgetting rate gives the best survival before and after the change, for each condition. | Reported, not scored. |

## Changes after the explore run

The explore run (seeds 0-49) passed 6 of 8. P4 and P8 failed: under the relative
fear measure, the `many` pool shows no lingering fear of the old spot even with no
forgetting (+0.29 at generation 11, the same as `blank`), so v2's raw-memory result
for `many` was partly the measurement artefact flagged for `other_world`.

No design, parameter or prediction was changed. One reporting addition was made:
the explore data showed the relative measure can disagree with behaviour (with no
forgetting, `many` still spent about 24% less time on the old spot than `blank`,
19.6 against 25.8 ticks). So the report now also prints time spent on the old spot
after the change, plus four unscored exploratory checks of it. They are not
predictions and are labelled as added after the explore run.

## Confirm run (held-out seeds 1000-1099, run once)

6 of 8 predictions passed, the same pattern as the explore run.

| ID | Result (paired by seed, +/- 95% CI) | Outcome |
| --- | --- | --- |
| P1 | single - blank, early toxic at forget 0.001 = -0.89 +/- 0.05 | Pass |
| P2 | gap at forget 0.01 - gap at 0 = +0.26 +/- 0.05 | Pass |
| P3 | many fear at 0.003, gen 5 - gen 1 = +0.07 +/- 0.03 | Pass |
| P4 | many fear at gen 11, forget 0.003 - 0 = -0.08 +/- 0.04 | Fail: the premise was wrong; `many` holds no relative fear even at forget 0 |
| P5 | richest at 0.003, gen 11 - half of gen 5 = +0.73 +/- 0.02 | Pass |
| P6 | tendency_only - blank, ticks per visit = -0.11 +/- 0.02 | Pass |
| P7 | other_world fear of old spot at gen 11 = +0.23 +/- 0.14 | Pass |
| P8 | many - blank, fear of old spot at gen 11 = -0.03 +/- 0.04 | Fail: v2's memory result for `many` does not survive the fair measure |

Exploratory behaviour (ticks on the old spot, generations 7-11, versus `blank`):
`many` -6.9 +/- 0.5 at forget 0 and +3.6 +/- 0.4 at forget 0.001; `richest`
-16.5 +/- 0.6 at forget 0 and -6.2 +/- 0.6 at forget 0.001. So avoidance of the
now-safe spot is real in behaviour without forgetting, and light forgetting
removes it for blended souls but only reduces it for the richest soul.
