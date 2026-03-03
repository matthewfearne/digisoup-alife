# DigiSoup ALife

An entropy-driven artificial life simulation where critter populations self-organise into behavioural types through energy dynamics, spatial interactions, and environmental pressure. No behaviours are hardcoded — all differentiation emerges from interaction history.

**Author:** Matt (FQCI) — Independent AI Researcher & Complexity Scientist

## What This Is

A 2D grid world (2000x2000) populated with critters that eat, move, reproduce, share energy, and predate on each other. Environmental zones (hot, cold, fertile) create spatial pressure. Periodic storms cull populations. From these simple rules, 12 distinct behavioural types emerge:

| Type | How It Emerges |
|------|---------------|
| proto | Default — insufficient history for classification |
| scavenger | High eat ratio, low interaction |
| pred-like | High eat ratio across contexts |
| giver | High sharing, high energy |
| taker | High sharing, lower energy |
| balancer | High sharing, moderate energy |
| defender | High sharing, high interaction density |
| explorer | High movement, low energy |
| hoarder | High energy, low eating and sharing |
| parasite | Moderate eating, negligible sharing, high energy |
| nomad | High movement, few neighbours |
| socialite | High interaction count |

## Key Results

From sample runs (1000 UDs, 50 starting critters):

- **8 of 12 types** emerge within 130 UDs
- Population hits carrying capacity (~600) then self-regulates
- Givers and defenders dominate (34% and 26%) — cooperation emerges without being incentivised
- Nomads and socialites form stable minorities (~7% each)

## Project Structure

```
digisoup-alife/
  main.py                    # Entry point — loads config, runs simulation
  src/
    critter.py               # Agent class — genome, movement, interaction, reproduction
    simulation.py            # Base simulation loop (100K UD capacity)
    sim_master.py            # Combined sim with weather, gravity, physics, biomes
    sim_weather.py           # Weather variant
    sim_gravity.py           # Gravity variant
    sim_physics.py           # Physics-based movement variant
    sim_biomes.py            # Biome variant
    visualiser.py            # Pygame real-time visualisation
    logger.py                # Logging setup and summary functions
    metrics_logger.py        # CSV metrics export
    utils.py                 # Config loading utilities
  tests/
    test_critter.py          # 6 unit tests for Critter behaviour
  data/
    sample_runs/             # Example run summaries and metrics CSV
  docs/
    EXPERIMENT_GUIDE.md      # Metrics documentation and success criteria
```

## Quick Start

```bash
# Clone and setup
git clone https://github.com/matthewfearne/digisoup-alife.git
cd digisoup-alife
python3 -m venv venv
source venv/bin/activate
pip install pytest

# Run tests
python3 -m pytest tests/ -v

# Run simulation (requires pygame for visualisation)
pip install pygame
python3 -m src.simulation
```

## Simulation Variants

The `sim_master.py` integrates all variants into a single runner:

- **Weather** — temperature zones shift over time, affecting energy costs
- **Gravity** — directional force biases movement patterns
- **Physics** — velocity-based movement replacing random walk
- **Biomes** — spatially distinct environments with different resource profiles

## How It Works

Each update cycle (UD):

1. Grid is rebuilt for spatial queries
2. Food spawns probabilistically in fertile zones
3. Each critter: updates age, moves, eats food, interacts with neighbours, reproduces
4. Dead critters removed in a single central pass
5. Every 10 UDs: behavioural types reassigned based on last 10 actions
6. Every 100 UDs: metrics exported to CSV

Critters carry a simple genome (eat range, interaction range, reproduction chance, energy cost, wanderlust, temperature tolerance) that mutates slightly on reproduction.

## Tests

```
6 passed in 0.01s
```

Tests cover initialisation, movement, eating, reproduction, type assignment, and lifecycle.

## Related Work

- [DigiSoup (Melting Pot)](https://github.com/matthewfearne/digisoup) — DigiSoup agents in DeepMind's Melting Pot multi-agent benchmark
- [GlyphDrift](https://github.com/matthewfearne/glyphdrift) — Emergent symbolic language through entropy-driven evolution
- [Digital Forest](https://github.com/matthewfearne/digital-forest) — Bio-inspired network simulation with mycelial routing

## License

MIT
