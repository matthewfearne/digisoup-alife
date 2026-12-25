# Soul inheritance v14: let evolution choose what crosses death

Written 2026-12-25, before any v14 code exists and before any v13 result has been seen
(v13's explore run was still running when this was written). Builds on v13
(`soul_nature.py`) by subclassing, with `src/` and every earlier script unchanged.

## Why v14

Matt's question: **is consciousness a trait we inherit, or is it separate from the soul?**

No version so far can answer it, because the answer was built in. In v1-v13 the soul crosses
death (a newborn's soul comes from the dead) and the moment, the working stand-in for
consciousness, never does: every newborn starts with a blank moment. "Consciousness is
separate from the soul" was a design choice, the same kind of mistake as v12's timing.

The question has two parts:

- **The capacity for consciousness:** how strongly a critter's moment steers it and how long
  it lasts. In v13 that is a set of genes passed from parent to child through the body. v13
  asks whether evolution shapes it.
- **The content of a consciousness:** this critter's feelings and what it is in the middle of
  doing. No version has let it cross death.

v14 stops deciding what crosses death. A newborn can receive any of three parts from one dead
critter, its **past life**: the soul, the memories, the moment it died with. How much of each
it takes is set by three inherited **channel genes**, with shadow copies to show chance drift.
Evolution then chooses what crosses:

- **Soul passed on, moment shut out:** consciousness ends at death and the soul goes on, and
  this world drew that line, not me.
- **Moment passed on too:** in this world a consciousness would carry into a new life if it
  could; the soul is not the only thing that crosses.
- **Memory or moment passed on but not the soul:** what crosses death is life story or state,
  not leanings.
- **Nothing passed on:** in this world no part of a past life helps a newborn.

**What v14 cannot show:** whether anything is felt. The critters experience nothing; the
"moment" is their live state. v14 tests what crosses death and what it does, nothing about
experience.

## The world and minds

v13's two worlds (`still`: dangers never move after v5's change at tick 1500; `restless`: both
toxic zones also move every 500 ticks from tick 2000), 20,000 ticks, phase L the last 5,000.
Every critter carries v13's eight mind genes (weights and timescales of soul, memory and
moment) with their shadows, evolving exactly as in v13. So the moment's strength and pace are
set by evolution too: if a moment fades in a few ticks, inheriting it can do little, and that
is nature's doing, not mine.

## What changes: inheritance from one past life

In v5-v13 a newborn's soul was a blend of 100 souls from the last 300 deaths: a culture, not a
past life. Blending memories or a moment from 100 critters has no clear meaning, and comparing
a blended soul with one critter's moment would not be fair. So in v14 **all three parts come
from the same single past life**:

- At each death the world stores the dead critter's whole mind: its soul (zone values and
  caution, as v5 stores them), its memories (the last 20 events), its moment (alarm,
  contentment, plan goal and plan ticks left) and the tick it died. The store keeps the last
  300 deaths, as before (about 2,000 ticks of deaths: in v12's world about 15 critters die per
  100 ticks, 58% of old age and 42% to predators).
- A newborn's past life is one stored death picked at random, with the world's random stream
  exactly as v5's `dead_1` picks its one soul. Its body and genes still come from its living
  parent.
- **Nothing fades in the store.** v5 never faded stored souls, so the moment is passed as it
  was at death and memories keep the age they had at death (each event's tick is moved forward
  by the time between the death and the birth).
- Spawns and the starting critters have no past life, as before.

**The channel genes**, each a number between 0 and 1:

| Gene | What the newborn receives from its past life |
|---|---|
| `c_soul` | its zone values and caution, times `c_soul` |
| `c_mem` | its events, each event's gain times `c_mem` |
| `c_moment` | its alarm and contentment times `c_moment`, and its plan: the same goal, for `round(ticks left x c_moment)` ticks |

0 passes nothing of that part (a blank part, as now for memory and moment); 1 passes it whole.

- **Starting genes:** the 50 starting critters draw each channel gene uniformly from 0-1, and
  their shadows likewise, from a channel generator seeded by the seed alone
  (`random.Random(seed * 7_777_777 + 3)`), separate from v13's gene generator, so v13's gene
  draws are unchanged. Spawns draw fresh channel genes the same way.
- **Inheritance:** a child copies its parent's channel genes and shadows and adds Gaussian
  noise (sd 0.05) to each, clipped to 0-1, using the channel generator.
- **Shadows** do nothing. A real channel gene that ends clearly away from its shadow was moved
  by selection.

## The rebirth test (assays)

v12's replacement test asked what carries an individual on; here the question is what a past
life does to a newborn. At ticks 16,250, 17,250, 18,250 and 19,250, 8 rebirths per world:

- a past life is picked from the store, and a parent among living critters aged 100 or more
  (picks from a generator seeded by seed and tick, as v12's target picks);
- in a copy of the world, a newborn appears 0-10 px from the parent (offset from the same
  pick generator), with the parent's genome and genes, 150 energy and age 0. The parent is
  not charged, so every run starts from the same world;
- the newborn's mind is set from the past life with each channel either fully open (1) or
  closed (0), whatever its genes say, and the copy runs 200 ticks.

Runs per rebirth: `none`, `S`, `M`, `L`, `S+M`, `S+L`, `M+L`, `S+M+L` (the parts received
whole), and `L_other` (the moment of a different stored death, picked from the same
generator). The reference is `S+M+L` on chance stream A, the machinery check `S+M+L` on stream
A again, every other run on stream B. 11 copies per rebirth.

Measured per run: D (mean px from the reference path) in ticks 1-20, 1-50 and 1-200; the
newborn's **energy at tick 200** (0 if it died); whether it died; and its mean distance in
ticks 1-50 from the centre of the past life's plan goal zone (when the past life had a plan).

## Measures in the base run

Per window, as v13, plus: the mean of each channel gene and of its shadow over living
critters; and over deaths, the share whose stored moment was live (a plan, or alarm or
contentment at least 0.05), mean alarm and contentment at death, and the share with a plan.

## Strength gate (before explore, seed 9999 only)

This is the check v11 never made: before reading any explore seed, make sure each part can
actually do something when it crosses. On seed 9999's rebirth assays (64 rebirths):

- each channel, when it is the only part removed from a full rebirth (`S+M+L` vs `M+L`, `S+L`,
  `S+M`), changes the newborn's path in ticks 1-50 for at least 25% of rebirths and moves it
  away from the full rebirth's path on average.

**Rule, fixed now:** nothing is tuned. What a part carries across death is what the dead
critter had, and the mind genes are evolution's. If a channel fails on seed 9999, smoke seeds
9998, 9997 and 9996 are run too; if it fails on at least two of the four, I stop and report to
Matt before any explore seed is run.

## Measure checks (read before any prediction)

1. **Machinery:** every machinery run equals its reference at every tick.
2. **Shadows do not tell the worlds apart:** for each channel shadow, `restless - still` in
   phase L has a 95% CI that includes zero. If not, P5 is flagged as unreliable.
3. **Each part can matter when it crosses:** in each world, removing the part from a full
   rebirth clearly shifts the newborn's path in ticks 1-50 (`D(without it) - D(S+M+L)`). A
   part that cannot matter feels no selection on its channel, so P1-P4 that use its channel
   are reported as **"cannot matter"**, not as pass or fail.
4. **What the dead carry:** the share of deaths with a live moment is reported. If under 25%
   in a world, the moment predictions for that world are reported as weak tests: there is
   little moment to pass on.
5. **Selection is acting:** in each world, at least one channel or mind gene ends phase L
   clearly away from its shadow. If none does, P1-P5 are reported as **"no selection seen"**.

## Rules

- **Reproduction checks first.**
  - **Against v13's code:** with channels `c_soul = 1`, `c_mem = 0`, `c_moment = 0`, fixed and
    unmutated (and the channel generator not drawn from), v14 must equal v13's code run with
    v5's `dead_1` inheritance (one soul from the store, picked the same way), row for row,
    on seeds 0 and 1 for 3,000 ticks in both worlds, mind genes evolving.
  - **Channel draws do not touch the rest:** the same run with the channel generator drawn
    from at every birth must give the same rows.
  - With assays on, the base run's rows must equal the base run with assays off.
  - A 1e-12 nudge to any value must make each check fail.
  - Unit checks: the store keeps each part as it was at death and moves memory times forward
    by the gap; each channel passes exactly its share (0, a fraction, 1) and nothing else;
    the plan keeps its goal with `round(ticks x c_moment)` ticks; channel genes and shadows
    are inherited and mutated in 0-1; shadows change nothing; each rebirth run installs
    exactly the parts it names, `L_other` a different death's moment.
- **Smoke test on seed 9999 only**, blind, for the strength gate and timing. If a seed (both
  worlds) takes more than 20 minutes on one core, rebirths drop to 6 per assay time; if more
  than 30 minutes, runs shorten to 15,000 ticks with phase L at 10,000-14,999 and assays at
  11,250, 12,250, 13,250 and 14,250. Decided before explore and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them, before the confirm run.
- **Confirm once on seeds 10000-10059.** No version has run these. Report the result
  whatever it is.
- "Clear" means the paired 95% CI (1.96 x sd / sqrt(n)) excludes zero. Pairs are by seed.
  Gene measures are per-seed means over phase-L windows; rebirth measures pool both worlds of
  a seed into one per-seed mean, and each world is also reported on its own, not scored.
- **Pre-set reports, not scored:** channel and mind genes every 1,000 ticks, real and shadow;
  rebirth results split by world, by whether the past life died of old age or to a predator,
  and by whether its moment was live; distance to the past life's goal, `L` vs `L_other` and
  vs `none`.
- **v13 is not yet known.** If v13 finds no selection in 36 generations, v14 will likely find
  the same. That would be reported as a weak test, not as an answer.

## Predictions

"Real minus shadow" for a gene is per seed, in phase L. For a difference between two genes it
is (real A - real B) - (shadow A - shadow B).

| | Prediction | Measure | Passes if |
|---|---|---|---|
| P1 | Souls are passed on | `c_soul`, real minus shadow | clearly above 0 in both worlds |
| P2 | Moments are shut out | `c_moment`, real minus shadow | clearly below 0 in both worlds |
| P3 | The soul crosses death more than the moment does | `c_soul - c_moment`, real minus shadow | clearly above 0 in both worlds |
| P4 | The soul crosses death more than memories do | `c_soul - c_mem`, real minus shadow | clearly above 0 in both worlds |
| P5 | Souls are passed on less where dangers keep moving | `c_soul`, restless - still | clearly below 0 |
| P6 | A past life's soul helps a newborn | energy at tick 200, `S - none` | clearly above 0 |
| P7 | A past life's moment harms a newborn | energy at tick 200, `L - none` | clearly below 0 |
| P8 | A past life's memories help a newborn | energy at tick 200, `M - none` | clearly above 0 |

P3 is the main one: it is the line between "you" and "your consciousness" that v1-v13 drew by
hand.

**How each could fail, and what that would mean:**
- **P1:** one critter's soul is too particular to help a stranger born elsewhere and later
  (v4 found one dead soul helped less than a blend of 100). Then the soul would not cross
  either, and in this world nothing of a past life is worth keeping.
- **P2:** the moment is passed on, or left to drift. Drift (real equal to shadow) would mean
  passing it does neither good nor harm; passed on would mean that, in this world, a past
  life's state helps.
- **P3:** the soul and the moment cross death alike. Then this world draws no line between
  them, and my earlier versions' line was my own.
- **P4:** memories cross as much as the soul or more: specific events serve a newborn as well
  as leanings do. Possible, because both are about places.
- **P5:** the soul's channel does not respond to moving dangers, because the blight and cold
  zones stay put, so a past life's soul is still partly right.
- **P6, P8:** a past life's knowledge of places is stale or about the wrong part of the world
  for a newborn born elsewhere.
- **P7:** a past life's moment is harmless (it fades too fast, or most dead critters died calm
  with a plan to stay where they were), or even helpful.

**My bet, stated before any result:**
- P2, P3 and P7 pass: a past life's moment is mostly a plan to go to where the dead critter
  was, and alarm if it died hurt. For a newborn somewhere else that is a misleading errand, so
  evolution shuts it out.
- P1 and P6 pass, narrowly: one critter's soul is noisy, but where the toxic zones and the
  blight are is worth knowing.
- P4 and P8 are a coin toss: memories carry the same kind of place knowledge as the soul, but
  only 20 recent events.
- P5 fails: the fixed blight and cold zones keep a past life's soul useful even in `restless`.
