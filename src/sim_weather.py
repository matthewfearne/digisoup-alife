#!/usr/bin/env python3
"""
src/sim1_var_weather.py
Lab-ready DigiSoup runner with weather variant.
"""

import random
import os
import csv
import traceback
from collections import defaultdict
from datetime import datetime

from src.critter import Critter
from src.logger import setup_logger, log_comprehensive_summary, log_summary

# Configuration
WIDTH, HEIGHT = 2000, 2000
GRID_SIZE = 100
ZONE_WIDTH, ZONE_HEIGHT = 5, 5

MAX_UD = 10000          # Maximum Update Duration
SUMMARY_INTERVAL = 100  # how often to export CSV + human summaries
FOOD_SPAWN_CHANCE = 0.1
SPAWN_CHANCE = 0.001
STORM_INTERVAL = 50000
STORM_CULL_PERCENT = 0.9

DATA_DIR = "data"
LOG_DIR = "logs"

CRITTER_TYPES = ["proto", "pred-like", "giver", "taker", "balancer",
                 "hoarder", "parasite", "nomad", "socialite",
                 "scavenger", "defender", "explorer"]

LOG_EVERY_N = 1  # Per-UD logging heartbeat


# ------------------ CSV Utilities ------------------ #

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


# ------------------ Weather Zones ------------------ #

def initialize_zones():
    """Initialize zones with weather types."""
    weather_types = ["hot", "cold", "fertile", "stormy", "rainy"]
    return [[random.choice(weather_types) for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]


# ------------------ Main Simulation ------------------ #

def run_simulation_weather():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = setup_logger(LOG_DIR)
    csv_file = os.path.join(DATA_DIR, "metrics.csv")
    initialize_csv(csv_file)

    start_ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    logger.info(f"DigiSoup Weather Simulation STARTED at {start_ts}. MAX_UD={MAX_UD}")

    # Initialize state
    critters = [Critter(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(50)]
    food = [(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(300)]
    grid = [[[] for _ in range(WIDTH // GRID_SIZE)] for _ in range(HEIGHT // GRID_SIZE)]
    zones = initialize_zones()
    event_log = []
    ud = 0

    try:
        while ud < MAX_UD:
            per_ud_events = []

            # Clear grid and update critter positions
            for row in grid:
                for cell in row:
                    cell.clear()
            for c in critters:
                gx, gy = c.get_grid_pos()
                grid[gy][gx].append(c)

            # Spawn food
            if random.random() < FOOD_SPAWN_CHANCE:
                for _ in range(50):
                    zx, zy = random.randint(0, ZONE_WIDTH - 1), random.randint(0, ZONE_HEIGHT - 1)
                    if zones[zy][zx] in ["fertile", "rainy"]:  # Rainy zones promote food growth
                        fx = random.randint(zx * (WIDTH // ZONE_WIDTH), (zx + 1) * (WIDTH // ZONE_WIDTH) - 1)
                        fy = random.randint(zy * (HEIGHT // ZONE_HEIGHT), (zy + 1) * (HEIGHT // ZONE_HEIGHT) - 1)
                        food.append((fx, fy))
                        per_ud_events.append(f"UD {ud}: Food spawned at zone ({zx},{zy}) [{zones[zy][zx]}]")
                        event_log.append(f"UD {ud}: Food spawned at zone ({zx},{zy}) [{zones[zy][zx]}]")

            # Spontaneous critter spawn
            if random.random() < SPAWN_CHANCE and len(food) > 100:
                fx, fy = random.randint(0, WIDTH), random.randint(0, HEIGHT)
                critters.append(Critter(fx, fy))
                per_ud_events.append(f"UD {ud}: New critter spawned at ({fx},{fy})")
                event_log.append(f"UD {ud}: New critter spawned at ({fx},{fy})")

            # Weather storm
            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                pre_count = len(critters)
                critters = critters[:int(len(critters) * STORM_CULL_PERCENT)]
                per_ud_events.append(f"UD {ud}: Storm hit, {pre_count - len(critters)} critters died")
                event_log.append(f"UD {ud}: Storm hit, {pre_count - len(critters)} critters died")

            # Critter updates
            for c in critters[:]:
                try:
                    if not getattr(c, "update", lambda: True)():
                        c.dead = True
                        continue
                    c.move(zones)
                    c.eat(food, per_ud_events, ud)
                    c.interact(critters, food, logger, grid, per_ud_events, ud)
                    c.reproduce(critters, per_ud_events, ud)
                    if ud % 10 == 0:
                        c.assign_type()
                except Exception as e:
                    logger.exception(f"Exception updating critter at UD {ud}: {e}")
                    c.dead = True

            # Central removal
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

            # UD logging
            if ud % LOG_EVERY_N == 0:
                logger.info(f"UD {ud:04d}")
                eats = sum(1 for e in per_ud_events if "ate" in e and "food" not in e)
                food_eats = sum(1 for e in per_ud_events if "ate food" in e)
                births = sum(1 for e in per_ud_events if "reproduced" in e or "New critter spawned" in e)
                removed = sum(1 for e in per_ud_events if "Removed" in e or "died" in e)
                spawned_food = sum(1 for e in per_ud_events if "Food spawned" in e)
                detail = (f"UD {ud:04d} DETAILS: eats={eats}, food_eaten={food_eats}, births={births}, "
                          f"removed={removed}, food_spawned={spawned_food}, events={len(per_ud_events)}")
                logger.info(detail)
                for h in logger.handlers:
                    try:
                        h.flush()
                    except Exception:
                        pass

            # Summary & CSV export
            if ud % SUMMARY_INTERVAL == 0:
                log_summary(logger, ud, critters, food)
                export_metrics_csv_safe(ud, critters, food, grid, event_log, csv_file)
                event_log.append(f"UD {ud}: Summary exported")

            ud += 1

    except KeyboardInterrupt:
        logger.info("Run interrupted by user (KeyboardInterrupt). Performing final summary.")
    except Exception as ex:
        logger.exception(f"Unhandled exception at UD {ud}: {ex}\n{traceback.format_exc()}")
    finally:
        try:
            log_comprehensive_summary(logger, critters, food, zones, event_log)
            summary_file = os.path.join(LOG_DIR, f"summary_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")
            with open(summary_file, "w") as sf:
                sf.write("DigiSoup Weather Run Summary\n")
                sf.write(f"Started: {start_ts}\n")
                sf.write(f"Ended: {datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}\n")
                sf.write(f"MAX_UD requested: {MAX_UD}\n")
                sf.write(f"Final UD: {ud}\n")
                sf.write(f"Final critter count: {len(critters)}\n")
                sf.write(f"Final food count: {len(food)}\n\n")
                sf.write("Type breakdown:\n")
                type_counter = {}
                for c in critters:
                    t = getattr(c, "type_", "proto")
                    type_counter[t] = type_counter.get(t, 0) + 1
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
    run_simulation_weather()
