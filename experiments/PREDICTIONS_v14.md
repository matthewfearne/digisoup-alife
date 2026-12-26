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

## Strength gate result (smoke seeds 9999-9996), before explore

Logged 2026-12-26, before any explore seed was run. Seed 9999 took 757 s for both worlds on
one core; seeds 9998-9996 ran in parallel in 575 s.

Share of 64 rebirths per seed in which removing the part alone from a full rebirth changes the
path in ticks 1-50, and how far it moves the path away on average:

| Seed | Soul | Memory | Moment |
|---|---|---|---|
| 9999 | 22%, +10.0 px, fails | 9%, +9.1 px, fails | 88%, +104.2 px |
| 9998 | 34%, +15.1 px | 27%, +33.3 px | 81%, +99.9 px |
| 9997 | 41%, +10.6 px | 17%, +10.7 px, fails | 88%, +67.5 px |
| 9996 | 42%, +37.5 px | 19%, +7.4 px, fails | 95%, +136.4 px |

Soul fails on 1 of 4 and passes the rule. Moment passes on all four. **Memory fails on 3 of 4,
so by the rule above I stopped and reported to Matt.** On seeds 9998-9996 check 3 also said
memory "cannot matter" in either world.

What I found when I looked into it (four seeds, 256 rebirths; the +/- treat rebirths as
independent, which they are not fully, so this is a diagnosis, not a result):
- When memory acts, it carries the individual: adding it moves the newborn towards the past
  life by +24.5 +/- 10.2 px alone, +18.1 +/- 9.9 on top of the soul, +12.1 +/- 6.5 on top of
  the moment, in ticks 1-50.
- But it changes the path in only 18-39% of rebirths, even with nothing else passed on.
- 251 of 256 past lives held exactly 20 events: the cap. **The 20-event cap was my choice in
  v11 and was never tested or evolved.** Twenty events about a few zones rarely change which
  neighbouring zone a newborn heads for.

## Amendment: memory size becomes a gene (decided with Matt before explore)

Matt chose to make memory's size an inherited gene rather than run explore with memory marked
as a weak test. Written before the code changes.

- **New gene `mem_keep`**, the number of events a critter keeps: u in 0-1, size =
  `round(10 ** (0.5 + 2.5 u))`, so 3 to 1,000 events (56 at u = 0.5; v11's 20 is at u = 0.32).
  Starting critters and spawns draw u uniformly; children inherit it with mutation sd 0.05,
  clipped to 0-1, as the other genes. It has a shadow `s_mem_keep` that does nothing. It has
  its own generator, `random.Random(seed * 3_333_331 + 11)`, so it cannot disturb the mind or
  channel genes. Like every v13 gene, it has no cost.
- When a critter's memory is full, the oldest event is dropped, as before. The store keeps a
  dead critter's whole memory (up to its own size). A newborn receiving memories keeps only
  the most recent ones that fit in its own size.
- **Still my design, unchanged:** what counts as an event (a gain or loss beyond v11's
  `BIG_EVENT`), that memory pulls only towards neighbouring zones, and its pull of 0.05 per
  unit of gain times the `w_mem` gene.
- **Reproduction checks:** with `mem_keep` fixed at 20 and its generator not drawn from, v14
  with channels 1/0/0 must still equal v13 with `dead_1` row for row. Drawing from its
  generator at every birth, with the size held at 20, must give the same rows. v14 with the
  size evolving must differ.
- **New unit checks:** a critter never holds more events than its size, and drops the oldest;
  a newborn receiving memories keeps the most recent that fit; the store keeps the dead's
  whole memory; the gene and its shadow are inherited and mutated in 0-1; the shadow changes
  nothing.
- **Reported, not scored:** `mem_keep` against its shadow in phase L and every 1,000 ticks,
  and the mean number of events held at death. Check 5 counts it as one of the genes. No
  prediction is added or changed. The bet on P4 and P8 above ("only 20 recent events") was
  written before this amendment and stays as written.
- **Then:** all checks run again, and the smoke test and strength gate run again on the same
  seeds 9999-9996 (smoke seeds only; no explore seed has been seen). Same rule: a part that
  fails on at least two of the four stops the run, and I report to Matt before explore. If
  memory still fails, the report gives the evolved `mem_keep` against its shadow and the
  events held at death, to tell "evolution kept memory small" apart from "the test is still
  weak". The timing rule is unchanged and is judged on seed 9999 alone.

## Checks and smoke test after the amendment (logged before explore)

**Checks, all passing** (seeds 0-1 and the unit seeds; no explore seed used):
- Reproduction against v13's code with `dead_1`, 8 of 8: with channels 1/0/0 and memory size
  20, 120 of 120 rows, 7,440 values, 0 mismatches; the same with channel and memory-size draws
  at every birth; 120 of 120 nudges caught. v14 with channels and size evolving differs (1,369
  of 1,860 values), and so does v14 with channels 1/0/0 but size evolving (1,012 of 1,860).
  Every death is in the store (1,640 = v5's 1,640). v13's `dead_100` differs from `dead_1`.
- Leak, 6 of 6: assays on vs off, 30 rows, 2,340 values, 0 mismatches; 152 of 152 nudges
  caught; machinery 9 of 9; 81 rebirth rows; every run of a rebirth uses the same past life,
  other death and parent (17 fields).
- Units, 16 of 16: the store equals each critter at death (264 minds) and its causes match
  v5's counts; children receive exactly their channel's share, keeping the most recent events
  that fit (25 of 404 had to drop older ones); starting critters and spawns get no past life;
  channel genes (sd 0.0488) and the memory-size gene (sd 0.0474) are inherited with noise in
  0-1; no critter ever holds more events than its size, and the oldest goes first; the store
  keeps whole memories (one held 117 events); the size scale maps u 0, 0.32, 0.5, 1 to 3, 20,
  56, 1,000 events; each channel at 0, 0.37 and 1 passes its share and nothing else; shadows
  change nothing; each rebirth run installs exactly its parts on the same newborn body. The
  unit check caught a slip in the amendment text (20 events is at u = 0.32, not 0.38); the
  text is corrected, the code was right.

**Implementation choices the design did not spell out:**
- A passed-on moment carries alarm, contentment and the plan; `hurt` (this tick's pain flag)
  is not passed.
- `round` is Python's (halves go to even).
- The rebirth newborn appears at a random angle 0-10 px from its parent; its body draws come
  from a generator fixed per rebirth, so every run of a rebirth has the same body.
- `L_other` is any other death in the store, picked at random.
- In the strength gate, "changes the path" means the run's path on stream B differs from the
  full rebirth's path on stream B at some point in ticks 1-50.
- A death on a window's last tick is counted in that window.
- If machinery (check 1) fails, every rebirth prediction is reported as unreadable.

**Smoke test, seeds 9999-9996.** Seed 9999 took 609 s for both worlds on one core, under the
20-minute limit, so nothing is scaled back. Strength gate:

| Seed | Soul | Memory | Moment |
|---|---|---|---|
| 9999 | 50%, +13.7 px | 9%, +3.1 px, fails | 91%, +67.3 px |
| 9998 | 50%, +17.9 px | 11%, +10.8 px, fails | 80%, +54.2 px |
| 9997 | 36%, +16.3 px | 31%, +14.5 px | 89%, +102.3 px |
| 9996 | 20%, +11.2 px, fails | 30%, +45.5 px | 89%, +189.3 px |

Soul fails on 1 of 4 and passes the rule; moment passes on all four. **Memory fails on 2 of 4
(9999 and 9998), so by the rule I stopped again and reported to Matt before explore.** On
9998-9996, check 3 now says memory can matter in both worlds (still +41.3 +/- 40.7 px,
restless +5.9 +/- 4.8 px); before the amendment it could not.

As the amendment requires, the evolved memory size against its shadow (phase L, events):

| Seed | still: size / shadow | events at death | restless: size / shadow | events at death |
|---|---|---|---|---|
| 9999 | 10 / 7 | 9.0 | 26 / 39 | 14.9 |
| 9998 | 24 / 37 | 13.1 | 10 / 38 | 9.7 |
| 9997 | 189 / 7 | 57.2 | 224 / 9 | 77.5 |
| 9996 | 456 / 326 | 128.1 | 198 / 386 | 90.8 |

Memory fails on exactly the two seeds whose lineages ended with small memories (10-26
events), and passes on the two whose lineages grew large ones (189-456). So the failure is no
longer my 20-event cap: it follows the size each lineage evolved. Across four seeds there is no
common direction against the shadow, and chance drift is large (shadows range from 7 to 386),
so this does not show that evolution keeps memory small. It shows memory size differs from
lineage to lineage.

Pooled over the 256 rebirths (a diagnosis, as before), adding memory moves the newborn towards
the past life by +25.7 +/- 11.2 px alone, +30.4 +/- 10.8 on top of the soul, +14.1 +/- 6.8 on
top of the moment and +18.5 +/- 7.8 on top of both, in ticks 1-50. It changes the path in 20%
(on top of both) to 46% (alone) of rebirths. Past lives held a median of 27 events (mean 51,
largest 288).

## Pre-set report added before explore: memory's results split by evolved memory size

Decided with Matt after the smoke test above and before any explore seed was run. Reported,
not scored; no prediction changes. It is there so that a weak average cannot hide a real
memory effect in lineages that evolved large memories, or the reverse.

- **Unit:** each seed and world (60 on explore). Its evolved memory size is the mean real
  `mem_keep` over phase-L windows, in events.
- **Split:** at the median over all seed-world pairs, into a large-memory half and a
  small-memory half (the larger 30 and the smaller 30 on explore).
- **Reported in each half**, as the mean over its pairs with a 95% CI (1.96 x sd / sqrt(n)),
  each pair's value being the mean over its 32 rebirths:
  - the evolved memory size and events held at death;
  - memory's pull towards the past life, `D(without memory) - D(with memory)`, in ticks 1-50
    and 1-200: alone (`none` vs `M`), on top of the soul (`S` vs `S+M`), on top of the moment
    (`L` vs `M+L`) and on top of both (`S+L` vs `S+M+L`);
  - the share of rebirths in which removing memory from a full rebirth changes the path in
    ticks 1-50 (the strength gate's measure);
  - P8's measure, energy at tick 200, `M - none`;
  - `c_mem`, real minus shadow.
- **Large minus small** for memory's pull on top of both (ticks 1-50 and 1-200), P8's measure
  and `c_mem` real minus shadow, with CI sqrt(h_large^2 + h_small^2).
- **Caveat stated now:** the two worlds of a seed share their starting draws, so pairs are not
  fully independent and the CIs are somewhat too narrow. The split is by an evolved trait, so
  a difference between halves shows memory matters more where it is large, not that size
  causes it: lineages that grew large memories may differ in other ways too.

The split was tried on the smoke CSVs only (seeds 9999-9996) to check that it runs; the
report change touches no simulation code.

## Explore result (seeds 0-29)

**A crash first.** The first explore run finished its simulations but crashed in the report's
pre-set splits (a gene prediction's 3-part setting read as 4 parts) before the CSVs were
written, so its data was lost. It had printed everything up to that section, and I read the
end of it (the rebirth tables and what each part does) before fixing the bug. The fix touched
only the report; the CSVs are now written before the report; the whole report was run on the
smoke CSVs first (commit `ea7b8ae`). The rerun on the same seeds printed the same 154 lines,
number for number, so the rerun is the same result, not a second draw.

Reproduction against v13 passed (both checks: 120 rows, 7,440 values, 0 mismatches). 3,076 s
on all cores. CSVs: `results/soul_rebirth_explore_{assays,windows}_1798252675.csv`. The report
re-prints identically from the CSVs (193 lines, 0 mismatches).

**Measure checks:** all OK. Machinery 1,920 of 1,920; channel shadows do not tell the worlds
apart; each part clearly can matter in both worlds (removing it from a full rebirth: soul
+10 to +11 px, memory +10 to +11 px, moment +129 to +135 px in ticks 1-50); 94-95% of deaths
carry a live moment; selection is acting in both worlds (`tau_mem`, `tau_mood`, `learn_soul`).

**Strength gate on the explore seeds (reported only; the rule applied to smoke seeds):** the
moment passes on all 30 seeds, the soul on 13 of 30 and memory on 4 of 30. In a full rebirth
the passed-on plan steers the newborn, so taking away the soul or memory rarely changes its
path in ticks 1-50, even though on average each clearly moves it.

**Predictions: 1 of 8 passed.**

| | Prediction | Result | |
|---|---|---|---|
| P1 | souls are passed on | still -0.057 +/- 0.122; restless +0.025 +/- 0.141 | FAIL |
| P2 | moments are shut out | still -0.036 +/- 0.120; restless -0.018 +/- 0.115 | FAIL |
| P3 | soul crosses more than the moment | still -0.022 +/- 0.154; restless +0.043 +/- 0.193 | FAIL |
| P4 | soul crosses more than memories | still -0.142 +/- 0.160; restless +0.032 +/- 0.186 | FAIL |
| P5 | soul passed on less where dangers move | +0.037 +/- 0.107 | FAIL |
| P6 | a past life's soul helps a newborn | +3.37 +/- 3.03 energy | PASS |
| P7 | a past life's moment harms a newborn | +0.20 +/- 3.68 energy | FAIL |
| P8 | a past life's memories help a newborn | +1.24 +/- 3.13 energy | FAIL |

**What it shows.**
- **Evolution does not choose what crosses death in this world.** None of the three channels
  moves away from its shadow in either world. This is not "no selection at all": in the same
  runs, memory's pace is made slow and the mood's fast, as in v13. The channels alone feel no
  selection.
- **That fits what crossing does to a newborn: very little.** A whole past life (all three
  parts) changes neither energy at tick 200 (-0.06 +/- 4.28) nor survival. A past life's
  soul alone helps a little (+3.4 energy, 2.1 +/- 1.5 percentage points fewer deaths by tick
  200); memories and the moment do nothing measurable to fitness. With effects that small,
  36 generations of drift swamp them. My bet (P2, P3 and P7 pass) was wrong on all three.
- **But the moment carries the person.** A newborn given a past life's moment heads for that
  life's goal (127 +/- 15 px closer to it than with another death's moment) and follows its
  path far more than with its soul and memory together (D in ticks 1-50: L 71 px, S+M
  182 px, none 212 px). What makes a newborn act like its past life is overwhelmingly the
  moment, and it is fitness-neutral: nature neither keeps nor blocks it.
- **Memory:** in the pre-set split, memory pulls the newborn towards its past life in both
  halves (alone: +24.6 and +28.9 px in ticks 1-50). By tick 200 it pulls more where lineages
  evolved large memories (on top of soul and moment, +35.6 vs +20.1 px; large - small
  +15.5 +/- 14.1, just clear, and an association, not a cause). P8 does not differ between
  halves.
- **Caveats:** fitness is measured only over a newborn's first 200 ticks; a small lifetime
  effect would be missed. 36 generations is short. The two worlds of a seed are not fully
  independent in the split.

**Observations registered for the confirm run** (not predictions; chosen after seeing explore;
all ten hold on explore): O1-O3 no channel is selected (null, both worlds); O4 `tau_mem` is
made slow (both worlds); O5 `tau_mood` is made fast in `still`; O6 a past life's soul lowers
deaths by tick 200; O7 a past life's moment sends the newborn towards its goal; O8 the moment
alone carries more of the past life's path than soul and memory together; O9 memory pulls
more by tick 200 in the large-memory half; O10 a whole past life neither helps nor harms
(null). O1-O3 and O10 are null results: they can only say no effect was found.

## Confirm result (held-out seeds 10000-10059, run once)

Run once, as registered: 6,276 s on all cores, 3,816 rebirths. CSVs:
`results/soul_rebirth_confirm_{assays,windows}_1798277380.csv`. The report re-prints
identically from the CSVs (250 lines, 0 differences). As designed, the confirm run does not
repeat the reproduction check against v13 (it passed on explore and the code is unchanged
since commit `e9a8da3`).

**Measure checks:** all OK. Machinery 3,816 of 3,816; channel shadows do not tell the worlds
apart; each part clearly can matter in both worlds (removing it from a full rebirth, ticks
1-50: soul +11 to +17 px, memory +15 to +16 px, moment +113 to +125 px); 91-93% of deaths
carry a live moment; selection is acting in both worlds (`still`: `w_soul`, `w_mood`,
`tau_mem`, `tau_mood`, `tau_plan`; `restless`: `tau_mem`, `tau_mood`).

**Strength gate on the confirm seeds (reported only):** the moment passes on all 60 seeds,
the soul on 36 of 60 and memory on 25 of 60. Same pattern as explore: in a full rebirth the
passed-on plan steers, which hides the soul and memory from this test, though check 3 says
both clearly move the newborn on average.

**Predictions: 2 of 8 passed.**

| | Prediction | Explore | Confirm | |
|---|---|---|---|---|
| P1 | souls are passed on | FAIL | still +0.053 +/- 0.083; restless +0.040 +/- 0.093 | FAIL |
| P2 | moments are shut out | FAIL | still +0.053 +/- 0.086; restless +0.004 +/- 0.083 | FAIL |
| P3 | soul crosses more than the moment | FAIL | still +0.001 +/- 0.115; restless +0.036 +/- 0.131 | FAIL |
| P4 | soul crosses more than memories | FAIL | still -0.025 +/- 0.124; restless -0.040 +/- 0.128 | FAIL |
| P5 | soul passed on less where dangers move | FAIL | -0.008 +/- 0.056 | FAIL |
| P6 | a past life's soul helps a newborn | PASS | +2.77 +/- 2.38 energy | PASS |
| P7 | a past life's moment harms a newborn | FAIL | -2.50 +/- 2.58 energy | FAIL |
| P8 | a past life's memories help a newborn | FAIL | +3.45 +/- 1.99 energy | PASS |

**Observations: 10 of 10 held** (O1-O3 channels not selected; O4 `tau_mem` slow in both
worlds; O5 `tau_mood` fast in `still`; O6 soul lowers deaths by tick 200, -0.024 +/- 0.012;
O7 moment sends the newborn towards the past life's goal, -104 +/- 10 px; O8 moment alone
carries more of the path than soul and memory together, -89 +/- 14 px; O9 memory pulls more
in the large-memory half, +11.0 +/- 9.5 px; O10 a whole past life is fitness-neutral,
-0.65 +/- 2.65 energy).

**What v14 settles (held on both seed sets):**
- **Evolution does not choose what crosses death in this world.** No channel moves clearly
  away from its shadow on either seed set, while other mind genes are clearly selected in
  the same runs (memory slow, mood fast, as in v13).
- **A whole past life is fitness-neutral for a newborn** over 200 ticks, on both seed sets.
- **A past life's soul alone helps a little** (P6 and O6 on both sets: about +3 energy and
  2 percentage points fewer deaths by tick 200).
- **The moment carries the person.** On both sets a newborn given a past life's moment heads
  for that life's goal (about 104-127 px closer than with another death's moment) and
  follows its path far more than with soul and memory together.
- **Memory carries some of the person, more where lineages evolved large memories**
  (association, not cause).

**Not settled:**
- **Whether memories help a newborn's fitness:** P8 passed on confirm (+3.45 +/- 1.99), not
  on explore (+1.24 +/- 3.13).
- **Whether memory's channel is weakly selected:** real - shadow leans upward in three of
  four world-seed-set cells (confirm still +0.079 +/- 0.081, restless +0.080 +/- 0.087;
  explore still +0.084 +/- 0.111, restless -0.007), none clear. Pooling the seed sets after
  the fact is not allowed by the protocol, so this is a lead for a future test, not a result.
- **Whether the moment harms:** L - none was -2.50 +/- 2.58 on confirm, +0.20 on explore;
  neither clear.

**Caveats:** fitness is measured only over a newborn's first 200 ticks; a small lifetime
effect would be missed. 36 generations is short. In a full rebirth the passed-on plan hides
the soul and memory from the strength gate.
