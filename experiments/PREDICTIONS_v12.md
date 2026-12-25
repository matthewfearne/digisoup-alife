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

### First smoke test (seed 9999): the gate passed, but mood never acted

All checks passed first (see the second smoke test below for the final run of each). The first
smoke run on seed 9999 took 267 s and passed the strength gate as written: the moment was
present in 93.8% of targets, and removing it shifted ticks 1-20 by 6.7 px against memory's
3.9 px (ratio 1.70).

The gate checked the live state as a whole, not its parts, and the whole was all plan:

- Plans drove 92.4% of moves. Only 2.6% of moves were fresh steering decisions, and mood, as
  first written, acted only at those decisions (the steering chance and the stay-or-leave
  values). It changed 1.9% of them, about one move in 2,000.
- `S+M+Lmood` gave exactly the same paths as `S+M` for all 32 targets (mood changed the
  path of 0 of 32), and `S+M+Lplan` exactly the same as the full mind.

So mood was present but inert: the same mistake as v11's live state, moved to a new place.
P8 would have tested a part that never acts. The tuning rule (doubling the weights) cannot
fix a channel that never fires, so this is a design fault, not a weight question.

**Disclosure:** the smoke report was meant to show only the checks and the gate, but it
printed the distance table for seed 9999 first. That is how the fault was seen. Seed 9999 is
the smoke seed, not an explore or confirm seed, and no explore or confirm seed had been run.

### Changes after the first smoke test, before any explore seed

1. **Mood acts on every move.** On every move except a flinch (plan moves and random steps
   alike), the stride becomes `max(1, round(stride x (1 + STRIDE x a - SETTLE x c)))`, with
   `STRIDE = 1.0` and `SETTLE = 0.5`. Alarm makes the critter agitated (longer strides),
   contentment makes it settled (shorter strides). This changes the size of random steps, not
   the number of random calls.
2. **Alarm can break a plan to stay.** A critter on a stay plan with alarm at least 0.25 drops
   the plan, so it re-decides with alarm pushing it out of its zone.
3. **The steering-chance and stay-or-leave channels stay** as first written.
4. **A strength check for each part (measure check 5), added to the gate:** for mood alone
   (`S+M+Lmood`) and the plan alone (`S+M+Lplan`), each must
   - change the ticks 1-20 path of at least 25% of targets, compared with `S+M`, and
   - carry at least 0.25 of the whole moment's effect in ticks 1-20:
     `(D(S+M) - D(S+M+part)) / (D(S+M) - D(S+M+L)) >= 0.25`.
   On the explore and confirm runs, a part that fails check 5 makes its prediction (P8 for
   mood, P9 for the plan) a weak test.
5. **Tuning rule for check 5:** if mood fails it on seed 9999, multiply all five mood weights
   by 2 (SETTLE capped at 0.75, the steering chance capped at 1) and rerun seed 9999, at most
   three rounds. If it still fails, stop and report to Matt before any explore seed. The plan
   and `PLAN_TICKS` are not tuned; if the plan part fails, stop and report.
6. **The smoke report no longer prints the distance table**, only the checks and the gate.

Unit checks added for the new channels: at alarm 0.5 a 10-px stride becomes 15, at
contentment 0.5 it becomes 8; a stay plan with alarm 0.24 is kept and with alarm 0.25 ends.
With mood weights 0, both channels are off, so the reproduction checks are unchanged.

### Checks after the changes

- **Reproduction vs v11** (mood weights 0, plans in v11's form, 5 targets, seeds 0-1): 60
  base rows (2,340 values) and 320 assay rows (8,320 values) equal v11's committed explore
  data, 0 mismatches. A 1e-12 nudge is caught in each.
- **Reproduction vs v5** (memory, plans and mood off): 60 rows, 2,100 values, 0 mismatches;
  nudge caught.
- **No leaks** (seed 0, v12 settings, 2 targets per assay, 2,300 ticks): the base run with
  assays equals the base run without, 989 values, 0 mismatches; nudge caught. Machinery exact
  6 of 6; 11 runs per target.
- **Unit checks**, all as specified: alarm 0.5 after one pain, 0.75 after two, 0.276 after 30
  calm ticks; contentment 0.5 after a meal, 0.050 after 69 ticks; calm choice among ties,
  alarm leaves its zone, contentment stays; mood that does not change the choice leaves the
  random state unchanged; steering chance 0.30 calm, 0.60 at full alarm; a go plan from the
  zone centre reaches its goal at tick 21, holds 39 ticks and stays in the goal zone; a flinch
  ends a plan; a stay plan brings a critter back into its zone; a fresh steering decision sets
  a 39-tick plan; stride and alarm-break as above; each run installs exactly its parts and
  never touches the body; `S+M+L_other` carries the partner's live state.

### Second smoke test (seed 9999, after the changes): gate FAILED

325 s. Machinery exact 32 of 32; a mind matters (+149.4 px); the moment present in 96.9% of
targets (stay plan 81.2%, go plan 12.5%, mood present 37.5%). Mood now changed the stride on
47.3% of moves, and alarm ended 2,171 stay plans in the base run.

- **Check 4 failed:** removing the whole moment shifted ticks 1-20 by -0.5 px, removing
  memory by +3.5 px (ratio -0.14, needs 0.75).
- **Check 5 was scored wrongly by the script:** both parts' effects were negative (mood -0.8
  px, plan -2.4 px, so adding them moved the copy *further* from the original in ticks 1-20),
  and dividing by the negative whole made them look like large positive shares, so the script
  printed OK. Fixed before any tuning round: a part now also needs a positive effect. Read
  correctly, both parts failed check 5. (Its labels also printed "ood" and "lan", a slicing
  typo, fixed.)

Following the tuning rule as written: all five mood weights x2 (SETTLE capped at 0.75, the
steering chance at 1), rerun seed 9999, at most three rounds (x2, x4, x8), stopping at the
first pass. If none passes, stop and report to Matt before any explore seed.

### Tuning rounds (seed 9999) and frozen weights

| Round | Present | Check 4 ratio | Mood: paths changed / share of effect | Plan: paths changed / share | Gate |
|---|---|---|---|---|---|
| x2 | 100.0% | 3.07 (4.9 vs 1.6 px) | 62.5% / 0.49 (+2.4 px) | 90.6% / 0.44 (+2.2 px) | **PASS** |
| x4 | 93.8% | 1.46 (2.8 vs 1.9 px) | 62.5% / 0.43 (+1.2 px) | 87.5% / 0.69 (+1.9 px) | PASS |
| x8 | 93.8% | 3.41 (5.3 vs 1.6 px) | 46.9% / -0.21 (-1.1 px) | 90.6% / 0.90 (+4.8 px) | FAIL (mood) |

The rule said stop at the first pass. The loop that ran the rounds ran all three before I
read any of them (a slip in the loop, not a choice); the first pass, x2, is taken and the
later rounds are ignored. **Frozen for explore and confirm:** `MOOD_STEER = 0.6`, `FLEE = 6`,
`SATED = 6`, `STRIDE = 2`, `SETTLE = 0.75`; `PLAN_TICKS = 40`, soul and memory as v11. With
these, the no-leak check was rerun: 989 values equal, nudge caught, machinery exact 6 of 6.

**What the gate does and does not show.** All of these effects are a few pixels on paths that
stray 30-40 px in ticks 1-20, measured on one seed with 32 targets and no confidence
interval. x4 passing and x8 failing on mood is not a steady trend, which suggests noise. So
the gate shows that both parts of the moment now act (mood changes the stride on about half
of all moves and the path of most targets; the plan drives about 92% of moves), not that
their strength is pinned down. Measure checks 4 and 5 on the explore and confirm runs, paired
over seeds with confidence intervals, are the real strength test, and their flags decide
which predictions are weak tests.

**A side effect to keep in view:** with 40-tick plans that include staying, plans drive about
92% of moves and fresh steering decisions are 3-4% of moves (v11: about 30%). Soul and memory
now act mainly through which goal each plan picks. That makes v12's critters a different
mind from v11's, so P10 (soul and memory each 0.25-0.75) is a check in this world, not a
straight replication of v11's numbers.

Smoke timing: 325 s per seed on one core at the first weights, under the 15-minute limit;
targets stay at 8.

## Explore result (seeds 0-29)

An earlier explore launch was cut off when a session ended; it wrote no output and no file,
so no explore result was seen before this run. 1,195 s, 960 targets (32 per seed).
Reproduction vs v5 (seeds 0-1): 2,100 values, 0 mismatches, PASS.

**Measure checks: all OK.** Machinery 960 of 960; a mind matters (+166.6 +/- 13.1 px); the
moment present in 95.7% of targets (stay plan 84.8%, go plan 6.9%, none 8.3%; mood present
47.6%); removing the moment shifts ticks 1-20 by 4.5 px against memory's 2.3 px (ratio 1.97);
mood changed the path of 50.0% of targets and carries 0.44 of the moment's early effect, the
plan 91.2% and 0.72. In the base run mood changed the stride on 47.7% of moves.

**Identity by window** (1 = the original carrying on, 0 = an empty mind):

| Run | 1-20 | 21-50 | 51-100 | 101-200 | full |
|---|---|---|---|---|---|
| L (moment only) | **0.90** | 0.74 | 0.59 | 0.48 | 0.55 |
| S (soul only) | 0.33 | 0.40 | 0.46 | 0.48 | 0.46 |
| M (memory only) | 0.66 | 0.67 | 0.64 | 0.60 | 0.62 |
| S+M | 0.89 | 0.94 | 0.96 | 0.96 | 0.96 |
| S+M+L_other | -0.11 | 0.18 | 0.49 | 0.62 | 0.52 |
| S+M+Lmood | 0.94 | 0.98 | 1.00 | 1.01 | 1.01 |
| S+M+Lplan | 0.97 | 0.98 | 0.97 | 0.98 | 0.98 |

**Predictions: 9 of 10 passed.**

| | Result | |
|---|---|---|
| P1 moment carries the individual now | -38.2 +/- 3.4 px | PASS |
| P2 a real share (>= 0.25) | 0.90 | PASS |
| P3 fades to under half by ticks 101-200 | 0.90 -> 0.48 | **FAIL** (narrowly) |
| P4 S+M hold (>= 0.75 at 101-200) | 0.96 | PASS |
| P5 without its moment, not the same at first | +4.5 +/- 1.4 px | PASS |
| P6 own moment beats another's | +46.9 +/- 3.0 px | PASS |
| P7 another's moment misleads | +42.4 +/- 3.1 px | PASS |
| P8 mood carries part | -2.0 +/- 1.0 px | PASS |
| P9 plan carries part | -3.2 +/- 1.6 px | PASS |
| P10 S and M each 0.25-0.75 | S 0.46, M 0.62 | PASS |

**P3, looked at properly (analysis chosen after seeing results).** Identity is a level: how
far the copy is from the original so far. A moment that has stopped acting still leaves the
copy where it put it, so its level stays up even once it does nothing. The question P3 was
after is whether the moment is *still acting*, which is a rate: how fast the copy strays.
Compared with an empty mind, bucket by bucket (paired by seed), the moment-only copy strays
clearly slower until about tick 70 (ticks 51-60: -10.2 +/- 3.7 px; 61-70: -4.2 +/- 3.2), and
from about tick 80 on it strays at the empty mind's rate (every bucket's CI includes 0). Over
ticks 101-200 its drift is +0.025 +/- 0.115 px/tick against the empty mind. The soul is still
acting there (-0.200 +/- 0.127 px/tick); memory's late effect is not clear (-0.062 +/- 0.103),
which fits its 100-tick fade. So on these seeds the moment stops acting after about 70-80
ticks, and the 0.48 it still shows late is the head start it left, not a moment that lasts.
This is a lead for the confirm seeds (O1-O3 below), not a pass for P3.

**Pre-set splits (not scored).** Where the target was mid-way through a go plan (66
targets), the moment was decisive and short: P5 +17.6 +/- 7.5 px, P9 -18.7 +/- 8.1 px, and L's
identity fell from 0.97 to 0.20 by ticks 101-200. Where it had no plan (80 targets), copying
the plan did nothing, as it should (P9 +0.0). With mood present (457 targets) the moment-only
identity stayed higher late (0.98 -> 0.67) and memory carried far more than the soul (M 0.98,
S 0.16); with mood absent (503) the reverse (S 0.69, M 0.35). Recent meals sit in memory as
well as in contentment, so where a critter has just eaten, its recent past carries it.

**What the explore seeds show, before confirm:**
- In the instant, the moment carries more of the individual than anything else: on its own
  0.90 of the next 20 ticks, against memory 0.66 and soul 0.33.
- It stops acting after about 70-80 ticks; soul keeps acting to the end. That is the line
  between "who you are right now" and "who you are for good" in this world (by rate, not by
  P3's level, so not yet a scored result).
- A moment is individual: another critter's moment makes a copy with its own soul and memory
  worse than an empty mind for the first 20 ticks, and the copy only drifts back towards
  itself as its own soul and memory take over (-0.11 -> 0.62).

**Caveats.**
- How strong the moment is, was set by the gate (mood weights x2). "0.90" is a property of
  that setting, not of moments in general. What does not depend on the setting so directly:
  that it stops acting while the soul goes on, and that it is individual.
- A borrowed moment's plan points at the partner's goal zone, which is somewhere else, so
  P6/P7 mostly show that someone else's plan marches you off to the wrong place. v12 has no
  run that borrows only another's mood, so the borrowed result cannot be split into feeling
  and plan.
- Plans drive about 92% of moves, so soul and memory act mostly through which goal each plan
  picks; this mind differs from v11's.
- "Null" observations (O1, O3, O8, O9) only say no difference was found, not that there is
  none; O1's CI (+/- 0.115 px/tick) is about half the soul's late effect, so a small lingering
  moment is not ruled out.

## Changes after explore (logged before the confirm run)

No change to the world, mind, weights, runs, measures or predictions. Ten observations seen
on the explore seeds are added to the report, to be checked on the confirm seeds, not scored.
"Drift" = (D at ticks 191-200 - D at ticks 101-110) / 90, px per tick. "Holds" means: clearly
below 0 (lt), clearly above 0 (gt), or CI includes 0 (null).

| | Observation | Measure | Explore | Rule |
|---|---|---|---|---|
| O1 | The moment stops acting late | drift(L) - drift(none) | +0.025 +/- 0.115 | null |
| O2 | The soul still acts late | drift(S) - drift(none) | -0.200 +/- 0.127 | lt |
| O3 | Memory has stopped acting late too | drift(M) - drift(none) | -0.062 +/- 0.103 | null |
| O4 | The moment alone beats memory alone at first | D(L) - D(M), 1-20 | -10.5 +/- 2.9 | lt |
| O5 | Another's moment is worse than an empty mind at first | D(S+M+L_other) - D(none), 1-20 | +4.6 +/- 3.8 | gt |
| O6 | Adding the moment brings a full copy closer over the whole test | D(S+M+L) - D(S+M), full | -7.0 +/- 4.7 | lt |
| O7 | Mood's mark lasts | D(S+M+Lmood) - D(S+M), full | -7.9 +/- 3.6 | lt |
| O8 | The plan's mark does not last | D(S+M+Lplan) - D(S+M), full | -2.9 +/- 4.3 | null |
| O9 | Plan and mood carry alike at first | D(S+M+Lplan) - D(S+M+Lmood), 1-20 | -1.2 +/- 1.8 | null |
| O10 | Another's moment harms over the whole test | D(S+M+L_other) - D(S+M), full | +72.9 +/- 6.9 | gt |

Re-printing the report from the explore CSVs gives the same measure checks and predictions,
and all ten observations hold on the explore seeds by construction.

## Confirm result (held-out seeds 8000-8059, run once)

2,522 s, 1,914 targets (31.9 per seed).

**Measure checks: all OK.** Machinery 1,914 of 1,914; a mind matters (+161.1 +/- 7.7 px); the
moment present in 96.3% of targets (stay plan 87.0%, go 6.4%, none 6.6%; mood present 46.8%);
removing the moment shifts ticks 1-20 by 4.4 px against memory's 2.0 px (ratio 2.16); mood
changed the path of 48.9% of targets and carries 0.49 of the moment's early effect, the plan
92.8% and 0.67.

**Identity by window:**

| Run | 1-20 | 21-50 | 51-100 | 101-200 | full |
|---|---|---|---|---|---|
| L (moment only) | **0.90** | 0.77 | 0.59 | 0.49 | 0.56 |
| S (soul only) | 0.37 | 0.42 | 0.43 | 0.46 | 0.45 |
| M (memory only) | 0.69 | 0.72 | 0.68 | 0.64 | 0.66 |
| S+M | 0.90 | 0.95 | 0.96 | 0.95 | 0.95 |
| S+M+L_other | -0.12 | 0.18 | 0.47 | 0.58 | 0.49 |
| S+M+Lmood | 0.95 | 0.98 | 0.99 | 0.99 | 0.98 |
| S+M+Lplan | 0.97 | 0.99 | 0.98 | 0.98 | 0.98 |

**Predictions: 9 of 10 passed, the same nine as on explore.**

| | Explore | Confirm | |
|---|---|---|---|
| P1 moment carries the individual now | -38.2 +/- 3.4 | -38.7 +/- 2.0 | PASS |
| P2 a real share (>= 0.25) | 0.90 | 0.90 | PASS |
| P3 fades to under half by 101-200 | 0.90 -> 0.48 | 0.90 -> 0.49 | **FAIL** both |
| P4 S+M hold (>= 0.75) | 0.96 | 0.95 | PASS |
| P5 without its moment, not the same at first | +4.5 +/- 1.4 | +4.4 +/- 0.8 | PASS |
| P6 own moment beats another's | +46.9 +/- 3.0 | +48.1 +/- 2.3 | PASS |
| P7 another's moment misleads | +42.4 +/- 3.1 | +43.7 +/- 2.2 | PASS |
| P8 mood carries part | -2.0 +/- 1.0 | -2.2 +/- 0.6 | PASS |
| P9 plan carries part | -3.2 +/- 1.6 | -3.0 +/- 0.8 | PASS |
| P10 S and M each 0.25-0.75 | S 0.46, M 0.62 | S 0.45, M 0.66 | PASS |

**Observations: 8 of 10 held.**

| | Explore | Confirm | |
|---|---|---|---|
| O1 the moment stops acting late (drift, null) | +0.025 +/- 0.115 | -0.043 +/- 0.086 | holds |
| O2 the soul still acts late (drift, lt) | -0.200 +/- 0.127 | -0.177 +/- 0.083 | holds |
| O3 memory has stopped acting late (drift, null) | -0.062 +/- 0.103 | -0.102 +/- 0.066 | **not clear**: memory is still acting |
| O4 moment alone beats memory alone at first | -10.5 +/- 2.9 | -9.1 +/- 1.6 | holds |
| O5 another's moment worse than empty at first | +4.6 +/- 3.8 | +5.2 +/- 2.0 | holds |
| O6 adding the moment helps over the whole test | -7.0 +/- 4.7 | -7.4 +/- 3.0 | holds |
| O7 mood's mark lasts | -7.9 +/- 3.6 | -4.9 +/- 2.2 | holds |
| O8 the plan's mark does not last (null) | -2.9 +/- 4.3 | -4.7 +/- 2.8 | **not clear**: its mark lasts too |
| O9 plan and mood alike at first (null) | -1.2 +/- 1.8 | -0.8 +/- 0.9 | holds |
| O10 another's moment harms over the whole test | +72.9 +/- 6.9 | +75.0 +/- 7.0 | holds |

**When the moment stops acting (exploratory, the same reading as on explore).** Bucket by
bucket against an empty mind, the moment-only copy strays clearly slower until about tick 60
(ticks 51-60: -5.3 +/- 2.3 px), catches up a little in ticks 71-90 (+4.8 +/- 1.6, +2.5 +/-
1.7), and from then on strays at the empty mind's rate, with one of the last eleven buckets
clearly off (ticks 141-150, -3.2 +/- 1.9), about what chance gives.

**What v12 settles (held on both seed sets):**
1. **In the instant, the moment carries more of the individual than anything else.** On its
   own it carries 0.90 of the next 20 ticks, against memory 0.66-0.69 and soul 0.33-0.37.
   Even with soul and memory in place, leaving it out makes a clear difference at first
   (P5) and over the whole test (O6).
2. **It stops acting within about 60-80 ticks; the soul and memory go on.** The moment-only
   copy ends up straying at an empty mind's rate (O1), while the soul (O2) and, on the confirm
   seeds, memory (O3 not clear on the null side: -0.102 +/- 0.066) still slow it to the end.
   P3, which asked this by identity level, failed on both seed sets because a moment that has
   stopped still leaves the copy where it put it (0.90 -> 0.48-0.49).
3. **A moment is individual, and someone else's takes you over.** With its own soul and
   memory but another critter's moment, a copy is further from itself than an empty mind for
   the first 20 ticks (O5), and only drifts back to 0.58 by ticks 101-200 as its own soul and
   memory take over.
4. **Both parts of the moment carry it, about equally at first** (P8, P9, O9). Both leave a
   mark that lasts on top of soul and memory (O7 holds; O8, the plan's mark not lasting, was
   wrong on the confirm seeds).

**Limits.**
- How much the moment carries in the instant (0.90) follows from the strength the gate set.
  What depends on it less: that the moment stops acting while soul and memory go on, and
  that it is individual.
- O1 is a null result. On the confirm seeds its CI reaches -0.129 px/tick, about three
  quarters of the soul's late effect, so a small lingering moment is not ruled out. What is
  clear is the bucket pattern: strong, then gone within about 60-80 ticks.
- The borrowed-moment result mixes feeling and plan, and a borrowed plan points at the
  partner's goal zone; v12 has no run that borrows only another's mood.
- Plans drive about 92% of moves, so this mind differs from v11's; v12 does not reproduce
  v11's numbers, it answers v11's open question in a world built to test it.
- Identity is behavioural: how closely a copy's path follows the original's.

## Correction (found while planning v13)

"What v12 settles", point 2, says the moment stops acting within about 60-80 ticks while the
soul and memory go on, and the explore section calls that the line between "who you are right
now" and "who you are for good". That timing was built in, not found:

- Mood fades with a 30-tick time constant and plans last 40 ticks, both set in this file. A
  moment that stops acting within 60-80 ticks is what those settings give.
- The soul's forgetting (0.001 per tick, set in v4) and memory's 100-tick fade (set in v11)
  are also settings.
- How much each part counts was set too, as the limits above already said for the 0.90.

So the "now versus for good" line restates the design. What v12 did find that was not built
in: a critter's own moment beats another's (P6), another's moment is worse than an empty mind
at first (O5), and the moment's mark outlasts the moment (O6, O7). v13 lets evolution set
each part's pace and strength, to test whether the line appears without my settings.
