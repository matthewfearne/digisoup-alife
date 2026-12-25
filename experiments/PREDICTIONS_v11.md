# Soul inheritance v11: predictions

Written 2026-12-25, before v11 (`soul_identity.py`) existed or produced any result.

## Why v11

The project began with a question about rebirth: many traditions say **tendencies carry
over, memories don't.** You wouldn't remember being someone, but their leanings come with
you. v1-v5 tested whether learned leanings can be passed on and help. v6-v10 drifted into
a different question: when inheriting a soul *pays*, and what evolution does with it.

v11 goes back to Matt's question: **what is a soul, compared with memory and with
consciousness?** A simulation can't measure experience, and these critters have none. What
it can do is give each critter three separate parts of a mind, each defined so that it can
be lifted out and handed over, and then ask which part carries *the individual*:

| Layer | Stands for | What it is in the sim |
| --- | --- | --- |
| **Soul (S)** | character, leanings | v5's soul: a slow-learned value for each of the 25 zones, plus caution |
| **Memory (M)** | autobiography | a log of the critter's last 20 big events: where, when, how much it gained or lost |
| **Live state (L)** | the moment: a working stand-in for consciousness | what it is doing right now: the zone it is heading for and how long it will keep going, and whether it was hurt this tick |

The **body** (genome, energy, age) is kept separate from all three.

The test is a **replacement test**. At a given moment, a living critter's mind is swapped
for a copy that keeps only some layers. The copy carries on from exactly the same spot, in
exactly the same world, at exactly the same moment. Then:

- **How far does its path stray from the path the original took?**
- **How far does the original stray from itself** if it carries on with a different run of
  chance? That's the ceiling: as close as anything can be to being that critter.
- **How far does a blank mind in the same body stray?** That's the floor: a stranger in its
  shoes.

If a copy with only the soul stays as close to the original's path as the original stays to
itself, then in this world the soul *is* the individual. If it needs the live state too,
then what makes "someone" is the running process, and the soul is just luggage.

## The world

v5's harsh world exactly (`soul_harsh.py`): 5 x 5 zones of 400 px, ten-times upkeep,
conserved sharing, newborns at 150 energy paid by the parent, two toxic zones, the blight
zone (deadly for 25 ticks every 250), one change at tick 1500, 3000 ticks. The population
inherits souls as v5's `dead_100`: each newborn's soul blends 100 of the last 300 deaths.
Newborns start with empty memory and no live state. `src/` stays unchanged; v11 extends
`soul_harsh.py` by subclassing.

## The three layers, as working parts

In v5 a critter's only live state is a one-tick hurt flag, and it has no memory of events.
For memory and live state to be worth handing over, they must change what a critter does,
so v11 critters use all three in every tick of their lives:

- **Soul.** Exactly v5's: learned from each tick's gain (learning rate 0.2, fading 0.001 per
  tick), caution rising with pain and decaying by 0.998 per tick. Caution decays over
  hundreds of ticks, so it counts as character and belongs to the soul, as in v1-v10.
- **Memory.** Any tick with a gain of more than +2 (a meal) or less than -2 (pain) is logged
  as (zone, tick, gain). The newest 20 are kept. When choosing where to steer, each zone's
  value is its soul value plus `EPI_WEIGHT` (0.05) x the sum, over logged events in that
  zone, of gain x exp(-age / 100), where age is the ticks since the event. A meal (+40)
  just now adds 2.0 to its zone; after 100 ticks, 0.74.
- **Live state.** When a critter steers toward a neighbouring zone, it keeps heading there
  for up to `FOCUS_TICKS` (20) ticks, without deciding again, unless it arrives, flinches,
  or the focus runs out. The live state is that focus (target zone and ticks left) plus the
  hurt flag that triggers a flinch. A critter moves 5-15 px a tick and a neighbouring
  zone's centre is 200-600 px away, so reaching it takes about 15-120 ticks. The focus is a
  short burst of purpose, not a whole journey.

Everything else about moving, eating, learning and breeding is v5's.

## The replacement test (assays)

The base run plays out normally. At ticks **1000, 1250, 2000 and 2500** (each 200-tick
assay ends before the next one or the change at 1500), five living critters aged at least
100 ticks are picked as targets, by a generator seeded from the seed and the tick. For
each target, the whole world is deep-copied for every run below, so the base run is never
touched. Each run lasts **200 ticks** and records the target's position every tick.

- **Reference.** The original, unchanged, with chance stream A.
- **Conditions.** The target's mind is replaced, then the world runs with chance stream B.
  Each of the 8 combinations of layers kept (none, S, M, L, S+M, S+L, M+L, S+M+L) is run in
  two bodies:
  - **own body:** the target's own genome, energy, age, type and histories;
  - **swapped body:** all of those copied from another living critter (picked once per
    target), placed at the target's spot. The other critter stays where it is.

  A layer not kept is blank: soul all zeros with caution 0, memory empty, no focus, not hurt.
  So `S+M+L / own` is the original carrying on with different chance. It is the **self**
  run, the ceiling. `none / own` is the floor: the same body with an empty mind.
- **Borrowed souls, the "any critter or this one?" control.** Two more runs in the
  target's own body, with no memory and no live state, stream B:
  - **`S_other`:** the soul and caution of the same other critter whose body is used in the
    swapped runs.
  - **`S_avg`:** the average soul and caution of every other living critter at that
    moment: a generic soul for this world, belonging to no one.

  If souls are all alike, these do as well as the target's own soul. If the soul carries
  *this* critter, its own soul keeps it closer to its path than either.
- **Machinery check.** `S+M+L / own` with stream A must reproduce the reference exactly.

That's 20 runs of 200 ticks per target, about 20 targets per seed.

## Measures

- **Distance from the original, D:** the mean straight-line distance in pixels between the
  target's position in a run and its position in the reference, over the assay's ticks. If
  the target dies in either run, its position stays where it died for the rest of the
  comparison.
  - **Early:** ticks 1-20, while the live state can still matter.
  - **Late:** ticks 21-200.
  - **Full:** ticks 1-200.
- Each seed contributes the mean over its targets for each condition. Conditions are
  compared **paired by seed**.
- **Identity score, descriptive:** I = (D_floor - D) / (D_floor - D_self), computed from
  the means over all seeds. 1 means as close to the original as the original is to itself;
  0 means no closer than an empty mind in the same body.
- **How alike are souls?** At each assay start, for each target:
  - **local agreement:** whether the other critter's soul, and the average soul, would pick
    the same zone as the target's own soul from where the target stands (its zone and its
    neighbours, the only zones steering looks at);
  - **whole-soul correlation:** the correlation, over all 25 zones, between the target's
    soul and each borrowed soul.
- Also reported: whether the target dies within the assay in each condition; how often
  memory changes a steering choice in the base run; and how often a move is driven by focus.

## Measure checks (read before any prediction)

1. **Machinery:** every `S+M+L / own` stream-A run equals its reference at every tick.
2. **A mind must matter at all:** over the full window, D_floor - D_self must be clearly
   positive. If it isn't, paths are so random that no mind shows, and P1-P10 are reported
   as unreadable.
3. **Memory must be working:** in the base run, memory must change at least 5% of steering
   choices compared with steering by the soul alone. If it doesn't, P4 is reported as a weak
   test, since memory would carry little only because it does little.

## Rules

- **Reproduction checks first.**
  - With memory weight 0, focus off and no assays, v11 must equal v5's `dead_100` row for
    row for all 3000 ticks on explore seeds 0 and 1, in every column v5 writes except the
    condition name.
  - With assays on, the base run's rows must equal the base run with assays off: the
    copies must never leak back.
  - A 1e-12 nudge to any value must make each check fail.
  - Unit checks: memory logs only big events and keeps 20; its pull fades as stated; focus
    holds a target for at most 20 ticks and clears on arrival or a flinch; each layer is
    copied, and blanked, alone.
- **Smoke test on seed 9999 only**, blind, to check the code runs and to time it. If a seed
  takes more than 15 minutes on one core, targets drop to 3 per assay time, decided before
  the explore run and logged.
- **Explore on seeds 0-29.** Log any change made after seeing them below, before the
  confirm run.
- **Confirm once on seeds 7000-7059.** No version has run these. Report the result whatever
  it is.
- "Clear" means the paired 95% confidence interval (1.96 x sd / sqrt(n)) excludes zero.
  Pairs are by seed.

## Predictions

My bet, made before any v11 run: **the soul carries the individual over time; the live
state carries only the moment.** A copy with the soul behaves like the original once the
moment has passed, but not at first: what it lacks at first is the original's train of
thought.

| ID | Prediction | Check (own body unless stated) |
| --- | --- | --- |
| P1 | The soul carries the individual. | Full: D(S) is clearly less than D(none). |
| P2 | The live state is only a brief echo. | Early: D(L) is clearly less than D(none). Late: D(L) is *not* clearly less than D(none). Both parts must hold. |
| P3 | Over time, the soul carries more of the individual than the live state. | Full: D(S) is clearly less than D(L). |
| P4 | Memory carries less of the individual than the soul. | Full: D(M) is clearly more than D(S). |
| P5 | Without the live state, the copy is not the same one *carrying on*. | Early: D(S+M) is clearly more than D(self). |
| P6 | Once the moment has passed, soul and memory are most of the individual. | Late: identity score of S+M is at least 0.75. |
| P7 | The soul carries the individual into a new body. | Swapped body, full: D(S) is clearly less than D(none). |
| P8 | The body matters too: the soul is more itself in its own body. | Full: D(S, swapped) is clearly more than D(S, own). |
| P9 | The soul is *this* critter's, not just any soul from this world. | Full: D(S) is clearly less than D(S_avg). |
| P10 | ...and another critter's soul makes a worse copy than its own. | Full: D(S) is clearly less than D(S_other). |
| - | Exploratory, no prediction: D and identity score for all 18 conditions in each window; local agreement and whole-soul correlation; D(S_avg) against D(none); death within the assay by condition; D over time, tick by tick; memory's share of changed choices; focus's share of moves; each layer's added value on top of the others. | Reported, not scored. |

Why some of these could fail:

- **P1.** Souls in this world may be too alike to tell critters apart. Every soul starts
  from a blend of 100 deaths and lives in the same world, so most may say much the same
  thing: fear the toxic zones, like the cold. Then a soul would make a copy behave like
  *any* critter, not like *this* one. It would still beat an empty mind, so P1 may pass for
  the wrong reason. P1 alone can't tell; P9 and P10 are there to tell. Also, the soul only steers 30-90%
  of the time, and only toward neighbouring zones, so paths can split by chance within a
  few ticks whatever the mind holds.
- **P2.** The focus lasts up to 20 ticks, but the place a critter reaches in those ticks
  shapes everything after. A short echo may leave a long trace, so the late part could fail.
  Or the focus may be too short to show even early.
- **P3.** If souls are too alike (see P1), the live state's echo, which is specific to this
  critter at this moment, could carry as much over 200 ticks as the soul does.
- **P4.** Memory is specific to this critter and recent, while the soul is a smoothed
  average that may look like everyone else's. Memory could carry more of the *individual*
  even if it carries less knowledge. That would be an interesting failure.
- **P5.** If the focus barely changes paths, a copy with soul and memory may be as close
  as the self run from the first tick.
- **P6.** The riskiest. Paths split by chance and never rejoin, so even the self run strays
  far over 200 ticks, and every condition's late distance may crowd near the floor. Then
  the identity score is the ratio of two small differences and could land anywhere.
- **P7.** A swapped body brings different wanderlust (step size) and temperature tolerance,
  which change how fast and where a critter goes. That alone may swamp the soul.
- **P8.** If the body barely matters next to chance, own and swapped bodies may look the
  same.
- **P9.** This is the test of the main risk, and I think it may well fail. Every soul starts
  as a blend of 100 deaths, and zones a critter never visits keep that shared start. But
  learning at rate 0.2 quickly overwrites the zones it *does* visit, and targets are at
  least 100 ticks old and are standing in zones they have visited. So I bet own souls are
  individual where it counts, around where the critter is, but only narrowly. If P9 fails,
  then in this world a soul is a culture, not a person.
- **P10.** Another critter's soul was learned somewhere else, so around the target's spot
  it may hold only the shared start, much like the average soul. Or it may be actively
  misleading, which would make P10 pass even if P9 fails. That's why P9, not P10, is the
  key test.

## Smoke test and checks

Done 2026-12-25, after `soul_identity.py` was written and before any explore seed was run.
No design value was changed.

- **Code.** `soul_identity.py` subclasses v5's `HarshCritter` and `World`; `src/` and every
  earlier script are unchanged. v5's world builds critters (starting ones, spawns and
  children) through the module name `HarshCritter`, so v11 points that name at its own
  critter class. This is commented in the script and covered by the reproduction check.
- **Reproduction.** With memory weight 0, focus off and no assays, v11 equals v5's
  `dead_100` on explore seeds 0 and 1 for all 3000 ticks: 60 rows, 2,100 values, 0
  mismatches. A 1e-12 nudge is caught. With memory and focus on, the rows differ, as they
  should. The explore run repeats this check before printing any result.
- **No leaks.** On seed 0 (2 targets per assay, to keep the check quick), the base run with
  assays equals the base run without them on every row and column through tick 2300. A
  1e-12 nudge is caught.
- **Machinery.** On those 6 targets, `S+M+L / own` on chance stream A reproduced the
  reference at every tick, and the self run on stream B differed from it.
- **Unit checks.** All passed:
  - Memory logs only ticks with gain beyond +/-2, keeps the newest 20, and a +40 meal pulls
    2.00 at once and 0.74 after 100 ticks.
  - A steering decision sets a focus for 19 more ticks (20 in all), held at most that long,
    cleared on arrival and on a flinch.
  - For each of the 8 layer sets, the kept layers are copied, the others blank, and the
    body untouched.
  - A swap copies the partner's body (its own genome dict), keeps the target's soul and
    spot. `S_other` puts in the partner's soul with no memory or live state.
- **One thing seen in the unit check** (seed 5, 300 ticks, not a result): memory changed
  3,833 of 6,634 steering choices (58%), far above measure check 3's 5% floor, and focus
  drove 18% of moves. So memory is a strong force in these minds. `EPI_WEIGHT` was fixed in
  the predictions and is left at 0.05.
- **Smoke test** (seed 9999, blind: only the timing, the target count and the machinery
  check were read). It ran cleanly: 20 targets, machinery exact for 20 of 20. A seed costs
  301 s of one core, under the 900 s limit, so targets stay at 5 per assay time. The explore
  run should take about 15 minutes, and the confirm run about 25.

## Explore result (seeds 0-29)

Run 2026-12-25, 1,063 s, 600 targets (20 per seed). Files:
`results/soul_identity_explore_assays_1798148817.csv` and
`results/soul_identity_explore_windows_1798148817.csv`.

**Checks.** Reproduction against v5 PASS (60 rows, 2,100 values, 0 mismatches). Measure
checks:
1. Machinery exact for 600 of 600 targets.
2. A mind matters: D(none) - D(self), full = +185.7 +/-14.1. OK.
3. Memory changed 44.0% of steering choices (needs 5%). OK. Focus drove 10.8% of moves.

**8 of 10 predictions passed.**

| ID | Result (paired by seed, +/- 95% CI) | |
| --- | --- | --- |
| P1 | D(S) - D(none), full: -86.4 +/-15.0 | PASS |
| P2 | D(L) - D(none): early -3.5 +/-2.3, late -3.9 +/-5.3 | PASS |
| P3 | D(S) - D(L), full: -82.5 +/-16.9 | PASS |
| P4 | D(M) - D(S), full: -16.2 +/-20.3 | FAIL (memory, if anything, carries a little *more*) |
| P5 | D(S+M) - D(self), early: +1.0 +/-0.8 | PASS (clear, but 1 px against an early D of 35) |
| P6 | late identity score of S+M: 1.01 | PASS |
| P7 | D(S, swap) - D(none, swap), full: -87.6 +/-17.9 | PASS |
| P8 | D(S, swap) - D(S, own), full: +1.6 +/-11.3 | FAIL |
| P9 | D(S) - D(S_avg), full: -69.0 +/-15.9 | PASS |
| P10 | D(S) - D(S_other), full: -38.1 +/-15.3 | PASS |

Identity scores (own body; 1 = the original rerun with fresh chance, 0 = an empty mind):

| Mind kept | early | late | full |
| --- | --- | --- | --- |
| none | 0.00 | 0.00 | 0.00 |
| live state only | 0.07 | 0.02 | 0.02 |
| soul only | 0.52 | 0.46 | 0.47 |
| memory only | 0.59 | 0.55 | 0.55 |
| soul + live | 0.54 | 0.45 | 0.46 |
| memory + live | 0.66 | 0.56 | 0.57 |
| soul + memory | 0.98 | 1.01 | 1.01 |
| average soul | 0.12 | 0.09 | 0.09 |
| another's soul | 0.24 | 0.26 | 0.26 |

What it shows, on these seeds:

1. **Soul and memory together are the whole individual.** A copy with both stays as close
   to the original's path as the original stays to itself (identity 1.01 late). Each alone
   carries about half, and the halves add up: memory adds clearly to the soul and the soul
   adds clearly to memory.
2. **The soul is individual, not generic.** A critter's own soul carries 0.47; the average
   soul of everyone alive carries 0.09 and another critter's soul 0.26. Souls agree only
   partly: from where the target stood, another soul would pick the same zone 42% of the
   time and the average soul 37%; over all 25 zones they correlate 0.46 and 0.55. So the
   main risk named above did not happen: here a soul is a person, not just a culture.
3. **The live state carries almost nothing.** Alone it gives a small early echo (0.07) that
   is gone by tick 20; on top of soul and memory it adds 1 px in the first 20 ticks and
   nothing after. P2 and P5 passed, but both effects are tiny. The live state *as defined
   here* is thin: only 10% of targets were focused when tested, and focus drove 11% of
   moves. So this says little about a richer "moment"; it says this one didn't matter.
4. **Memory, not the soul, is slightly the stronger half** (P4 failed, not clearly). The
   memory weight was fixed in advance, and it turned out strong (it changed 44% of choices).
5. **The body carries nothing by itself** (an empty mind in a borrowed body strays as far
   as in its own), and the soul alone doesn't care which body it is in (P8 failed). But a
   copy with soul *and* memory is clearly a little closer to the original in its own body
   (+10.9 +/-5.9 px), so once the mind is complete the body starts to show.
6. **Another critter's soul beats the average soul** (-30.9 +/-17.7), and even the average
   soul narrowly beats an empty mind. A real, sharp soul from someone else is a better guide
   to this critter than a blurred average of everyone.
7. Deaths: 31% of targets died within the 200 ticks in the reference run; empty minds died
   most (38%), copies with a soul least (29-34%).

## Changes after explore

Logged 2026-12-25, before the confirm run. No change to the world, layers, assays, measures
or predictions. Added only: eight observations from the explore run, checked on the
held-out seeds and not scored, and their report lines in `soul_identity.py`
(`OBSERVATIONS`). Re-printing the explore report from the CSVs gives the same predictions.

| ID | Observation (full window, paired by seed) | Explore |
| --- | --- | --- |
| O1 | Memory alone carries the individual: D(M) - D(none) < 0 | -102.6 +/-11.4 |
| O2 | Memory adds to the soul: D(S+M) - D(S) < 0 | -101.4 +/-15.7 |
| O3 | The soul adds to memory: D(S+M) - D(M) < 0 | -85.2 +/-12.3 |
| O4 | With soul and memory, the body matters: D(S+M, swap) - D(S+M, own) > 0 | +10.9 +/-5.9 |
| O5 | Another's soul beats the average soul: D(S_other) - D(S_avg) < 0 | -30.9 +/-17.7 |
| O6 | The average soul still beats an empty mind: D(S_avg) - D(none) < 0 | -17.4 +/-14.9 |
| O7 | The live state adds nothing to the soul over time: D(S+L) - D(S) not clearly below 0 | +1.5 +/-3.5 |
| O8 | The body alone carries nothing: D(none, swap) - D(none, own), CI includes 0 | +2.8 +/-12.6 |

## Confirm result (held-out seeds 7000-7059, run once)

Run 2026-12-25, once, 2,237 s, 1,200 targets (20 per seed). Files:
`results/soul_identity_confirm_assays_1798151936.csv` and
`results/soul_identity_confirm_windows_1798151936.csv`.

**Measure checks.**
1. Machinery exact for 1,200 of 1,200 targets.
2. A mind matters: D(none) - D(self), full = +176.7 +/-10.5. OK.
3. Memory changed 45.0% of steering choices. OK. Focus drove 10.2% of moves.

**7 of 10 predictions passed.**

| ID | Explore | Confirm | |
| --- | --- | --- | --- |
| P1 | -86.4 +/-15.0 | -94.8 +/-12.4 | PASS |
| P2 | early -3.5 +/-2.3, late -3.9 +/-5.3 | early -2.2 +/-1.1, late -2.9 +/-2.2 | **FAIL** (the late trace is now clear) |
| P3 | -82.5 +/-16.9 | -92.0 +/-11.9 | PASS |
| P4 | -16.2 +/-20.3 | -6.0 +/-14.1 | FAIL |
| P5 | +1.0 +/-0.8 | +0.7 +/-0.3 | PASS (clear, but under 1 px) |
| P6 | 1.01 | 0.99 | PASS |
| P7 | -87.6 +/-17.9 | -101.1 +/-10.9 | PASS |
| P8 | +1.6 +/-11.3 | +1.8 +/-6.0 | FAIL |
| P9 | -69.0 +/-15.9 | -64.8 +/-12.1 | PASS |
| P10 | -38.1 +/-15.3 | -43.9 +/-9.2 | PASS |

**7 of 8 observations held.**

| ID | Confirm | |
| --- | --- | --- |
| O1 memory alone carries the individual | -100.8 +/-10.3 | holds |
| O2 memory adds to the soul | -80.8 +/-9.1 | holds |
| O3 the soul adds to memory | -74.7 +/-9.5 | holds |
| O4 with soul and memory, the body matters | +1.7 +/-2.7 | **not clear** |
| O5 another's soul beats the average soul | -20.9 +/-10.6 | holds |
| O6 the average soul still beats an empty mind | -30.0 +/-14.7 | holds |
| O7 the live state adds nothing to the soul over time | -1.0 +/-1.5 | holds |
| O8 the body alone carries nothing | +8.1 +/-9.8 | holds |

Identity scores, own body, full window (explore / confirm): live state 0.02 / 0.02; soul
0.47 / 0.54; memory 0.55 / 0.57; soul + memory 1.01 / 0.99; average soul 0.09 / 0.17;
another's soul 0.26 / 0.29. Souls agreed only partly on both sets: another soul picked the
same zone as the target's own 42% / 43% of the time, the average soul 37% / 38%.

**What v11 settles (held on both seed sets):**

1. **Soul and memory together are the whole individual.** A copy with both behaves as the
   original does when it carries on with fresh chance (identity 1.01 and 0.99). Each alone
   carries about half, and each adds clearly to the other.
2. **The soul is individual.** A critter's own soul keeps it far closer to its path than the
   average soul of everyone alive (P9) or another critter's soul (P10). Souls share a
   culture (the average soul still beats an empty mind), but each is also a person.
3. **The live state carries almost nothing.** Its identity score is 0.02 on both sets. On
   top of soul and memory it changes paths by under 1 px in the first 20 ticks. P2 failed on
   the confirm seeds only because the tiny echo left a tiny lasting trace (about 3 px out of
   300), the way the failure reasons above foresaw.
4. **Memory and soul carry about equal shares**; memory is not clearly stronger or weaker
   (P4 failed on both sets, in the same direction).
5. **The body carries nothing that shows here.** An empty mind in a borrowed body strays as
   far as in its own, a soul is as much itself in either body (P8 failed on both sets), and
   on the confirm seeds even a full mind no longer showed its own body's mark (O4).

**Limits.** "Identity" here is behavioural: how closely a copy's path follows the
original's over 200 ticks. The live state was deliberately simple and thin (a 20-tick focus
held by about 9-10% of targets when tested, plus a hurt flag), so v11 shows that *this*
moment carries little, not that no richer moment could. Memory's weight was fixed before any
run and turned out strong (it changed 44-45% of choices); a weaker weight would shift the
split between soul and memory. The body here is only a genome, energy and age; its genes
change step size and temperature tolerance, which may simply be too little to show.

## Correction after confirm (analysis chosen after seeing results)

The headline "the live state carries almost nothing (0.02)" was wrong as stated. It averages
over every target, but only targets that were mid-focus when tested had any live state to
copy: 60 of 600 on explore, 103 of 1,200 on confirm. For the other 90%, "copy the live state"
copied an empty focus and a hurt flag that lasts one tick, so it could not differ from an
empty mind. The 0.02 measures how often a live state existed, not what it carried.

Split by whether the target was mid-focus (identity on the same scale as above; px are
`D(empty mind) - D(live state only)`, mean over seeds with a 95% CI):

| | Explore, mid-focus (n=60) | Confirm, mid-focus (n=103) | Not mid-focus (both) |
|---|---|---|---|
| Identity, ticks 1-20 | 0.49 | 0.38 | 0.00 |
| Identity, ticks 21-200 | 0.15 | 0.11 | 0.00 |
| Live state alone vs empty, ticks 1-20 | +37.6 ± 23.0 px | +23.5 ± 10.4 px | |
| Live state alone vs empty, ticks 1-200 | +44.3 ± 57.9 px | +43.7 ± 27.9 px | |
| Live state on top of soul+memory, ticks 1-20 | +16.5 ± 16.8 px | +7.5 ± 4.3 px | |

So where a moment existed, it carried a real share of the individual: about two fifths of
the first 20 ticks on its own, clearly on both seed sets, and on the confirm seeds a lasting
effect over the full 200 ticks. On top of soul and memory it still added a little early on
the confirm seeds. This split was not pre-registered and the explore groups are small, so it
is a lead to test, not a result. What v11 does show is that its design could not answer the
question about the moment: the live state was absent most of the time, it held only a
choice soul and memory had already made, and it lasted a tenth of the test window. The smoke
test measured memory's strength (58% of choices) but never checked the live state's, which
should have been caught before explore.
