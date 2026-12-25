# Soul inheritance v13: let evolution set the soul, memory and moment

Written 2026-12-25, before any v13 code exists. Builds on v12 (`soul_moment.py`) by
subclassing, with `src/` and every earlier script unchanged.

## Why v13

v11 and v12 asked what carries the individual: soul, memory or the live moment (the working
stand-in for consciousness). v12 reported that the moment carries most of the individual in
the instant (0.90 of the next 20 ticks) but stops acting within about 60-80 ticks, while the
soul goes on. It called that the line between "who you are right now" and "who you are for
good".

**I set that line myself.** Re-reading v12 to plan this:

- The moment fades because I built it to: mood decays with a 30-tick time constant and plans
  last 40 ticks. A moment that stops acting within 60-80 ticks is what those settings give.
- The soul lasts because I set its forgetting to 0.001 per tick (a half-life of about 700
  ticks) in v4. Memory fades over 100 ticks because I set that in v11.
- How much each part counts was also mine: the soul's scale from v4, memory's weight from
  v11, and the moment's strength from v12's tuning rule. v12's own caveats said the 0.90
  followed from that setting.

So v12's "now versus for good" result restates its design. What v12 found that was not
built in: a critter's own moment beats a borrowed one, a borrowed moment is worse than none,
and the moment leaves a mark that outlasts it.

v13 takes my hand off those settings. How long each part lasts and how much each counts
become inherited genes, and natural selection inside the sim sets them. Each gene has a
shadow copy that does nothing, to show how far genes move by chance. What stays designed is
only what each part *is*:

- **soul:** feelings about places (a value for each of the 25 zones, and caution); blended
  from the dead at birth, so it is the only part that passes across death;
- **memory:** the critter's own big events (where, when, how good or bad); dies with it;
- **moment:** its present state (alarm, contentment and its current plan); dies with it.

The questions:

1. **Does evolution make the moment fast and the soul slow by itself?** If it does, the split
   between "you right now" and "you for good" is real in this world, not something I put in.
   If it does not, the split was my invention.
2. **Does the soul's pace follow the world's?** In a world where dangers keep moving, old
   knowledge of places goes stale. If the soul's memory shortens there while the moment's
   pace stays put, each part has its own job: the soul tracks the world, the moment tracks
   what is happening to the critter.
3. **Is a moment set by nature still individual, and is a borrowed *feeling* (not only a
   borrowed plan) misleading?** v12 could not split a borrowed moment into feeling and plan,
   and a borrowed plan points at somewhere else.
4. **Does evolution keep the moment at all?** It may switch it off. That would also be an
   answer: in this world, as built, a moment does not pay.

## The world

v12's world: v5's harsh world (ten-times upkeep, cold zones free, two toxic zones at 3 per
tick, a blight zone at 8 per tick for 25 ticks of every 250, starting at tick 125), with v12's
critters and `dead_100` souls (a newborn's soul is a blend of 100 souls from the last 300
deaths). v5's one change at tick 1500 happens in both worlds. Runs last **20,000 ticks**
(about 36 generations: the population averages about 90 and makes about 16 births per 100
ticks in v12's world).

Two worlds, paired by seed:

| World | Dangers after tick 1500 |
|---|---|
| `still` | Never move again. Knowledge of where the toxic zones are stays true for good. |
| `restless` | Both toxic zones move every 500 ticks, at ticks 2000, 2500, ..., 19,500. |

In `restless`, each move takes the zone that stops being toxic back to the kind it had before
it became toxic (fertile for the zone v5's change already turned fertile), and the new toxic
zone is drawn from the zones that are not toxic and not the blight, by a generator seeded by
the seed alone (`random.Random(seed * 104_729 + 31)`), so the world's own random draws are
untouched. The new zone's food rots, as at v5's change. The blight and the cold, hot and
fertile zones never move in either world.

The two worlds are identical up to tick 1999.

## The genes

Every critter carries eight genes, each a number u between 0 and 1 mapped onto a range, so
that no part starts favoured:

| Gene | Range | What it sets | v12's value |
|---|---|---|---|
| `w_soul` | 0-2 x | how much the soul's zone values count when steering | 1 |
| `w_mem` | 0-2 x 0.05 | memory's pull per unit of remembered gain | 1 (0.05) |
| `w_mood` | 0-2 x | all five of v12's mood weights at once: how often alarm makes it steer, how much alarm pushes it out of its zone and contentment holds it there, how much alarm lengthens its stride and contentment shortens it | 1 |
| `tau_soul` | 3-3,162 ticks | the soul's forgetting: each zone value fades by `1 - 1/tau_soul` per tick | 1,000 |
| `learn_soul` | 0.01-1 | how fast the soul's value for the zone it is in moves toward this tick's gain | 0.2 |
| `tau_mem` | 3-3,162 ticks | how fast a remembered event's pull fades | 100 |
| `tau_mood` | 3-3,162 ticks | how fast alarm and contentment fade | 30 |
| `tau_plan` | 3-3,162 ticks (whole ticks) | how long a plan is held | 40 |

The four time genes share one range, `10^(0.5 + 3u)`, so all four start on the same footing:
uniform draws give a typical starting value of about 100 ticks for every part.
`learn_soul = 10^(-2 + 2u)`. The weights are `2u` times their base.

- **Starting genes:** the 50 starting critters draw each u uniformly from 0-1, from a gene
  generator seeded by the seed alone, so the starting genes are the same in both worlds of a
  seed. Spontaneous spawns draw fresh genes the same way.
- **Inheritance:** a child copies its parent's genes, then each u gets Gaussian noise (sd
  0.05), clipped to 0-1 (as v9). All gene draws use the gene generator, never the world's.
- **Shadow genes:** every critter also carries a shadow copy of all eight. Shadows start
  from their own draws, are inherited and mutate the same way, and do nothing. A real gene
  that ends up clearly away from its shadow was moved by selection.
- **Genes belong to the body.** In the replacement test (below), a copied mind is run with
  the target's own genes.
- **Fixed, as in v12:** what each part is and how it is written (the soul learns every tick
  from the zone it is in; memory keeps the last 20 events with gain above +2 or below -2;
  alarm and contentment jump halfway to 1 on pain or a meal), the soul's caution (v5's rise
  and fade), flinching, the pain threshold, plans ending on a flinch or when alarm reaches
  0.25 during a plan to stay, and DigiSoup's own genome.
- **A weight of 0 switches its part off:** with `w_soul = 0` every zone looks the same to the
  soul, so it adds nothing to a choice.
- **Limits kept from v12:** the steering chance is capped at 1 and a stride never drops below
  1 px, however large `w_mood` makes alarm's and contentment's effects.

## Phases and measures

Windows of 100 ticks as before. **Phase L (late) is ticks 15,000-19,999**; every gene
prediction uses it.

Per window, over living critters: the mean of each real gene and of each shadow (in u, and
the time genes also as log10 ticks), and all of v12's measures (moves driven by a plan,
steering decisions, decisions memory changed, decisions mood changed, stride changes, alarm
steers).

## The replacement test (assays)

v12's test, run on the evolved minds in phase L: at ticks **16,250, 17,250, 18,250 and
19,250**, 8 targets aged 100 or more are picked; for each, the world is deep-copied for every
run, the target's mind is replaced, and the copy runs 200 ticks. In `restless` those ticks
fall 250 ticks after a move and the runs end 50 ticks before the next one. D = mean distance
in px from the original's path (the reference run, chance stream A); every condition runs on
stream B. Identity per window `I = (D_none - D) / (D_none - D_S+M+L)`, means over seeds.

Runs per target, all in its own body, with its own genes:

| Run | Mind |
|---|---|
| `none` | nothing |
| `S`, `M`, `L`, `S+M`, `S+L`, `M+L` | those parts of its own mind |
| `S+M+L` | all of its own mind (the ceiling) |
| `S+M+L_other` | own soul and memory, another critter's whole moment |
| `S+M+Lmood` | own soul and memory, own mood only |
| `S+M+Lplan` | own soul and memory, own plan only |
| `S+M+Lplan+mood_other` | own soul, memory and plan, **another critter's mood** (new) |
| `S+M+Lmood+plan_other` | own soul, memory and mood, **another critter's plan** (new) |

Plus the reference and the machinery check: 16 runs per target. The other critter is picked at
random among the living, as in v11 and v12; the borrowed mood is read through the target's
own genes. Windows as v12: ticks 1-20, 21-50, 51-100, 101-200, and full. "Drift" = (D at
ticks 191-200 - D at ticks 101-110) / 90, in px per tick: how fast the copy is still straying
late in the test.

**A live moment:** a target has one if it has a plan, or alarm or contentment of at least
0.05, at the assay start. Every target's genes are recorded with it.

## Measure checks (read before any prediction)

1. **Machinery:** every `S+M+L` stream-A run equals its reference at every tick.
2. **A mind matters:** over the full window, `D(none) - D(S+M+L)` is clearly positive.
   If not, P7-P11 are reported as unreadable.
3. **Shadows do not tell the worlds apart:** for each shadow gene, `restless - still` in
   phase L has a 95% CI that includes zero. If any does not, P3 and P4 are flagged as
   unreliable before any prediction is read.
4. **Each part is alive.** A part is alive in a world if its weight gene's phase-L mean is at
   least 0.25 x (an eighth of its range) and removing it from a full mind clearly shifts
   ticks 1-20 in the assays: `D(M+L) - D(S+M+L)` for the soul, `D(S+L) - D(S+M+L)` for
   memory, `D(S+M+Lplan) - D(S+M+L)` for the mood. For the plan, which has no weight: plans
   drive at least 10% of moves in phase L, and `D(S+M+Lmood) - D(S+M+L)` is clearly above 0. If a part is not alive, every prediction that uses its time gene, or its
   identity, is reported as **"evolved away"**, not as a pass or a fail: its time gene feels
   no selection once it does nothing, so it drifts like a shadow, and a part that does
   nothing carries nothing for a reason that is itself the result.
5. **How often a moment is there:** the share of targets with a live moment is reported. v11
   failed because its moment was missing from 90% of targets and was read pooled. So P7-P11
   are scored on **targets with a live moment**, and the pooled result is reported beside
   them. How often evolution leaves a moment present is a result in its own right, not a
   flag.
6. **Selection is acting at all:** in each world, at least one of the eight real genes ends
   phase L clearly away from its shadow. If none does, P1-P6 for that world are reported as
   **"no selection seen in 36 generations"**. A gene result that fails because nothing moved
   is a weak test, not evidence that the line between the parts was my invention.

## Rules

- **Reproduction checks first.**
  - With every critter's genes set exactly to v12's values (set directly, not through the
    u mapping, which would not hit them exactly), mutation off and the world `still`, v13
    must equal v12 for 3,000 ticks with assays at v12's ticks and v12's runs, on seeds 0 and
    1: every base row and every assay row for the runs both share, against the committed v12
    explore CSVs. The explore run repeats this check before reporting.
  - `restless` must equal `still` row for row up to tick 1999.
  - With assays on, the base run's rows must equal the base run with assays off.
  - Gene draws never touch the world's random stream: a run whose genes are all set to v12's
    values but whose gene generator is also drawn from must still equal v12.
  - A 1e-12 nudge to any value must make each check fail.
  - Unit checks: each gene changes exactly what it should and nothing else (one critter, one
    tick, against hand-worked values); a weight of 0 switches its part off; inheritance and
    mutation stay in 0-1; shadows are inherited and mutated like real genes and change
    nothing; the restless moves happen at the stated ticks, pick legal zones and restore the
    old zone's kind; each new run copies or borrows exactly what it says.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it. Rules fixed
  now: if a seed (both worlds) takes more than 20 minutes on one core, targets drop to 6 per
  assay time; if more than 30 minutes, runs shorten to 15,000 ticks, with phase L at
  10,000-14,999 and assays at 11,250, 12,250, 13,250 and 14,250. Decided before explore and
  logged.
- **If a run dies out:** spawns go on as in v5, so a world can restart. Runs with no critters
  in any phase-L window are counted and reported; their genes for those windows are missing,
  not zero, and assays skip ticks with no eligible target.
- **Explore on seeds 0-29.** Log any change made after seeing them, before the confirm run.
- **Confirm once on seeds 9000-9059.** No version has run these. Report the result whatever
  it is.
- "Clear" means the paired 95% CI (1.96 x sd / sqrt(n)) excludes zero. Pairs are by seed.
  Gene measures are per-seed means over phase-L windows. Identity measures pool both worlds
  of a seed into one per-seed mean; each world is also reported on its own, not scored.
- **Pre-set reports, not scored:** each gene's mean, real and shadow, every 1,000 ticks, to
  show whether evolution has settled by phase L; and every identity measure split by world,
  by plan (stay, go, none) and by mood present or not.

## Predictions

Time genes are compared in log10 ticks. "Real minus shadow" for a comparison between two
genes means: (real gene A - real gene B) - (shadow A - shadow B), per seed. Shadows start
from the same spread for every gene, so this is zero unless selection moved one of them.

| | Prediction | Measure | Passes if |
|---|---|---|---|
| P1 | Evolution makes the soul slower than the mood | `tau_soul - tau_mood`, real minus shadow, phase L | clearly above 0 in both worlds |
| P2 | ...and slower than the plan | `tau_soul - tau_plan`, real minus shadow, phase L | clearly above 0 in both worlds |
| P3 | The soul forgets faster where dangers keep moving | `tau_soul`, restless - still | clearly below 0 |
| P4 | The soul's pace follows the world more than the mood's does | (`tau_soul` restless - still) - (`tau_mood` restless - still) | clearly below 0 |
| P5 | Evolution keeps the moment | `w_mood`, real minus shadow, phase L | clearly above 0 in both worlds |
| P6 | Evolution keeps the soul | `w_soul`, real minus shadow, phase L | clearly above 0 in both worlds |
| P7 | In the instant the moment carries more than the soul | `D(L) - D(S)`, ticks 1-20 | clearly below 0 |
| P8 | The soul is still acting after the moment has stopped | `drift(S) - drift(L)` | clearly below 0 |
| P9 | Its own moment beats another's | `D(S+M+L_other) - D(S+M+L)`, ticks 1-20 | clearly above 0 |
| P10 | A feeling is individual on its own | `D(S+M+Lplan+mood_other) - D(S+M+L)`, ticks 1-20 | clearly above 0 |
| P11 | Another's feeling is worse than none | `D(S+M+Lplan+mood_other) - D(S+M+Lplan)`, ticks 1-20 | clearly above 0 |

P7-P11 are scored on targets with a live moment (measure check 5), seeds pooled over both
worlds.

**How each could fail, and what that would mean:**
- **P1, P2:** the moment ends up as slow as the soul, or the soul as fast as the moment. Then
  this world draws no line between "now" and "for good" by itself, and v12's line was mine.
  A fast soul is possible: its value for the zone it is in already moves at `learn_soul` per
  tick, so evolution could make the whole soul a short-term thing and leave the long term to
  inheritance alone.
- **P3:** the soul's forgetting does not respond to moving dangers. Possible because the
  blight and the cold zones stay put in both worlds, so knowledge of them never goes stale;
  or because the inherited blend, not a critter's own forgetting, carries knowledge across
  the 500-tick moves.
- **P4:** the mood's pace responds to the moving dangers as much as the soul's does. Then the
  two parts do not have separate jobs.
- **P5:** the moment is switched off or weakened. In this world, as built, a moment would not
  pay. If its weight drifts like its shadow, the moment is neutral.
- **P6:** the soul is switched off, so the knowledge from the dead stops paying once a
  critter's own memory and moment can do the job. That would undercut v1-v5.
- **P7:** with nature setting the strengths, the soul carries as much as the moment in the
  instant, or more. v12's 0.90 was then a result of my tuning.
- **P8:** the soul stops acting as soon as the moment does, or the moment keeps acting as long
  as the soul. That fails the line between "now" and "for good" on behaviour, whatever the
  genes say.
- **P9:** a nature-set moment is generic. Possible if evolution makes the moment short and
  mostly empty.
- **P10, P11:** a borrowed feeling does little harm, so v12's borrowed-moment result came
  from the borrowed plan pointing somewhere else. P10 could pass and P11 fail if another's
  feeling is merely useless rather than misleading.

**My bet, stated before any result:**
- The soul evolves slower than the moment (P1, P2 pass), because the zones' dangers and food
  last much longer than a single meal or injury. I am more sure of P1 than P2: plans may
  evolve long, since a plan to stay in a good zone pays for as long as the zone is good.
- P3 passes narrowly; P4 is a coin toss, because pain comes from the toxic zones too, so a
  moving danger may also change how long alarm should last.
- Both parts are kept (P5, P6), the soul by more.
- The moment still carries more than the soul in the instant (P7) and stops acting first
  (P8), but by less than in v12.
- P9 and P10 pass. I expect P11 to fail: another critter's alarm makes the copy leave a zone
  it had no reason to leave, but that rarely sends it further off than having no mood does.

## Checks and smoke test (before any explore seed)

Script: `soul_nature.py`, subclassing v12. `src/` and every earlier script are unchanged.

**A count slip in this file.** "Plus the reference and the machinery check: 16 runs per
target" should say 15: the table lists 13 runs. The script runs the 13 listed runs plus the
reference and the machinery check. No change to the design.

**How the per-critter forgetting is built.** v5 stores every soul against one world-wide
fading scale (effective value = stored x scale). A critter whose `tau_soul` gives exactly the
world's forgetting keeps using that scale, so fixed mode runs v12's own arithmetic; any other
critter keeps its own scale, which the world fades after each tick and folds back into the
stored values when it falls below 1e-100. One side effect: v5's window measures of fear
(`fear_toxic`, `fear_blight`, `fear_old`) read an own-scale critter's soul before that tick's
fade is applied. No v13 prediction uses them.

**Reproduction against v12** (seeds 0 and 1; every critter's genes set directly to v12's
values, mutation off, `still`, 3,000 ticks, v12's assay ticks, targets and runs): 764 of 764
rows (60 base, 704 assay), 32,208 values, 0 mismatches: PASS. The same with the gene
generator also drawn from at every birth: 0 mismatches: PASS, so gene draws do not touch the
world's random stream. A 1e-12 nudge to a base value and to an assay value was caught each
time.

**No leaks** (seed 7, `restless`, evolving, 3,000 ticks, assays at 1000, 1250 and 2250 with all
13 runs, 3 targets): the base run's rows with assays on equal those with assays off, 1,860
values including every gene mean, 0 mismatches; nudge caught. Machinery exact for 9 of 9
targets.

**`restless` equals `still` up to tick 1999** (seed 7, evolving): 20 windows, 1,220 values, 0
mismatches; the worlds differ after the first move at tick 2000 (44 values differ); nudge
caught.

**Unit checks: 45 of 45 pass.** The gene maps hit their ranges and v12's values; each gene
sets exactly its parameter; the soul learns at `learn_soul` in its own zone only and forgets
at each critter's own rate (1,679 of 1,679 values checked over a tick), including when the
scale is folded back in; memory's pull fades at `tau_mem` and `w_mem = 0` switches it off;
the soul and memory weights decide between conflicting soul and memory choices as expected,
and with `w_soul = 0` and no memory or mood every option is alike; mood fades at `tau_mood`
and `w_mood = 0` switches all five mood effects off; a steering decision starts a plan of
`tau_plan` ticks; children's genes and shadows are the parent's plus small noise, stay in
0-1, and copy exactly with mutation off; replacing every shadow with other values leaves a
300-tick run unchanged (1,296 values); in `restless` the dangers move at 1500 (v5's change),
2000 and 2500 only, to legal zones, the old zone gets back its kind, and the new zones' food
rots; each of the six run types checked installs exactly the soul, memory, mood and plan it
names. On the first unit run one check failed because of the test, not the script: an earlier
test had left the parent's gene at 0, where clipping can cancel a mutation. It passes with the
parent's genes set away from the clips.

**Smoke test (seed 9999, blind, both worlds on one core): 909 s**, under the 20-minute limit,
so targets stay at 8 and runs at 20,000 ticks. Machinery exact for 64 of 64 targets; a mind
matters (+159.8 px); a live moment in 96.9% of targets. Measure checks 4 and 6 print as not
met because with one seed there is no confidence interval, so nothing can be "clear"; they are
read on the explore seeds. Both worlds kept critters throughout (lowest window mean 53.5).
On this one seed the shadow genes wander a long way over 20,000 ticks (for example the
`still` shadow of `w_soul` goes from 0.50 to 0.78 in u), so drift is large and selection will
need to show over 30 seeds. That is the main risk already named in this file; nothing is
changed for it.

Expected run time from the smoke test: about 455 s of one core per world, so explore (60 world
runs plus the reproduction check) about an hour and confirm about two.

## Explore result (seeds 0-29)

3,878 s. Reproduction vs v12 (seeds 0-1, genes fixed): 764 rows, 32,208 values, 0 mismatches,
PASS. 1,920 targets (64 per seed over both worlds), 1,757 with a live moment.

**Measure checks: all OK.** Machinery 1,920 of 1,920; a mind matters (+141.9 +/- 9.1 px);
shadows do not tell the worlds apart (all eight CIs include 0); every part alive in both worlds
(soul weight 0.71-0.78 x, memory 1.07-1.09 x, mood 0.78-0.89 x, each clearly shifting ticks
1-20 when removed; plans drive 81-83% of moves); a live moment in 91.5% of targets; selection
acting in both worlds (`still`: tau_mem, tau_mood, tau_plan; `restless`: those and w_soul).
No run lost all its critters.

**Phase L genes (mean over seeds):**

| Gene | still real / shadow | restless real / shadow | real - shadow (still; restless) |
|---|---|---|---|
| w_soul | 0.78 / 0.95 x | 0.72 / 1.04 x | -0.17 +/- 0.25; **-0.33 +/- 0.21** |
| w_mem | 1.09 / 1.15 x | 1.07 / 1.09 x | -0.06 +/- 0.22; -0.01 +/- 0.24 |
| w_mood | 0.78 / 0.83 x | 0.89 / 0.99 x | -0.05 +/- 0.23; -0.10 +/- 0.28 |
| tau_soul | 103 / 162 ticks | 109 / 108 ticks | -0.20 +/- 0.39; +0.00 +/- 0.35 (log10) |
| learn_soul | 0.12 / 0.12 | 0.10 / 0.09 | +0.02 +/- 0.23; +0.05 +/- 0.26 (log10) |
| tau_mem | 148 / 69 ticks | 247 / 81 ticks | **+0.33 +/- 0.29; +0.48 +/- 0.30** |
| tau_mood | 25 / 134 ticks | 37 / 153 ticks | **-0.73 +/- 0.27; -0.62 +/- 0.30** |
| tau_plan | 43 / 87 ticks | 39 / 96 ticks | **-0.31 +/- 0.30; -0.40 +/- 0.28** |

**Predictions: 5 of 11 passed.**

| | Result | |
|---|---|---|
| P1 soul slower than mood (real - shadow) | still +0.53 +/- 0.54; restless +0.62 +/- 0.44 | **FAIL** (still misses by 0.006) |
| P2 soul slower than plan | still +0.11 +/- 0.50; restless +0.40 +/- 0.53 | **FAIL** |
| P3 soul forgets faster in restless | +0.03 +/- 0.27 | **FAIL** |
| P4 soul's pace follows the world more than mood's | -0.14 +/- 0.28 | **FAIL** |
| P5 evolution keeps the moment (w_mood) | still -0.05 +/- 0.23; restless -0.10 +/- 0.28 | **FAIL** |
| P6 evolution keeps the soul (w_soul) | still -0.17 +/- 0.25; restless -0.33 +/- 0.21 | **FAIL** (turned down in restless) |
| P7 moment carries more than soul at first | -25.0 +/- 3.4 px | PASS |
| P8 soul still acts after the moment stops | -0.162 +/- 0.101 px/tick | PASS |
| P9 own moment beats another's | +49.6 +/- 4.8 px | PASS |
| P10 a feeling is individual on its own | +3.6 +/- 1.1 px | PASS |
| P11 another's feeling is worse than none | +1.2 +/- 0.9 px | PASS |

**Identity by window** (targets with a live moment, both worlds):

| Run | 1-20 | 21-50 | 51-100 | 101-200 | full |
|---|---|---|---|---|---|
| L (moment only) | 0.83 | 0.72 | 0.61 | 0.55 | 0.60 |
| S (soul only) | 0.28 | 0.27 | 0.28 | 0.34 | 0.31 |
| M (memory only) | 0.63 | 0.65 | 0.64 | 0.63 | 0.63 |
| S+M | 0.77 | 0.81 | 0.84 | 0.86 | 0.85 |
| S+M+L_other | -0.10 | -0.08 | -0.13 | -0.03 | -0.06 |
| S+M+Lplan+mood_other | 0.92 | 0.93 | 0.94 | 0.93 | 0.93 |
| S+M+Lmood+plan_other | -0.05 | -0.02 | -0.06 | 0.04 | 0.01 |

**What the explore seeds show, before confirm:**
- **Evolution does draw a line between "now" and "for good", but not where I put it.** It
  makes the moment fast (mood fades over 25-37 ticks, against shadows of about 140; plans held
  about 40 ticks, against about 90) and makes memory slow (148-247 ticks, against shadows of
  70-80). Memory ends up about ten times slower than the mood (O4 below). The soul's own pace
  (forgetting and learning rate) is not selected at all: those genes end where their shadows
  do. So P1 and P2 fail because the soul is not the slow part; memory is.
- **The evolved moment lands near v12's hand settings** (mood 30 ticks, plans 40). So v12's
  settings were not unnatural for this world, but v12 did not find them; here evolution chose
  them.
- **Evolution does not favour the inherited soul.** Its weight drifts below its shadow in both
  worlds and is clearly turned down in `restless` (still falling at tick 19,000). Memory's
  weight and the mood's weight are not moved.
- **The identity results hold with nature-set strengths** (P7-P11): in the instant the moment
  carries the most (0.83), memory next (0.63), the soul least (0.28), and the soul's pull is
  still acting late when the moment's has stopped. A borrowed feeling alone is individual and
  mildly harmful (P10, P11); a borrowed plan does almost all of a borrowed moment's harm
  (`S+M+Lmood+plan_other` -0.05 against `S+M+L_other` -0.10), so v12's borrowed-moment result
  was mostly the plan, as suspected.

**Caveats.**
- 36 generations. Some genes were still moving at the end (`w_soul` in `restless`, `tau_mem`).
- "Not selected" for the soul's pace means no move was seen, not that none exists.
- P1 failed in `still` by a hair; the gene behind it (`tau_mood`) moved clearly. The prediction
  failed because the soul did not move, which is its own result.
- A soul that forgets in about 100 ticks (where its genes drifted) loses most of what it
  inherited early in a 500-1,000 tick life. That may be why its weight is not favoured, or a
  sign that inherited place knowledge pays little in these worlds; v13 cannot tell which.

## Changes after explore (logged before the confirm run)

No change to the worlds, genes, runs, measures or predictions. Eight observations seen on the
explore seeds are added to the report, to be checked on the confirm seeds, not scored. Gene
observations must hold in every world listed.

| | Observation | Measure | Explore | Rule |
|---|---|---|---|---|
| O1 | Evolution makes the mood fast | `tau_mood`, real - shadow, both worlds | -0.73 +/- 0.27; -0.62 +/- 0.30 | lt |
| O2 | ...and the plan short | `tau_plan`, real - shadow, both worlds | -0.31 +/- 0.30; -0.40 +/- 0.28 | lt |
| O3 | ...and memory long | `tau_mem`, real - shadow, both worlds | +0.33 +/- 0.29; +0.48 +/- 0.30 | gt |
| O4 | Memory ends up slower than the mood | `tau_mem - tau_mood`, real - shadow, both worlds | +1.06 +/- 0.43; +1.10 +/- 0.40 | gt |
| O5 | Evolution turns the soul down where dangers move | `w_soul`, real - shadow, restless | -0.33 +/- 0.21 | lt |
| O6 | The soul's own pace is not selected | `tau_soul`, real - shadow, both worlds | -0.20 +/- 0.39; +0.00 +/- 0.35 | null |
| O7 | Memory alone carries more than the soul alone at first | `D(M) - D(S)`, ticks 1-20 | -15.9 +/- 3.5 px | lt |
| O8 | A borrowed plan alone harms less than a whole borrowed moment | `D(S+M+Lmood+plan_other) - D(S+M+L_other)`, ticks 1-20 | -2.3 +/- 1.2 px | lt |

O6 is a null: it can only say no move was found. Re-printing the report from the explore CSVs
gives the same measure checks and predictions; all eight observations hold on the explore seeds
by construction.

## Confirm result (held-out seeds 9000-9059, run once)

7,783 s, 3,838 targets (64 per seed over both worlds), 3,418 with a live moment. No run lost
all its critters.

**Measure checks.** Machinery 3,838 of 3,838; a mind matters (+136.8 +/- 5.7 px); every part
alive in both worlds (soul 0.76-0.78 x, memory 1.09-1.12 x, mood 0.76-0.90 x, plans driving
80% of moves, each clearly shifting ticks 1-20 when removed); a live moment in 89.1% of
targets; selection acting in both worlds. **Check 3 flagged:** the shadow of `tau_plan` differs
between the worlds (+0.245 +/- 0.163), so P3 and P4 are reported as unreliable. With eight
shadow genes each tested at 95%, one flag happens by chance about a third of the time; the
other seven shadows show no difference.

**Phase L genes:**

| Gene | still real / shadow | restless real / shadow | real - shadow (still; restless) |
|---|---|---|---|
| w_soul | 0.78 / 0.95 x | 0.76 / 1.01 x | **-0.17 +/- 0.16; -0.25 +/- 0.18** |
| w_mem | 1.09 / 1.00 x | 1.12 / 1.01 x | +0.09 +/- 0.16; +0.11 +/- 0.19 |
| w_mood | 0.76 / 1.05 x | 0.90 / 0.97 x | **-0.29 +/- 0.18**; -0.06 +/- 0.16 |
| tau_soul | 79 / 114 ticks | 115 / 158 ticks | -0.16 +/- 0.25; -0.14 +/- 0.23 (log10) |
| learn_soul | 0.13 / 0.10 | 0.11 / 0.09 | +0.11 +/- 0.19; +0.07 +/- 0.17 (log10) |
| tau_mem | 209 / 126 ticks | 188 / 95 ticks | +0.22 +/- 0.22; **+0.30 +/- 0.19** |
| tau_mood | 29 / 133 ticks | 33 / 142 ticks | **-0.66 +/- 0.24; -0.63 +/- 0.23** |
| tau_plan | 30 / 90 ticks | 40 / 158 ticks | **-0.47 +/- 0.18; -0.60 +/- 0.21** |

**Predictions: 6 of 11 passed.**

| | Explore | Confirm | |
|---|---|---|---|
| P1 soul slower than mood | +0.53 +/- 0.54; +0.62 +/- 0.44 (FAIL) | +0.51 +/- 0.32; +0.49 +/- 0.30 | **PASS** |
| P2 soul slower than plan | +0.11 +/- 0.50; +0.40 +/- 0.53 (FAIL) | +0.32 +/- 0.31; +0.46 +/- 0.31 | **PASS** |
| P3 soul forgets faster in restless | +0.03 +/- 0.27 | +0.16 +/- 0.20 | FAIL (unreliable) |
| P4 soul's pace follows the world more | -0.14 +/- 0.28 | +0.10 +/- 0.26 | FAIL (unreliable) |
| P5 evolution keeps the moment | -0.05; -0.10 | **-0.29 +/- 0.18**; -0.06 +/- 0.16 | FAIL both |
| P6 evolution keeps the soul | -0.17; **-0.33** | **-0.17 +/- 0.16; -0.25 +/- 0.18** | FAIL both |
| P7 moment carries more than soul at first | -25.0 +/- 3.4 | -25.5 +/- 2.2 | PASS both |
| P8 soul still acts after the moment stops | -0.162 +/- 0.101 | -0.124 +/- 0.058 | PASS both |
| P9 own moment beats another's | +49.6 +/- 4.8 | +47.9 +/- 3.8 | PASS both |
| P10 a feeling is individual on its own | +3.6 +/- 1.1 | +2.7 +/- 0.9 | PASS both |
| P11 another's feeling is worse than none | +1.2 +/- 0.9 (PASS) | +0.07 +/- 0.58 | **FAIL** |

**Observations: 7 of 8 held.**

| | Explore | Confirm | |
|---|---|---|---|
| O1 mood made fast | -0.73; -0.62 | -0.66 +/- 0.24; -0.63 +/- 0.23 | holds |
| O2 plan made short | -0.31; -0.40 | -0.47 +/- 0.18; -0.60 +/- 0.21 | holds |
| O3 memory made long | +0.33; +0.48 | +0.22 +/- 0.22; +0.30 +/- 0.19 | **not clear** in `still` |
| O4 memory slower than mood | +1.06; +1.10 | +0.88 +/- 0.36; +0.93 +/- 0.32 | holds |
| O5 soul turned down in restless | -0.33 | -0.25 +/- 0.18 | holds |
| O6 soul's pace not selected (null) | -0.20; +0.00 | -0.16 +/- 0.25; -0.14 +/- 0.23 | holds |
| O7 memory alone beats soul alone at first | -15.9 | -17.6 +/- 2.3 | holds |
| O8 borrowed plan harms less than whole borrowed moment | -2.3 | -1.3 +/- 0.8 | holds |

**Identity by window** (targets with a live moment): moment alone 0.84 -> 0.57 from ticks 1-20
to 101-200; memory alone 0.66 -> 0.68; soul alone 0.27 -> 0.32; own soul and memory with
another's moment -0.07 -> 0.01; with another's plan only -0.04 -> 0.03; with another's mood only
0.94 -> 0.95.

**What v13 settles (held on both seed sets):**
1. **Evolution makes the moment fast.** Mood fades over 25-37 ticks and plans last 30-43
   ticks, against shadows of 90-160, in both worlds. The "now" layer is short because nature
   makes it short, not only because I set it so in v12, and it lands close to v12's settings.
2. **Relative to the moment, the soul and memory are slow** (P1, P2 on the larger confirm set;
   O4 on both). But the soul is slow only relatively: its own pace is never selected (O6), so
   its genes stay wherever chance leaves them. Memory ends up about six to ten times slower
   than the mood; on its own it is clearly made longer in `restless` on both seed sets and in
   `still` on explore only (O3).
3. **Evolution does not favour the inherited soul.** Its weight is turned down where dangers
   move on both seed sets, and in `still` on the confirm set (P6 fails, O5 holds). The mood's
   weight is also turned down in `still` on the confirm set.
4. **With nature setting every strength, the identity results stand:** in the instant the
   moment carries the most of the individual (0.83-0.84), memory next (0.63-0.66), the soul
   least (0.27-0.28); the soul's pull still acts after the moment's has stopped (P8); a
   critter's own moment beats another's, mostly through the plan (P9, O8); and another's
   feelings alone pull a copy measurably away from itself (P10).

**Not settled:**
- Whether another's feelings are worse than having none (P11 passed on explore, not on
  confirm).
- Whether memory's own pace is selected in `still` (O3).
- How the soul's pace and the moment's respond to moving dangers (P3, P4: failed and flagged).

**Limits.** 36 generations, and some genes were still moving at the end. "Not selected" means
no change was seen. The soul's genes drifted to forget in about 80-160 ticks, so an inherited
soul fades early in a 500-1,000 tick life; whether that is why its weight is turned down, or
whether inherited place knowledge pays little in these worlds, v13 cannot separate. v14
(predictions committed before this result) asks it directly.
