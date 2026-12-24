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

(Filled in after the explore run.)

## Changes after explore

(Any change made after seeing explore results, logged here before the confirm run.)

## Confirm result (held-out seeds 7000-7059, run once)

(Filled in after the confirm run, whatever it shows.)
