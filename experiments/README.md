# Soul experiments in DigiSoup-ALife

Can a pattern learned during one life carry tendencies into a new life that has none of
the memories? These experiments test a digital version of that question in five steps,
from a tiny world to the full DigiSoup sim and a harsh version of it.

To rerun any of it, see [HOME_PC_GUIDE.md](HOME_PC_GUIDE.md).

## Where the idea came from

The question came out of a conversation about microtubules, the "tardigrade freeze" in
Matt's mirror-node organism, and reincarnation. Many traditions treat rebirth as a
continuation of tendencies rather than memories: you would not remember being someone
else, but some of their leanings would carry over. If a soul is a pattern rather than a
substance, that becomes testable in a simulation: let critters learn during their lives,
pass what they learned to newborns in different ways, and measure what changes.

## What a "soul" is here

A critter's soul is learned during its life. Its genome never sets it.

- **Memory:** one value per zone of the world, learned from the energy the critter gained
  or lost there (a running average with learning rate 0.2).
- **Caution:** a general tendency that rises with pain and slowly decays.

Each tick, a critter may steer toward the best-remembered neighbouring zone, with
probability 0.3 + 0.6 x caution. From v3 on, it may also flinch away after a painful tick,
with probability equal to its caution. Otherwise it wanders as normal.

At birth, a newborn gets a soul according to its condition: blank, a parent's soul, a dead
critter's soul, a blend of several (up to 100 in v5), only the caution, a scrambled copy, a
soul from a different world, or star souls (v5).

## How the experiments are run

- **Predictions first.** From v2 on, predictions were written in a `PREDICTIONS` file
  before the script produced any result.
- **Explore, then confirm.** Each version is explored on one set of seeds. Any change
  made after looking is logged, then the result is confirmed once on held-out seeds and
  reported whatever it is.
- **Paired by seed.** Every condition in a seed starts from the same world and critters,
  so conditions are compared by per-seed differences with 95% confidence intervals.
  "Clear" means the interval excludes zero.
- **Controls for "anything but blank".** `scrambled` (v1) and `other_world` (v2 to v4) are
  real souls with irrelevant content. They separate the effect of what a soul knows from
  the effect of just not starting blank.

## Results at a glance

| Version | Script | World | Question | Held-out result |
| --- | --- | --- | --- | --- |
| v1 | `soul_inheritance.py` | Small 8x8 world, no reproduction | Does a soul carry tendencies into an untrained life? | Not pre-registered; 100 seeds |
| v2 | `soul_generations.py` | v1's world, 12 generations | What happens over a chain of reincarnations? | 5 of 5 predictions |
| v3 | `soul_forgetting.py` | v2 plus forgetting, a fair fear measure, a flinch reflex | Does forgetting help? Was v2's fear real? | 6 of 8 predictions |
| v4 | `soul_fullsim.py` | The full DigiSoup sim | Does any of it survive in the real sim? | 1 of 7 predictions; all 9 explore observations replicated |
| v5 | `soul_harsh.py` | A harsh, varied DigiSoup | Do souls matter when life is hard? What do many souls, or star souls, add? | 8 of 8 predictions; all 10 explore observations replicated |

## v1: one generation passes souls to untrained critters

Parents live 300 ticks in a world with a 2x2 toxic area, then their souls seed a fresh,
untrained population. That population lives 200 ticks either in the same world or in a
changed one, where the toxic area has moved and its old spot is now good food.

```
SAME WORLD (toxic area where the parents met it)
group         toxic ticks             survival %              final energy
blank         4.39                    57.0                    31.8
single        2.72 (-1.67 +/-0.16)*   67.2 (+10.3 +/-1.4)*    37.2 (+5.3 +/-1.2)*
many          1.99 (-2.40 +/-0.14)*   71.7 (+14.7 +/-1.5)*    37.8 (+5.9 +/-1.3)*
scrambled     3.59 (-0.80 +/-0.14)*   60.8 (+3.8 +/-1.3)*     34.5 (+2.7 +/-1.0)*
tendency_only 4.30 (-0.09 +/-0.13)    59.3 (+2.3 +/-1.2)*     32.8 (+0.9 +/-1.2)

KEY COMPARISONS (paired by seed, +/- 95% CI)
  Does the actual pattern matter? single vs scrambled, toxic ticks: -0.87 +/-0.12 (clear)
  Tendency without memory: tendency_only vs blank, toxic ticks: -0.09 +/-0.13 (not clear of zero)
  Inherited fear of a now-safe spot: many vs scrambled, old-spot ticks: -9.07 +/-0.67 (clear)
```

A blend of five souls cut time in the toxic area by 55% and raised survival by 15 points.
The actual pattern mattered: a real soul beat a scrambled one.

### What longer lives change

`soul_length_sweep.py` reruns v1 with different life lengths (50 seeds each):

```
TEST LENGTH (parent phase fixed at 300)
parent   300 test   50 | blank toxic  1.58 single  -37% many  -61% | surv blank  99% many 100% | old-spot many-vs-scr  -2.95+/-0.36
parent   300 test  200 | blank toxic  4.32 single  -37% many  -55% | surv blank  58% many  72% | old-spot many-vs-scr  -8.76+/-1.04
parent   300 test  800 | blank toxic  7.77 single  -29% many  -43% | surv blank  40% many  42% | old-spot many-vs-scr -18.51+/-2.41

PARENT LENGTH (test phase fixed at 200)
parent   100 test  200 | parents met toxic  59% | single  -22% many  -45% | surv blank  58% many  69%
parent   300 test  200 | parents met toxic  83% | single  -37% many  -55% | surv blank  58% many  72%
parent  1000 test  200 | parents met toxic  91% | single  -44% many  -58% | surv blank  58% many  74%
```

(Columns trimmed for width; the script prints a few more.) Longer test lives dilute the
head start, because newborns catch up by learning for themselves. Longer parent lives make
richer souls and a bigger head start.

## v2: a chain of 12 reincarnations

Each generation lives one life, dies, and seeds the next. At generation 6 the world
changes. All 5 predictions held on the held-out seeds 1000-1099:

| ID | Prediction | Held-out result |
| --- | --- | --- |
| P1 | Souls give a head start in every generation | `single` and `many` beat `blank` in 10 of 10 checks |
| P2 | A real soul beats one from another world | -0.48 +/- 0.05 early toxic ticks |
| P3 | Knowledge doesn't fade in a stable world | It grew: -1.53 +/- 0.06 stronger by generation 5 |
| P4 | Fear outlives the danger | `many` still feared the old spot at generation 11: -0.64 +/- 0.03 (partly a measuring artefact; see surprise 5) |
| P5 | Relearning after the change is fast | -0.86 +/- 0.09 early ticks in the new toxic area at generation 7 |

## v3: forgetting, a fairer fear measure, and a flinch reflex

v3 fixed v2's three weak points: memories never faded, fear was measured in a way that
made any well-travelled soul look scared, and caution could do nothing on its own. Four
forgetting rates ran side by side. 6 of 8 predictions held on the held-out seeds, and the
two that failed corrected a v2 claim (see surprise 5).

| | No forgetting | Light (0.001) | Heavy (0.01) |
| --- | --- | --- | --- |
| Head start, single soul (early toxic ticks; blank 1.64) | 0.76 | 0.78 | 1.03 |
| Survival after the world changed, richest soul | 57.5% | 63.6% | 61.1% |
| Survival after the change, blended soul | 61.3% | 64.3% | 59.1% |

Light forgetting kept almost the whole head start and removed most of the cost of old
fear.

## v4: the soul inside the full DigiSoup sim

The soul was added to the main DigiSoup sim (`src/simulation.py` and `src/critter.py`) with
every original rule kept: reproduction with a mutating genome, predation below 100 energy,
sharing above 200, the 600 population cap and the 12 behaviour types. One of the 25 zones is
toxic (2 energy per tick), and at tick 1500 it moves. Memories fade at 0.001 per tick, v3's
best rate. Seven conditions ran on the same seeds:

| Condition | How a newborn gets its soul |
| --- | --- |
| `no_soul` | DigiSoup as it was: no souls, plain random walk |
| `blank` | Souls on, but everyone starts blank |
| `parent` | Inherits its parent's soul |
| `tendency_only` | Inherits its parent's caution only |
| `reincarnated` | Gets the soul of one recently dead critter |
| `reincarnated_many` | Gets a blend of 5 recently dead souls |
| `other_world` | Gets a dead soul from a different world |

Held-out seeds 1000-1039 (40 seeds, 3000 ticks each). Rates are the share of
critter-time spent in a place:

```
condition                    pop A        toxic% A        energy A       sharing A     old spot% B     old spot% C predated/100t A  starved/100t A
no_soul                        600           0.93%             302             96%           1.37%           2.22%             1.1             0.5
blank                          600           0.12%             311             97%           0.66%           1.54%             0.2             0.1
parent                         600           0.13%             308             97%           0.71%           1.28%             0.2             0.0
tendency_only                  600           0.10%             310             97%           0.67%           1.46%             0.3             0.0
reincarnated                   600           0.11%             309             97%           0.86%           1.69%             0.2             0.0
reincarnated_many              600           0.09%             309             97%           0.28%           0.44%             0.1             0.0
other_world                    600           0.12%             309             97%           1.05%           2.24%             0.1             0.0
```

Phase A is ticks 500-1499 (before the change), B is 1500-1999 and C is 2000-2999.

**Only 1 of the 7 predictions held, on both the explore and held-out seeds**, and that one
(P6) passed only because there was no avoidance to fade. Inherited souls did not cut time
in the toxic zone, left critters slightly *worse* fed, and did not change the mix of
behaviour types.

**All 9 observations from the explore run held on the held-out seeds:**

```
  O1 parent - blank, fear of toxic zone in memory, phase A: -0.0423 +/-0.0123 -> HELD
  O2 reincarnated - blank, fear of toxic zone in memory, phase A: -0.1658 +/-0.0500 -> HELD
  O3 reincarnated - parent, fear of toxic zone in memory, phase A: -0.1234 +/-0.0488 -> HELD
  O4 parent - blank, mean energy, phase A: -2.6282 +/-0.6247 -> HELD
  O5 other_world - blank, mean energy, phase A: -1.4644 +/-0.3047 -> HELD
  O6 parent - blank, fear of old spot in memory, phase C: -0.0197 +/-0.0062 -> HELD
  O7 reincarnated_many - blank, old-spot rate, phase C: -0.0110 +/-0.0047 -> HELD
  O8 blank - no_soul, toxic rate, phase A: -0.0081 +/-0.0032 -> HELD
  O9 blank - no_soul, predation deaths, phase A: -0.9100 +/-0.2940 -> HELD
```

Put simply: **in the full sim, having a soul matters a lot, but inheriting one doesn't.**
Learning within one life cut time in the toxic zone by 87%, nearly ended predation and
starvation, and left critters better fed. Inherited souls carried fear and caution down
the line, clearly and measurably, yet changed almost nothing the critters did. The
exceptions: inherited memories cost a little energy, and the blend of many dead souls kept
critters off the old spot long after it became safe.

One pattern appeared only in the held-out data: critters with souls from another world
spent *more* time on the old spot than blank ones. It wasn't tested in advance, so it needs
its own test before it counts.

### Watching it

`soul_viewer.py` runs any condition live, or two side by side on the same seed. Click a
critter to see its soul as a 5x5 map of the world. In the side-by-side view of `blank` and
`parent` just after the change, the `parent` world's average soul still marks the old
toxic spot red, even though it is now food.

## v5: a harsh world, many souls, and stardust

v4 showed that DigiSoup is too generous for inherited souls to matter: sharing creates
energy, the population sits at the cap and nobody goes short. v5 makes the world hard and
varied, and asks two new questions: what if a newborn's soul is blended from tens or a
hundred sources, and what does a soul made of stars add? (The question behind that: we are
made of stardust, so what would a star's "soul" contribute?)

**Harsher** (DigiSoup's rules, changed by subclassing; `src/` is untouched):
- Living costs 10 times more, except in cold zones, which stay free.
- Sharing conserves energy: the giver loses what the receiver gains.
- A newborn starts with DigiSoup's 150 energy, but the parent pays all of it.

**More varied:** two toxic zones (3 energy per tick), and a **blight zone**, a food zone that
turns deadly (8 per tick) for 25 ticks in every 250. The blight is rare: a critter lives
through it only a few times. At tick 1500 one toxic zone turns fertile (the old spot) and a
new one appears.

**A star soul** is a pattern no living thing learned: where energy is born in some other
world (+1 for that world's food zones, 0 elsewhere), with no caution, because a star never
felt pain. Each run has a galaxy of 1000 of them.

| Condition | How a newborn gets its soul |
| --- | --- |
| `no_soul` | No souls, DigiSoup's random walk |
| `blank` | Souls on, everyone starts blank |
| `parent` | Its parent's soul |
| `dead_1`, `dead_10`, `dead_100` | A blend of 1, 10 or 100 recently dead local souls |
| `strangers_100` | 10 local dead souls + 90 dead souls from critters of a different world |
| `stardust_100` | 10 local dead souls + 90 star souls |
| `stars_100` | 100 star souls: nothing that ever lived |

Held-out seeds 1000-1059 (60 seeds, 3000 ticks each), phase A (before the change) unless
marked C (late after it):

```
condition               pop A      energy A       cold% A        hot% A      toxic% A blight hit% A   old spot% C     caution A    eaten/100t  starved/100t   danger/100t      age/100t
no_soul                  83.7           167         20.5%          9.5%         0.57%         3.90%         7.41%             -           9.1           0.7           1.1           7.2
blank                    75.2           169         36.3%          8.3%         0.30%         3.53%         7.10%         0.045           7.5           0.5           0.2           7.9
parent                   79.3           171         46.9%          8.8%         0.25%         2.38%         4.49%         0.085           6.3           0.4           0.2           8.4
dead_1                   77.2           169         40.5%          8.6%         0.31%         3.21%         6.30%         0.162           7.1           0.4           0.3           8.0
dead_10                  85.6           172         63.2%          7.0%         0.20%         1.76%         2.36%         0.142           4.2           0.3           0.2           9.7
dead_100                 84.7           174         64.8%          7.0%         0.20%         1.34%         2.22%         0.140           3.9           0.2           0.1          10.0
strangers_100            86.5           173         60.4%          9.1%         0.43%         1.85%         3.43%         0.120           4.9           0.2           0.3           9.8
stardust_100             84.4           166         32.8%         20.1%         0.94%         3.78%         5.91%         0.093          10.1           0.3           0.7           7.9
stars_100                82.8           166         31.5%         19.7%         1.02%         3.84%         6.72%         0.091           9.8           0.4           0.7           7.7
```

**8 of 8 predictions passed on the held-out seeds, and all 10 observations from the explore
run held:**

```
  P1 parent - blank, population, phase A: +4.1527 +/-3.8791 -> PASS
  P2 dead_100 - dead_1, population, phase A: +7.5132 +/-4.5392 -> PASS
  P3 dead_100 - blank, blight-hit rate, phase A: -0.0219 +/-0.0063 -> PASS
  P4 dead_100 - blank, old-spot rate, phase C: -0.0488 +/-0.0124 -> PASS
  P5 stardust_100 - dead_10, caution, phase A: -0.0498 +/-0.0119 -> PASS
  P6 stardust_100 - dead_10, toxic rate, phase A: +0.0075 +/-0.0008 -> PASS
  P7 strangers_100 - stardust_100, caution, phase A: +0.0279 +/-0.0076 -> PASS
  P8 stars_100 - blank, toxic rate, phase A: +0.0072 +/-0.0007 -> PASS
```

- **In a hard world, inheritance pays.** Unlike v4, inherited souls raised the population:
  a parent's soul by about 4 critters, a blend of 100 dead souls by about 9.5. More souls
  helped up to 10 (`dead_10` beat `dead_1` by 8.4), then levelled off (`dead_100` against
  `dead_10`: -0.8 +/- 3.7, not clear).
- **A big blend carries a danger one life rarely meets.** With 100 dead souls, critters spent
  62% less time in the blight zone while it struck, and 69% less on the old toxic spot long
  after it became food.
- **Strangers carry pain but the wrong map.** Souls from critters of another world brought
  caution and the habit of resting in the cold, but sent critters into this world's toxic
  zones twice as often as local souls did.

### What a star's soul adds

A star soul carries one thing: *energy is born out there, go and find it*. It carries no
pain and no map of this world's dangers. In the sim that made critters:

- **Bolder:** 3.4 times the time in toxic zones (1.02% against 0.30% for blank) and 2.4 times
  the time in hot zones.
- **More exposed:** more deaths from danger (0.7 against 0.2 per 100 ticks) and from being
  eaten (9.8 against 7.5).
- **Taught caution by the world:** star souls start with none, but their critters got hurt
  into twice blank's caution (0.091 against 0.045). That is still well below the caution
  inherited from local dead souls (0.14).
- **Faster living, and just as many:** they bred more (0.198 births per critter per 100
  ticks, against 0.154 for `dead_100`) and died more. The population ended up 7.6 above
  blank, about level with the local blends.

**A little stardust drowns the local voice.** `stardust_100` is 10 local souls and 90 star
souls, and it behaved almost exactly like pure stars (toxic 0.94% against 1.02%), not like
the 10 local souls alone (`dead_10`, 0.20%). Ninety souls that know nothing of this world
outvote ten that do.

So the two kinds of soul produced two ways of living. Souls of the local dead make a
**slow, safe** lineage: rest where living is free, breed less, die less, live longer. Star
souls make a **fast, bold** one: roam, take risks, breed more, die more. Both did better
than starting blank.

### Watching it

`soul_viewer.py --sim v5` runs the harsh world. The blight zone has an orange dashed outline
while calm and flashes red when it strikes. Try `--compare dead_10 stardust_100`: the
local blend's average soul is mostly red, brightest over the toxic zones, while the
stardust soul is green almost everywhere.

## Unexpected behaviour, and the logs that showed it

### 1. A soul with the wrong content still helps (v1, v2)

A scrambled soul, with a real parent's values shuffled across zones, still cut time in
the toxic area by 18% and raised survival by almost 4 points:

```
scrambled     3.59 (-0.80 +/-0.14)*   60.8 (+3.8 +/-1.3)*     34.5 (+2.7 +/-1.0)*
```

v2 found the same with souls raised in a different world: early toxic exposure fell from
1.65 to about 1.1. Part of what any soul gives is general, such as caution and a habit of
steering, rather than knowledge of particular places. That is why the content controls
matter. Without them, the full head start would have looked like inherited knowledge.

### 2. A tendency without memories did nothing, until it had its own reflex (v1, v3)

In v1, inheriting only caution made no difference:

```
Tendency without memory: tendency_only vs blank, toxic ticks: -0.09 +/-0.13 (not clear of zero)
```

That was partly by design, since caution only worked by leaning harder on memory. v3 gave
caution its own flinch reflex, and inherited caution then shortened each visit to the
toxic area: 2.15 ticks against 2.25 (-0.11 +/- 0.02 on the held-out seeds). Knowing *where*
danger is beats knowing *how to flinch*.

### 3. Longer lives dilute the head start but deepen the old fear (v1 length sweep)

As the newborns' lives grow from 50 to 800 ticks, the blend's cut in toxic time shrinks
from 61% to 43%, but its avoidance of the now-safe old spot grows sixfold:

```
parent   300 test   50 | ... old-spot many-vs-scr  -2.95+/-0.36
parent   300 test  800 | ... old-spot many-vs-scr -18.51+/-2.41
```

Newborns soon learn the danger for themselves, so the head start fades. Nothing ever
corrects the fear of a place that has become safe, though, so that keeps building up.

### 4. In a stable world, inherited knowledge grows instead of fading (v2, v3)

The prediction was that knowledge would hold steady across lives. With no forgetting it
grew instead: the blended pool's memory of the danger was 1.53 +/- 0.06 stronger by
generation 5 (v2). In v3, the single-soul lineage's fear of the toxic area went from
-1.95 to -3.33 between generations 1 and 5. Each life added to what it inherited. At a
forgetting rate of 0.003, the blended pool's build-up stopped (+0.07 +/- 0.03).

### 5. The v2 claim that blended souls hold old fear was partly an artefact (v3)

v2 measured fear as a soul's raw memory of a spot, which made any well-travelled soul
look scared of everywhere. v3's fair measure compares a spot with the soul's other zones.
Under it, blended souls held no fear of the old spot at all, and two predictions failed:

```
P4 many fear at gen 11, forget 0.003 - 0 = -0.08 +/- 0.04   Fail
P8 many - blank, fear of old spot at gen 11 = -0.03 +/- 0.04   Fail
```

Yet they still avoided the spot. With no forgetting, blended critters spent 18.9 ticks on
it against 25.8 for blank ones. The avoidance is real, but it isn't stored as fear: the
blend averages out any one soul's fear and keeps a general lean away. With light
forgetting they swung the other way and favoured the spot (+3.6 +/- 0.4 ticks), because
recent lives had learned it was good food.

### 6. The most experienced soul clings to fear longest (v2, v3)

When each newborn took the most experienced of five souls (`richest`), the fear of the old
spot barely faded over six lives after the world changed (-4.81 at generation 5, -4.05 at
generation 11). Its survival after the change trailed the blend's, 58% against 64%. In v3,
richest-soul critters spent 64% less time on the now-safe spot than blank ones with no
forgetting, and still clearly less with light forgetting (-6.2 +/- 0.6 ticks). Light
forgetting raised their survival after the change from 57.5% to 63.6%.

### 7. The first v4 soul learned to hate crowds (smoke test, now fixed)

The first version of v4 learned from each critter's raw energy change. On the smoke-test
seed, critters with souls went into the toxic zone twice as often as soulless ones, and
their "fear" of it came out positive:

```
no_soul   t  600 pop  600.3 toxic 0.012 ... energy  294.1 ... share 0.91
parent    t  600 pop  600.4 toxic 0.022 ... energy  301.8 ... share 0.97 fear 0.9159504781008814
```

In DigiSoup, neighbours share energy that can push a critter past the 300 cap, and `eat()`
clips it back. So a critter in a crowded food zone saw its energy *drop* every tick and
learned the crowd as pain, while the empty toxic zone only cost 2 a tick. The souls had
learned to avoid each other. Learning only from zone cost, toxic damage and food fixed it:

```
parent    t  600 pop  600.3 toxic 0.001 ... energy  307.7 ... share 0.96 fear -0.04847179932916852
```

### 8. DigiSoup is a utopia: sharing creates energy

In `src/critter.py`, a critter above 200 energy shares with every neighbour in range. A
giver passes 10 energy at a cost of 1, and other types pass 5 for 0.5, so every share makes
energy from nothing. The smoke test showed the result within a few hundred ticks:

```
no_soul   t  100 pop  339.1 ... energy  183.7 ... pred   81 starv    1 ... share 0.23
no_soul   t  600 pop  600.3 ... energy  294.1 ... pred    6 starv    0 ... share 0.91
no_soul   t 1100 pop  600.4 ... energy  302.6 ... pred    0 starv    1 ... share 0.97
```

After the opening scramble, the population sits at the 600 cap, energy sits near 300, about
97% of critters are sharing types, and almost everyone dies of old age (about 84 deaths per
100 ticks, against about 1 eaten and 0.5 starved). The main README says cooperation
"emerges without being incentivised". In this code it is strongly incentivised, which may be
worth a look.

### 9. The soul was inherited, but behaviour didn't change (v4)

Children of `parent` and `reincarnated` clearly carried more fear of the toxic zone (O1, O2)
and more caution than blank critters. Yet they spent no less time there:

```
  P1 parent - blank, toxic rate, phase A: +0.0001 +/-0.0003 -> FAIL
  O8 blank - no_soul, toxic rate, phase A: -0.0081 +/-0.0032 -> HELD
```

It's a floor effect. A blank critter learns the toxic zone after one or two painful ticks,
which already cuts toxic time from 0.93% to 0.12%, so an inherited warning has almost
nothing left to improve. The knowledge is passed on but never needed.

### 10. Having a soul helps, but inheriting memories costs energy (v4)

Critters that learn in their own lives are better fed than soulless ones (+8.4 +/- 0.8
energy). Every way of inheriting *memories* then costs some of that back, even memories of
a different world:

```
  O4 parent - blank, mean energy, phase A: -2.6282 +/-0.6247 -> HELD
  O5 other_world - blank, mean energy, phase A: -1.4644 +/-0.3047 -> HELD
```

`reincarnated` (-1.87 +/- 0.65) and `reincarnated_many` (-1.10 +/- 0.83) cost energy too.
Inheriting only caution cost nothing (-0.04 +/- 0.36), so the cost comes with steering by
someone else's map. Why it costs isn't settled. One hint: sharing types were slightly rarer
in `parent` worlds (-0.2 points, clear), and in this sim sharing is where most energy comes
from.

### 11. Souls of the dead carry more fear than parents' souls (v4)

```
  O3 reincarnated - parent, fear of toxic zone in memory, phase A: -0.1234 +/-0.0488 -> HELD
```

Nearly every death in this sim is from old age, so the pool of the dead is full of souls
that lived whole lives. A parent passes its soul on mid-life. It's the same pattern as v2's
`richest` condition: the most experienced souls carry the most fear.

### 12. The blend keeps critters off the old spot long after it's safe (v4)

Between 500 and 1500 ticks after the change, critters with blended souls of the dead spent
71% less time on the old toxic spot than blank critters:

```
  O7 reincarnated_many - blank, old-spot rate, phase C: -0.0110 +/-0.0047 -> HELD
```

`parent` lineages still held fear of the old spot in memory (O6), but it didn't keep them
away. As in v3 (surprise 5), the blend is what turns inherited fear into behaviour.

### 13. Having a soul at all nearly ended predation (v4)

```
  O9 blank - no_soul, predation deaths, phase A: -0.9100 +/-0.2940 -> HELD
```

Deaths by predation fell from about 1.1 to 0.2 per 100 ticks, and starvation from 0.5 to
0.05. The likely reason is that steering toward remembered food keeps critters above 100
energy, the line below which a DigiSoup critter eats its neighbours.

### 14. A hint from watching one world that didn't hold (v4)

On the smoke-test seed, the viewer showed `parent` critters wandering into the *new* toxic
zone far more than blank ones just after the change (0.33% against 0.04%). It looked like
inherited trust outliving safety. Over the 40 held-out seeds there was no difference
(-0.0013 +/- 0.0028). One world at one moment is noise, which is why the experiments run
dozens of seeds.

### 15. The first harsh world was a cannibal loop (v5 viability check, now fixed)

The first v5 birth rule gave a newborn 60 energy. Every DigiSoup critter below 100 energy
eats whoever it meets, and paying for the child dropped the parent below 100 too, so parents
ate their children on the next tick. Births and deaths by being eaten cancelled out, and
uneaten food piled up:

```
no_soul:
  t  100 pop   45.0 energy   80.0 food   415 births 128 eaten 135 starved   0 danger   2 age   0
  t 1000 pop    7.4 energy  126.1 food  1648 births  10 eaten  11 starved   0 danger   1 age   0
  t 2800 pop    3.0 energy  259.1 food  3674 births   5 eaten   5 starved   0 danger   0 age   0
```

Newborns now start at 150, and a parent must keep at least 100 after paying. The fix was
decided from `no_soul` and `blank` only, before any soul condition was looked at.

### 16. Souls learn to rest in the cold, and inheritance turns it up (v5)

In v5, cold zones are the only place where living costs nothing. Every soul learns that,
and each way of inheriting makes the lineage colder:

```
  O1 blank - no_soul, cold-zone share, phase A: +0.1573 +/-0.0172 -> holds
  O2 dead_100 - blank, cold-zone share, phase A: +0.2848 +/-0.0216 -> holds
  O4 dead_100 - blank, predation deaths, phase A: -3.6233 +/-0.5725 -> holds
```

Time in the cold went from 20% (`no_soul`) to 36% (`blank`), 47% (`parent`) and 65%
(`dead_100`). Resting there, critters were eaten about half as often and lived longer, but
bred more slowly, partly because DigiSoup's cold zones permanently lower a critter's
breeding chance. Nobody designed this strategy; the souls found it and passed it on. It is
not unlike the tardigrade freeze in Matt's organism: retreat to where staying alive is cheap.

### 17. Learning from scratch costs critters; inheriting pays it back (v5)

```
  O3 blank - no_soul, population, phase A: -8.4973 +/-4.5182 -> holds
  dead_100 - blank, population, phase A: +9.5399 +/-4.3020
```

Blank souls had fewer critters than no souls at all, the reverse of v4, where a soul only
helped. Why isn't settled: blank critters spent less time on fertile ground (52% against
67% on explore seeds 0-15) and bred less. Inherited souls more than made up the loss.

### 18. The blend avoids the blight zone even when it is safe (v5)

P3 passed: the 100-soul blend spent less time in the blight zone while it struck. But it
cut its time there by the same amount while the zone was calm and full of food:

```
  P3 dead_100 - blank, blight-hit rate, phase A: -0.0219 +/-0.0063 -> PASS
  O5 dead_100 - blank, blight calm-time rate, phase A: -0.0208 +/-0.0056 -> holds
```

The souls don't know *when* the blight is dangerous, only *where*. They avoid the place,
at all times. That is a superstition in the plain sense: a rule learned from rare bad
events that is followed even when it costs something.

### 19. Star souls get taught caution by the world (v5)

Star souls carry zero caution, yet:

```
  O6 stars_100 - blank, caution, phase A: +0.0456 +/-0.0064 -> holds
  O7 stars_100 - blank, danger deaths, phase A: +0.4633 +/-0.0791 -> holds
  O9 stars_100 - blank, population, phase A: +7.5811 +/-3.4192 -> holds
```

Their critters wandered into toxic zones, got hurt and ended up twice as cautious as blank
critters, and more of them died of danger. Even so, they had more critters than blank,
because they bred faster. Fearless souls didn't make a doomed lineage, just a fast-living one.

### 20. Ten local souls can't outvote ninety stars (v5)

```
  P6 stardust_100 - dead_10, toxic rate, phase A: +0.0075 +/-0.0008 -> PASS
```

`stardust_100` carries the same 10 local souls as `dead_10`, plus 90 stars, and spent nearly
five times as long in toxic zones. The stars' general pull toward "energy is out there"
swamped the local knowledge of where the danger is.

### 21. Two predictions failed on explore and passed on held-out (v5)

P1 (parent beats blank on population) and P2 (100 souls beat 1) were not clear on the 30
explore seeds but passed on the 60 held-out seeds, in the same direction both times.
Population swings a lot from seed to seed, so it needs more seeds than the other measures.
They are the weakest results in v5.

## What it adds up to

- **In a hard, simple world, inherited souls work** (v1 to v3). They give newborns a real
  head start, a blend of several souls works best, and a little forgetting gives the best
  balance between keeping lessons and letting old ones go.
- **Fear can outlive danger in behaviour more than in memory.** Blended souls steer
  critters away from a place that has become safe without holding much fear of it, and the
  most experienced souls hold on to fear the longest.
- **In DigiSoup as it is, one life is enough.** Learning within a life cuts danger, ends
  most predation and feeds critters better. Inherited souls carry fear and caution down the
  line, measurably, but in this generous world they change almost nothing and cost a little.
- **When life is hard, inherited souls matter again** (v5). They raise the population,
  carry knowledge of a danger one life rarely meets, and pass on a strategy nobody designed:
  rest where living is free. Blending 10 souls helps more than 1; 100 adds nothing more.
- **What a soul carries depends on where it came from.** Souls of the local dead carry pain
  and a map, and make slow, safe lineages. Souls from another world's critters carry pain
  but the wrong map. Star souls carry no pain and no map, only a pull toward energy, and
  make fast, bold lineages that hold their own. A small local share is drowned out by a
  large foreign one.
- Within these models, an inherited soul matters when one life isn't enough to learn what
  it needs, and what it adds is shaped by what the soul is made of.
- **Next:** see the guide.

This models an idea. It is not evidence about real souls.

## Files

| File | What it is |
| --- | --- |
| `soul_inheritance.py`, `soul_length_sweep.py` | v1 and its run-length sweep |
| `soul_generations.py` | v2 |
| `soul_forgetting.py` | v3 |
| `soul_fullsim.py` | v4 |
| `soul_harsh.py` | v5 |
| `soul_viewer.py` | Live pygame viewer for v4, or v5 with `--sim v5` |
| `PREDICTIONS.md`, `PREDICTIONS_v3.md`, `PREDICTIONS_v4.md`, `PREDICTIONS_v5.md` | Predictions for v2 to v5, written before each was run, with change logs and results |
| `results/` | Per-seed CSVs from every recorded run |
| `HOME_PC_GUIDE.md` | How to set up, check, run and extend all of this |
