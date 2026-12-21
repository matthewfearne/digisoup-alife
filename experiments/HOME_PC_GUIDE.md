# Guide for Claude on the home PC: reproduce and run the soul experiments

This is for a Claude instance picking up the soul experiments on another machine. It
says how to get set up, how to check your numbers match the ones already recorded,
how to run everything including the live viewer, and the rules the experiments follow.
What the experiments found is in [README.md](README.md) in this folder.

## 1. What is here

All the work is on the `soul-experiment` branch, in `experiments/`. Nothing in `src/`
(Matt's DigiSoup sim) has been changed: v4 extends the sim by subclassing `Critter`.

| File | What it is |
| --- | --- |
| `README.md` | The write-up: every version, its results, and the surprises with the logs that showed them |
| `soul_inheritance.py` | v1: one generation of parents passes souls to untrained critters, in a small 8x8 world |
| `soul_length_sweep.py` | v1 rerun at different life lengths |
| `soul_generations.py` | v2: a chain of 12 reincarnated generations |
| `soul_forgetting.py` | v3: v2 plus forgetting, a fairer fear measure and a flinch reflex |
| `soul_fullsim.py` | v4: the soul inside the full DigiSoup sim (`src/critter.py`) |
| `soul_harsh.py` | v5: a harsh, varied version of the full sim, souls blended from up to 100 sources, and star souls |
| `soul_viewer.py` | pygame viewer that runs v4, or v5 with `--sim v5`, live |
| `PREDICTIONS.md`, `PREDICTIONS_v3.md`, `PREDICTIONS_v4.md`, `PREDICTIONS_v5.md` | Predictions for v2 to v5, written before each was run, with change logs and results |
| `results/` | Per-seed CSVs from every recorded explore and confirm run |

## 2. Setup

```powershell
git clone https://github.com/matthewfearne/digisoup-alife.git
cd digisoup-alife
git checkout soul-experiment
```

If the repo is already cloned, run `git fetch` then `git checkout soul-experiment` and
`git pull` instead.

- Python 3.12 was used. v1 to v4 need only the standard library.
- The viewer needs pygame: `python -m pip install pygame` (2.6.1 was used).
- Run every command from the repo root.

## 3. Check your numbers match

Every run is seeded, so the same command should print the same numbers. Start with v1,
which is quick:

```powershell
python experiments\soul_inheritance.py
```

The KEY COMPARISONS block at the end should include exactly:

```
  Does the actual pattern matter? single vs scrambled, toxic ticks: -0.87 +/-0.12 (clear)
  Inherited fear of a now-safe spot: many vs scrambled, old-spot ticks: -9.07 +/-0.67 (clear)
```

Then check the recorded results for the others:

- v2 and v3: the confirm tables at the bottom of `PREDICTIONS.md` and `PREDICTIONS_v3.md`.
- v4 and v5: the explore and confirm results in `PREDICTIONS_v4.md`, `PREDICTIONS_v5.md`
  and `README.md`. v5 is quick enough to check in full: `python experiments\soul_harsh.py`
  should print, among the predictions,

  ```
    P3 dead_100 - blank, blight-hit rate, phase A: -0.0164 +/-0.0085 -> PASS
    P8 stars_100 - blank, toxic rate, phase A: +0.0072 +/-0.0013 -> PASS
  ```

v3 and v4 spread seeds over all CPU cores, but each seed seeds its own random stream,
so the core count changes only the run time and the order of rows in the CSV.

If a number differs, check the Python version first. `random` is stable across recent
versions, but a different major version could differ. Do not "fix" a mismatch by
changing parameters.

## 4. Running each version

Times were measured on a 16-thread laptop.

| Version | Command | Time |
| --- | --- | --- |
| v1 | `python experiments\soul_inheritance.py` | about 20 s (100 seeds) |
| v1 length sweep | `python experiments\soul_length_sweep.py` | a few minutes |
| v2 explore | `python experiments\soul_generations.py` | about 75 s |
| v2 confirm | `python experiments\soul_generations.py --confirm` | about 150 s |
| v3 explore | `python experiments\soul_forgetting.py` | about 80 s |
| v3 confirm | `python experiments\soul_forgetting.py --confirm` | about 3 min |
| v4 explore | `python experiments\soul_fullsim.py` | about 40 min (20 seeds) |
| v4 confirm | `python experiments\soul_fullsim.py --confirm` | about 70 min (40 seeds) |
| v5 explore | `python experiments\soul_harsh.py` | about 6 min (30 seeds) |
| v5 confirm | `python experiments\soul_harsh.py --confirm` | about 11 min (60 seeds) |

Useful options:

- `--seeds N` uses only the first N seeds of the chosen set, for a quick look.
- `--workers N` (v3 to v5) sets how many cores to use.
- `--out DIR` changes where the per-seed CSV goes; the default is `experiments/results/`.
- `--seed-list 9999` (v4, v5) runs only the given seeds, for smoke tests.
- `--conditions no_soul,blank` (v5) runs only some conditions; the predictions are then
  not scored. This is how the v5 viability check was run.

v4 is slow because DigiSoup's `interact()` checks every pair of nearby critters, and the
population sits at the 600 cap. Run it in the background. Each seed runs 8 worlds: the 7
conditions plus a donor world for `other_world`.

v5 is much faster, because the harsh world holds about 50-110 critters instead of 600.
Each seed runs 10 worlds: the 9 conditions plus a blank donor world for `strangers_100`.

## 5. The viewer

```powershell
python experiments\soul_viewer.py
python experiments\soul_viewer.py --condition blank --seed 3
python experiments\soul_viewer.py --compare blank parent
python experiments\soul_viewer.py --compare blank reincarnated_many --jump 1400 --mode "old fear"
python experiments\soul_viewer.py --sim v5 --compare dead_10 stardust_100
python experiments\soul_viewer.py --sim v5 --condition stars_100 --mode fear
```

`--sim v5` runs the harsh world and accepts v5's conditions (`dead_1`, `dead_100`,
`strangers_100`, `stardust_100`, `stars_100` and so on).

| Key | Does |
| --- | --- |
| Space | Pause or resume |
| Up / Down | Faster or slower |
| M | Colour critters by type, caution, fear, fear of the old spot, or energy |
| J | Jump ahead 250 ticks |
| R / N | Restart this seed / go to the next seed |
| C | Next condition (single view only) |
| Click | Select a critter and see its soul as a 5x5 map |
| Esc | Quit |

What you are looking at:

- The map is DigiSoup's 5x5 zones: green fertile, red-brown hot, blue cold, purple toxic.
  Light dots are food.
- At tick 1500 the world changes: the toxic zone moves, and the old spot (yellow dashed
  outline) becomes fertile.
- "Average soul" is the mean memory of every living critter, one cell per zone, red for
  bad and green for good. Each heatmap is scaled to its own strongest memory.
- Each world keeps its own random stream, so a seed in the viewer plays out exactly as
  it did in the experiment. This was checked: the viewer's per-window results equal
  `World`'s for the same seed and condition.
- `other_world` first raises a donor world for 3000 ticks, which takes about a minute.
- In v5 there are two toxic zones (purple), and the blight zone (olive). The blight zone has
  an orange dashed outline while calm, and a red outline marked BLIGHT! for the 25 ticks
  in every 250 when it is deadly. `strangers_100` raises a donor world first, as
  `other_world` does.

To test the viewer without a screen, set `SDL_VIDEODRIVER=dummy` and use
`--frames N --screenshot out.png`.

## 6. The rules for new versions

These are what make the results worth trusting. Keep them for v5 and later.

1. **Write the predictions first.** Create `PREDICTIONS_vN.md` before the new script has
   produced any result. Give each prediction an ID, a direction, and the exact check.
2. **Smoke-test only on seed 9999.** It is outside both seed sets. Use it to check the
   code runs and to time it, not to tune anything.
3. **Explore, then log.** Run the explore seeds. Any change made after seeing them,
   including new report sections, goes in the "Changes after the explore run" section
   before the confirm run.
4. **Confirm once.** Run the held-out seeds with `--confirm` exactly once, and record the
   result whatever it is, failures included.
5. **Pair by seed.** Every condition in a seed shares the same world and starting state.
   Compare conditions by per-seed differences, with 95% confidence intervals
   (1.96 x sd / sqrt(n)). "Clear" means the interval excludes zero.
6. **Keep a control that separates content from structure.** `scrambled` in v1 and
   `other_world` in v2 to v4 showed that part of the benefit of any soul is just not
   starting blank.
7. **Leave `src/` alone.** Extend the sim by subclassing, as `soul_fullsim.py` does, so
   DigiSoup itself stays as Matt wrote it.

## 7. Gotchas already hit

- **Learning signal in the full sim.** Neighbours share energy past the 300 cap and
  `eat()` clips it back, so a raw before-and-after energy change counts crowding as pain.
  v4 learns only from zone cost, toxic damage and food. Keep that if you change v4.
- **Sharing creates energy in DigiSoup.** A giver passes 10 energy for a cost of 1. The
  population saturates at 600 and near 300 energy within about 500 ticks, so nothing
  starves and nothing is eaten. Inheritance has little room to matter there.
- **Cold zones overwrite `repro_chance` permanently**, and children inherit the
  overwritten value. That is in `src/critter.py`, left as it is.
- **The global random module.** The original `Critter` uses `random` directly. v4 reseeds
  it per world, and the viewer saves and restores the state per world. Two worlds stepped
  in turn without that would share one stream and stop matching the experiment.
- **Windows console.** Print `+/-`, not the plus-minus sign, which can come out garbled.
- **Multiprocessing on Windows** needs the `if __name__ == "__main__":` guard, which the
  scripts have.
- **The cannibal loop (v5).** Any DigiSoup critter below 100 energy eats whoever it meets.
  If a newborn starts below 100, or paying for it drops the parent below 100, the parent
  eats its own child on the next tick, and births and predation deaths cancel out. v5's
  first birth rule did exactly that. Newborns start at 150 and the parent must keep at
  least 100 after paying.
- **The v5 pain threshold is -2, not -1.** With ten-times upkeep, a tick in a hot zone can
  cost up to 1.5 energy, so v4's threshold would count the heat as pain. At -2 only toxic
  (3 per tick) and blight (8 per tick) damage count.

## 8. Where to go next

v5 did the two things v4 pointed to: a harsher world with conserving sharing, and a rare
danger (the blight). From the v5 results (see the README):

- **Teach the blight's timing, not just its place.** v5 souls avoid the blight zone even
  when it is calm. A soul that also remembers *when* (for example, memory per zone per phase
  of the blight cycle) could test whether inherited knowledge can be precise rather than
  superstitious.
- **Why blank souls cost critters.** Learning from scratch lowered the population against
  no souls at all. Recording births, time on fertile ground and `repro_chance` per condition
  would pin down why.
- **Cold zones are a refuge in v5.** Lineages pile into them because living there is free.
  Giving cold zones a small cost would show how much of v5's inheritance effect rides on
  that one strategy.
- **Mixes of stars and local souls.** 90 stars drowned 10 local souls. Sweeping the share
  (for example 10, 30, 50, 70 and 90 local souls out of 100) would find where local
  knowledge takes over.
- **Ask Matt before anything that changes `src/` or merges into `main`.**
