# Soul inheritance v12: a fair test of the live moment

Written before any v12 code exists. Builds on v11 (`soul_identity.py`) by subclassing, with
`src/` and every earlier script unchanged.

## Why v12

v11 asked what carries the individual: soul, memory or the live moment (the working stand-in
for consciousness). It reported that soul + memory carry the whole individual and the live
moment carries almost nothing (identity 0.02). That last part was wrong, as logged in the
correction at the end of `PREDICTIONS_v11.md`:

- Only 9-10% of tested critters had any live state when tested. For the rest, copying the
  live state copied nothing, so the 0.02 measured how often a moment existed, not what it
  carried.
- Split after the fact by critters that were mid-focus, the live state alone carried 0.49
  (explore) and 0.38 (confirm) of the individual in the first 20 ticks.
- v11's live state held only a choice soul and memory had already made, it lasted 20 ticks
  of a 200-tick test, and its strength was never checked before the run.

v12 gives the moment a fair test. Its live state is present in nearly every critter at all
times, has content of its own (built from what just happened to this critter, not from its
soul), acts on most moves, and is set to a strength comparable to memory before any explore
seed is run.

How strong a designed part is, is a choice, not a finding (v11's memory weight was too). So
v12 does not ask "how much does the moment carry?" as its main question. It sets the moment
to a fair strength and asks what only a fair test can answer:

1. **Does the moment last?** Is it strong at first and fading, while soul and memory hold?
   That is the cleanest line this world can draw between "who you are right now" and "who
   you are for good".
2. **Is the moment individual?** Does a critter's own moment carry more than someone
   else's?
3. **Which part of the moment carries it:** its feelings (mood) or what it is in the middle
   of doing (its plan)?

## The world

v11's world, unchanged: v5's harsh world with `dead_100` souls, 3000 ticks, the world change
at tick 1500. Soul and memory are exactly as in v11 (memory weight 0.05, fading over 100
ticks, 20 events kept), so their results can be compared with v11's.

A pre-check on seed 9999 (v11 code, ticks 1000-1200), made before this file was written to
see whether a mood built from pain and meals would differ between critters: critters were
hurt (tick gain below -2) on 0.5% of critter-ticks and ate (gain above +2) on 1.5%. Pain and
meals are rare, separate events, so a mood built from them is individual, not the same in
every critter.

## The live state, as working parts

The live state (L) has two parts. Both die with the critter unless an assay copies them.

**Mood**, two feelings, always present to some degree:
- **alarm** `a`: on a tick with pain (gain < -2), `a += 0.5 * (1 - a)`; otherwise it fades,
  `a *= exp(-1/30)`.
- **contentment** `c`: on a tick with a meal (gain > +2), `c += 0.5 * (1 - c)`; otherwise
  `c *= exp(-1/30)`.

After one event each stays above 0.05 for about 70 ticks. This is shorter than memory's 100
ticks and much shorter than the soul, which is the point: the moment is fast.

Mood acts on two things:
- **How often it steers:** the chance of making a steering decision becomes
  `0.3 + 0.6 * caution + MOOD_STEER * a`, capped at 1. An alarmed critter acts deliberately.
- **Whether it stays or leaves:** when choosing among its own zone and the neighbours, its
  own zone's value gets `- FLEE * a + SATED * c`. Alarm pushes it out of where it is;
  contentment holds it there. This has no location memory: it is about *here, now*.

Starting weights: `MOOD_STEER = 0.3`, `FLEE = 3.0`, `SATED = 3.0`. They are on the same scale
as the soul's values (gain per tick) and memory's pull (0.05 x 40 = 2 for a fresh meal).

**Plan**, what it is in the middle of doing:
- A critter with no plan that makes a steering decision picks a goal zone (its own zone or
  a neighbour) from soul + memory + mood, as above. It then holds that goal for
  `PLAN_TICKS = 40` ticks.
- While it holds a goal, it heads for the goal zone's centre each tick if it is outside the
  goal zone, and takes a random step if it is inside. So a goal of its own zone is a plan to
  stay; a goal next door is a plan to go there and then stay.
- A plan ends when its ticks run out, or at once on a flinch.
- With no plan and no steering decision, it takes a random step, as in v5.

Changes from v11's focus, all chosen so the moment is present and acting: plans last 40
ticks, not 20; they do not end on arrival; and "stay here" is a plan too. Expected effect: a
critter has a plan most of the time.

The hurt flag (this tick's pain, which can cause a flinch) stays part of the live state, as
in v11.

## The replacement test (assays)

As in v11: at ticks 1000, 1250, 2000 and 2500, targets aged 100 or more are picked; for each,
the world is deep-copied for every run, the target's mind is replaced, and the copy runs 200
ticks. D = mean distance in px from the original's path (the reference run, chance stream
A). Every condition runs on chance stream B. Positions freeze at death.

Changes from v11:
- **8 targets per assay time** (v11: 5), for more power on the moment's effects.
- **No body swaps.** v11 found the body carried nothing that showed (P8 failed on both seed
  sets), and dropping them pays for the extra targets.
- New runs aimed at the moment.

Runs per target (all in its own body):

| Run | Kept from the target's own mind |
|---|---|
| `none` | nothing (the floor) |
| `S`, `M`, `L`, `S+M`, `S+L`, `M+L` | those layers |
| `S+M+L` | everything (the ceiling: the original carrying on with fresh chance) |
| `S+M+L_other` | own soul and memory, plus **another critter's** whole live state |
| `S+M+Lmood` | own soul and memory, plus own mood only (no plan, no hurt flag) |
| `S+M+Lplan` | own soul and memory, plus own plan only (no mood, no hurt flag) |

Plus the reference run and the machinery check, so 13 runs per target. The other critter is
picked at random among the living, as v11's partner.

## Measures

- D per window: **ticks 1-20, 21-50, 51-100, 101-200**, plus v11's early (1-20), late
  (21-200) and full (1-200).
- **Identity** per window, as v11: `I = (D_none - D) / (D_none - D_S+M+L)`, using means over
  seeds; 1 = as close as the original carrying on, 0 = as far as an empty mind.
- At each target, recorded at the assay start: whether it has a plan (and whether the plan
  is to stay or to go), alarm, contentment, memory events, age.
- In the base run, per window: moves driven by a plan, steering decisions, decisions whose
  choice mood changed (compared with soul + memory alone), decisions memory changed
  (compared with soul alone), and steering decisions alarm caused (the random draw fell
  between the chance without alarm and the chance with it). No extra random draws are used
  for any of this.

## Strength gate (before explore, seed 9999 only)

This is the check v11 never made. It runs on the smoke test seed only, blind to every
explore and confirm seed.

1. **Present:** at least 90% of targets have a live state at the assay start: a plan, or
   alarm at least 0.05, or contentment at least 0.05.
2. **Comparable to memory:** removing the live state from a full mind must shift paths in
   ticks 1-20 by at least three quarters as much as removing memory does:
   `D(S+M) - D(S+M+L) >= 0.75 x (D(S+L) - D(S+M+L))`, means over the seed's targets.

**Tuning rule, fixed now:** if the gate fails, multiply `MOOD_STEER`, `FLEE` and `SATED` by 2
(the steering chance stays capped at 1) and rerun seed 9999. At most three rounds. If it still
fails, stop and report to Matt before any explore seed is run. `PLAN_TICKS`, the soul and
memory are never tuned. Whatever weights pass are logged here and frozen before explore.

## Measure checks (read before any prediction)

1. **Machinery:** every `S+M+L` stream-A run equals its reference at every tick.
2. **A mind must matter:** over the full window, `D(none) - D(S+M+L)` is clearly positive.
   If not, P1-P10 are reported as unreadable.
3. **The moment is present:** at least 90% of targets have a live state at the assay start,
   as in the gate. If not, P1-P3 and P5-P9 are reported as weak tests.
4. **The moment stays comparable:** the gate's strength ratio, computed on the run itself
   with paired seeds. If it is below 0.75, P1-P3 and P5-P9 are reported as weak tests.

## Rules

- **Reproduction checks first.**
  - With mood weights 0, plans in v11's form (20 ticks, ending on arrival, no stay plans)
    and v11's 5 targets, v12 must equal v11 run for run, on the base rows and on every assay
    row for the runs both share. This uses the committed v11 explore CSVs, seeds 0 and 1.
  - Through v11, the chain reaches v5: with memory off and plans off, the base rows must
    equal v5's `dead_100`. The explore run repeats this check on seeds 0 and 1 before
    reporting.
  - With assays on, the base run's rows must equal the base run with assays off.
  - A 1e-12 nudge to any value must make each check fail.
  - Unit checks: alarm and contentment rise and fade as stated; each mood channel changes
    exactly what it should; plans hold for 40 ticks, keep going after arrival, and end on a
    flinch; stay plans head back into the zone; each layer, and each part of the live
    state, is copied and blanked alone; a borrowed live state is the partner's.
  - No new random draws: mood changes only thresholds and values, never the number or order
    of draws.
- **Smoke test on seed 9999 only**, blind, to run the strength gate and to time it. If a seed
  takes more than 15 minutes on one core, targets drop to 5 per assay time, decided before
  the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them, before the confirm run.
- **Confirm once on seeds 8000-8059.** No version has run these. Report the result whatever
  it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.
  Pairs are by seed.
- **Pre-set splits, reported but not scored:** every prediction's measure is also reported
  split by whether the target had a plan at the start (stay plan / go plan / none), and by
  whether its alarm or contentment was at least 0.05. v11's mistake was to read only the
  pooled number; v12 shows both.

## Predictions

Identity scores are read from means over seeds. D differences are paired by seed.

| | Prediction | Measure | Passes if |
|---|---|---|---|
| P1 | The moment carries the individual *now* | `D(L) - D(none)`, ticks 1-20 | clearly below 0 |
| P2 | ...and a real share of it | identity of `L`, ticks 1-20 | at least 0.25 |
| P3 | The moment fades | identity of `L`, ticks 101-200, vs ticks 1-20 | less than half |
| P4 | Soul + memory hold | identity of `S+M`, ticks 101-200 | at least 0.75 |
| P5 | Without its moment, it is not the same one at first | `D(S+M) - D(S+M+L)`, ticks 1-20 | clearly above 0 |
| P6 | The moment is individual: its own beats another's | `D(S+M+L_other) - D(S+M+L)`, ticks 1-20 | clearly above 0 |
| P7 | Another's moment misleads | `D(S+M+L_other) - D(S+M)`, ticks 1-20 | clearly above 0 |
| P8 | Feelings carry part of the moment | `D(S+M+Lmood) - D(S+M)`, ticks 1-20 | clearly below 0 |
| P9 | The plan carries part of the moment | `D(S+M+Lplan) - D(S+M)`, ticks 1-20 | clearly below 0 |
| P10 | Soul and memory each still carry a real share | identity of `S` and of `M`, full window | each between 0.25 and 0.75 |

**How each could fail, and what that would mean:**
- **P1, P2:** even a present, acting moment does not make a copy follow the original's
  path. That would mean the moment steers the critter but not in a way that is *its own*:
  any fresh mood would do as well.
- **P3:** the moment's mark lasts. Paths that split early may stay split, so a lasting
  effect could be divergence, not memory. The window table shows which: a moment that is
  truly gone stops adding distance after its first ~70 ticks.
- **P4:** with a stronger moment, the copy without it drifts away early and never comes
  back. That would mean the moment is not just the surface of the individual but changes
  where its life goes.
- **P5:** soul + memory already decide what the moment would do, so copying the moment
  adds nothing. That would mean the moment is derived from the soul after all.
- **P6, P7:** a moment is generic: any alarm or contentment does the same, or another's plan
  is harmless because the copy drops it fast. P7 could fail while P6 passes if a borrowed
  moment is merely useless rather than misleading.
- **P8, P9:** one part of the moment does all the work.
- **P10:** with a stronger moment taking a share, soul or memory alone may fall outside
  the range seen in v11 (0.47-0.57).

**My bet, stated before any result:** the moment carries a real share at first (P1, P2, P5),
is individual (P6), and fades while soul and memory hold (P3, P4), so the line between "you
right now" and "you for good" shows up cleanly. I am least sure of P3: paths that split stay
split, so a moment can leave a lasting mark without lasting itself. I expect the plan to
carry more than the mood (both P8 and P9 pass, the plan by more), because a plan acts every
tick and mood only at decisions. I expect P7 to pass narrowly.

## Smoke test, strength gate and checks

(Filled in after the script is written, before any explore seed is run.)
