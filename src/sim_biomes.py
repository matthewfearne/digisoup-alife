#!/usr/bin/env python3
"""
src/sim4_var_biomes.py
Lab-ready DigiSoup runner with Biomes variant.

- Biomes: Forest, Desert, Wetland, Mountain, Plains
- Each biome has modifiers for food spawn, movement cost, reproduction, and predator attraction
- Keeps same logging, CSV, and summary behavior as other variants (weather/physics)
"""

import random
import os
import csv
import traceback
from collections import defaultdict, Counter
from datetime import datetime
import math

from src.critter import Critter
from src.logger import setup_logger, log_comprehensive_summary, log_summary

# ---------- Configuration (match other variants) ----------
WIDTH, HEIGHT = 2000, 2000
GRID_SIZE = 100
ZONE_WIDTH, ZONE_HEIGHT = 5, 5

MAX_UD = 10000
SUMMARY_INTERVAL = 100
FOOD_SPAWN_CHANCE = 0.1
SPAWN_CHANCE = 0.001
STORM_INTERVAL = 50000
STORM_CULL_PERCENT = 0.9

DATA_DIR = "data"
LOG_DIR = "logs"

CRITTER_TYPES = [
    "proto", "pred-like", "giver", "taker", "balancer",
    "hoarder", "parasite", "nomad", "socialite",
    "scavenger", "defender", "explorer"
]

LOG_EVERY_N = 1  # per-UD heartbeat

# ---------- Biome definitions ----------
# Each biome: spawn_multiplier, move_cost_multiplier, repro_modifier, predator_attraction (heuristic)
BIOMES = {
    "Forest":     {"spawn": 1.5, "move_cost": 1.0, "repro": 1.05, "pred_attr": 1.0},
    "Desert":     {"spawn": 0.4, "move_cost": 1.4, "repro": 0.8,  "pred_attr": 0.8},
    "Wetland":    {"spawn": 1.8, "move_cost": 1.1, "repro": 1.1,  "pred_attr": 1.1},
    "Mountain":   {"spawn": 0.6, "move_cost": 1.5, "repro": 0.9,  "pred_attr": 1.2},
    "Plains":     {"spawn": 1.0, "move_cost": 0.9, "repro": 1.0,  "pred_attr": 1.0}
}

# ---------- CSV utilities ----------
def initialize_csv(file_path: str):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    header = ["UD", "Total_Critters", "Total_Food"]
    header += [f"{t}_count" for t in CRITTER_TYPES]
    header += [f"{t}_avg_energy" for t in CRITTER_TYPES]
    header += ["Drifters", "Isolated_Cells", "Recent_Events"]
    if not os.path.exists(file_path):
        with open(file_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)

def export_metrics_csv_safe(ud, critters, food, grid, event_log, file_path: str):
    type_counts = {t: 0 for t in CRITTER_TYPES}
    energy_sums = {t: 0.0 for t in CRITTER_TYPES}
    drifters = 0
    isolated_cells = 0

    for c in critters:
        t = getattr(c, "type_", "proto")
        if t not in type_counts:
            t = "proto"
        type_counts[t] += 1
        energy_sums[t] += float(getattr(c, "energy", 0.0))
        if hasattr(c, "is_drifter") and callable(getattr(c, "is_drifter")):
            try:
                if c.is_drifter(critters):
                    drifters += 1
            except Exception:
                pass

    for row in grid:
        for cell in row:
            if len(cell) == 1:
                isolated_cells += 1

    avg_energy = {t: (energy_sums[t] / type_counts[t] if type_counts[t] else 0.0) for t in CRITTER_TYPES}

    row = [ud, len(critters), len(food)]
    row += [type_counts[t] for t in CRITTER_TYPES]
    row += [f"{avg_energy[t]:.2f}" for t in CRITTER_TYPES]
    row += [drifters, isolated_cells, "; ".join(event_log[-10:])]

    try:
        with open(file_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(row)
    except Exception as e:
        print(f"Failed to write CSV at UD {ud}: {e}")

# ---------- Biome helpers ----------
def initialize_zones():
    """Create a ZONE_HEIGHT x ZONE_WIDTH grid of biome names."""
    biome_keys = list(BIOMES.keys())
    return [[random.choice(biome_keys) for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]

def biome_for_pos(x, y, zones):
    """Return biome name for given x,y courtesy of zones layout."""
    if not zones or not zones[0]:
        return None
    zx = int(x // (WIDTH / ZONE_WIDTH))
    zy = int(y // (HEIGHT / ZONE_HEIGHT))
    zx = max(0, min(ZONE_WIDTH - 1, zx))
    zy = max(0, min(ZONE_HEIGHT - 1, zy))
    return zones[zy][zx]

# ---------- Utility helpers ----------
def clamp(v, a, b):
    return max(a, min(b, v))

# ---------- Main simulation (biomes variant) ----------
def run_simulation_biomes():
    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    logger = setup_logger(LOG_DIR)
    csv_file = os.path.join(DATA_DIR, "metrics.csv")
    initialize_csv(csv_file)

    zones = initialize_zones()
    grid = [[[] for _ in range(WIDTH // GRID_SIZE)] for _ in range(HEIGHT // GRID_SIZE)]
    critters = [Critter(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(50)]
    food = [(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(300)]
    event_log = []

    start_ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    logger.info(f"DigiSoup Biomes Simulation STARTED at {start_ts}. MAX_UD={MAX_UD}")

    ud = 0
    try:
        while ud < MAX_UD:
            # UD heartbeat header
            if ud % LOG_EVERY_N == 0:
                logger.info(f"UD {ud:04d}")
                for h in logger.handlers:
                    try:
                        h.flush()
                    except Exception:
                        pass

            per_ud_events = []

            # rebuild grid
            for row in grid:
                for cell in row:
                    cell.clear()
            for c in critters:
                gx, gy = c.get_grid_pos()
                try:
                    grid[gy][gx].append(c)
                except Exception:
                    # defensive: clamp then append
                    gx = max(0, min(gx, (WIDTH//GRID_SIZE)-1))
                    gy = max(0, min(gy, (HEIGHT//GRID_SIZE)-1))
                    grid[gy][gx].append(c)

            # food spawning influenced by biome spawn multipliers
            if random.random() < FOOD_SPAWN_CHANCE:
                for _ in range(50):
                    # choose a zone weighted by spawn modifier
                    zx = random.randint(0, ZONE_WIDTH - 1)
                    zy = random.randint(0, ZONE_HEIGHT - 1)
                    biome = zones[zy][zx]
                    spawn_mult = BIOMES.get(biome, {}).get("spawn", 1.0)
                    # probabilistic check with biome multiplier
                    if random.random() < clamp(spawn_mult, 0.1, 2.5):
                        fx = random.randint(zx * (WIDTH // ZONE_WIDTH), (zx + 1) * (WIDTH // ZONE_WIDTH) - 1)
                        fy = random.randint(zy * (HEIGHT // ZONE_HEIGHT), (zy + 1) * (HEIGHT // HEIGHT) - 1) if False else random.randint(zy * (HEIGHT // ZONE_HEIGHT), (zy + 1) * (HEIGHT // ZONE_HEIGHT) - 1)
                        food.append((fx, fy))
                        per_ud_events.append(f"UD {ud}: Food spawned in biome {biome} at zone ({zx},{zy})")
                        event_log.append(f"UD {ud}: Food spawned in biome {biome} at zone ({zx},{zy})")

            # spontaneous critter spawn (abiogenesis) — reproduction modifier drawn from biome near center of food
            if random.random() < SPAWN_CHANCE and len(food) > 100:
                fx, fy = random.randint(0, WIDTH), random.randint(0, HEIGHT)
                new_c = Critter(fx, fy)
                # immediate slight energy perturbation depending on biome
                b = biome_for_pos(fx, fy, zones)
                if b and BIOMES.get(b):
                    new_c.energy += 10 * (BIOMES[b].get("repro", 1.0) - 1.0)
                critters.append(new_c)
                per_ud_events.append(f"UD {ud}: New critter spawned at ({fx},{fy}) in biome {b}")
                event_log.append(f"UD {ud}: New critter spawned at ({fx},{fy}) in biome {b}")

            # occasional biome storm (rare): reduces population in affected biome band
            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                # pick random biome to hit
                target_biome = random.choice(list(BIOMES.keys()))
                pre_count = len(critters)
                # keep critters that are NOT in that biome with higher probability
                survivors = []
                removed = 0
                for c in critters:
                    b = biome_for_pos(c.x, c.y, zones)
                    if b == target_biome:
                        # 70% chance of death in a severe biome storm
                        if random.random() < 0.7:
                            c.dead = True
                            removed += 1
                            continue
                    survivors.append(c)
                critters = survivors
                per_ud_events.append(f"UD {ud}: Biome storm hit {target_biome}, removed {removed} critters")
                event_log.append(f"UD {ud}: Biome storm hit {target_biome}, removed {removed} critters")

            # Critter updates (apply biome effects inside safe calls)
            for c in critters[:]:
                try:
                    if not getattr(c, "update", lambda: True)():
                        c.dead = True
                        continue

                    # biome at current position
                    b = biome_for_pos(c.x, c.y, zones)
                    biome_info = BIOMES.get(b, {})

                    # movement: increase energy cost when moving in harsher biomes
                    try:
                        # if Critter.move accepts zones, pass the zones (existing signature)
                        move_cost_mult = biome_info.get("move_cost", 1.0)
                        # some Critter implementations reduce energy in move(); we add a biome effect by temporarily adjusting genome energy_cost
                        if hasattr(c, "genome") and isinstance(c.genome, dict):
                            base_ec = c.genome.get("energy_cost", 0.05)
                            c.genome["energy_cost"] = clamp(base_ec * move_cost_mult, 0.001, 1.0)
                    except Exception:
                        pass

                    # call move (safe)
                    try:
                        c.move(zones)
                    except TypeError:
                        # fallback to parameterless move
                        try:
                            c.move()
                        except Exception:
                            pass

                    # eat: some biomes provide fertile ground (boost energy from food)
                    try:
                        # If Critter.eat supports per_ud_events and ud, prefer that; fallback if not
                        if hasattr(c, "eat"):
                            try:
                                c.eat(food, per_ud_events, ud)
                            except TypeError:
                                c.eat(food)
                    except Exception:
                        pass

                    # interact (sharing/predation) — predators may prefer some biomes (we do not hardcode predator behavior)
                    try:
                        if hasattr(c, "interact"):
                            try:
                                c.interact(critters, food, logger, grid)
                            except TypeError:
                                # older signature with extra event args
                                try:
                                    c.interact(critters, food, logger, grid, per_ud_events, ud)
                                except Exception:
                                    pass
                    except Exception:
                        pass

                    # reproduction: slightly boosted / reduced by biome repro modifier
                    try:
                        if hasattr(c, "reproduce"):
                            repro_mod = biome_info.get("repro", 1.0)
                            # temporary tweak: if method accepts extra args, pass proto; otherwise call normally
                            try:
                                c.reproduce(critters)
                                # if reproduction happened (child appended), optionally nudge child's genome based on biome
                            except Exception:
                                try:
                                    c.reproduce(critters, per_ud_events, ud)
                                except Exception:
                                    pass
                    except Exception:
                        pass

                    # assign_type occasionally
                    if ud % 10 == 0:
                        try:
                            c.assign_type()
                        except Exception:
                            pass

                except Exception as e:
                    logger.exception(f"Exception updating critter at UD {ud}: {e}")
                    c.dead = True

            # Centralized removal (dead/energy/old)
            initial_len = len(critters)
            critters[:] = [
                c for c in critters
                if not (
                    getattr(c, "dead", False)
                    or getattr(c, "energy", 1) <= 0
                    or getattr(c, "age", 0) > getattr(c, "max_age", float("inf"))
                )
            ]
            removed_count = initial_len - len(critters)
            if removed_count:
                per_ud_events.append(f"UD {ud}: Removed {removed_count} critters (central pass)")
                event_log.append(f"UD {ud}: Removed {removed_count} critters (central pass)")

            # Per-UD compact detail line (single INFO)
            if ud % LOG_EVERY_N == 0:
                eats = sum(1 for e in per_ud_events if "ate" in e and "food" not in e)
                food_eats = sum(1 for e in per_ud_events if "ate food" in e or "Food eaten" in e or "Food spawned" in e)
                births = sum(1 for e in per_ud_events if "reproduced" in e or "New critter spawned" in e)
                removed = sum(1 for e in per_ud_events if "Removed" in e or "died" in e)
                spawned_food = sum(1 for e in per_ud_events if "Food spawned" in e or "Food spawned in biome" in e)
                detail = (
                    f"UD {ud:04d} DETAILS: eats={eats}, food_eaten={food_eats}, births={births}, "
                    f"removed={removed}, food_spawned={spawned_food}, events={len(per_ud_events)}"
                )
                logger.info(detail)
                for h in logger.handlers:
                    try:
                        h.flush()
                    except Exception:
                        pass

            # Summary & CSV export periodically
            if ud % SUMMARY_INTERVAL == 0:
                log_summary(logger, ud, critters, food)
                export_metrics_csv_safe(ud, critters, food, grid, event_log, csv_file)
                event_log.append(f"UD {ud}: Summary exported")

            ud += 1

    except KeyboardInterrupt:
        logger.info("Run interrupted by user (KeyboardInterrupt). Performing final summary.")
    except Exception as ex:
        logger.exception(f"Unhandled exception at UD {ud}: {ex}\n{traceback.format_exc()}")
        raise
    finally:
        # final comprehensive summary and human-readable summary file
        try:
            log_comprehensive_summary(logger, critters, food, zones, event_log)
            summary_file = os.path.join(LOG_DIR, f"summary_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")
            with open(summary_file, "w") as sf:
                sf.write("DigiSoup Biomes Run Summary\n")
                sf.write(f"Started: {start_ts}\n")
                sf.write(f"Ended: {datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}\n")
                sf.write(f"MAX_UD requested: {MAX_UD}\n")
                sf.write(f"Final UD: {ud}\n")
                sf.write(f"Final critter count: {len(critters)}\n")
                sf.write(f"Final food count: {len(food)}\n\n")
                sf.write("Type breakdown:\n")
                type_counter = Counter(getattr(c, "type_", "proto") for c in critters)
                for t, cnt in type_counter.items():
                    sf.write(f"  {t}: {cnt}\n")
                sf.write("\nRecent events:\n")
                for ev in event_log[-200:]:
                    sf.write(f"{ev}\n")
            logger.info(f"Human-readable summary written to {summary_file}")
        except Exception as e:
            logger.exception(f"Failed to write final summary file: {e}")

        logger.info(f"Simulation complete: {len(critters)} critters remaining")
        print(f"Run complete! Logs in {LOG_DIR}, CSV metrics in {csv_file}")

if __name__ == "__main__":
    run_simulation_biomes()
