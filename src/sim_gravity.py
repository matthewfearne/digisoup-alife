#!/usr/bin/env python3
"""
src/sim2_var_grav.py
Lab-ready DigiSoup runner with gravity variant.
Follows the same structure and logging conventions as sim1_var_weather.py.
"""

import random
import os
import csv
import math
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

# Gravity attractors (random points with strength)
ATTRACTOR_COUNT = 5             # Number of gravity points
ATTRACTOR_MIN_STRENGTH = 0.6
ATTRACTOR_MAX_STRENGTH = 2.0
ATTRACTOR_INFLUENCE_SCALE = 40  # tuning scale so movement remains stable
ATTRACTOR_DRIFT = 0.5           # per-UD drift magnitude for attractors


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


# ------------------ Gravity Attractors & Zones ------------------ #

def initialize_attractors():
    """
    Initialize random gravity attractors with mutable strength and position.
    """
    attractors = []
    for _ in range(ATTRACTOR_COUNT):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        strength = random.uniform(ATTRACTOR_MIN_STRENGTH, ATTRACTOR_MAX_STRENGTH)  # Mutable strength
        attractors.append({"x": float(x), "y": float(y), "strength": float(strength)})
    return attractors


def initialize_zones():
    """Initialize zones for optional local gravity modifiers (kept simple)."""
    gravity_types = ["neutral", "sink", "source", "low", "high"]
    return [[random.choice(gravity_types) for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]


def apply_attractor_to_critter(critter, attractor):
    """
    Apply one attractor's influence to a critter using a stable, limited displacement.
    Uses inverse-square style falloff but scaled so we don't teleport critters.
    """
    dx = attractor["x"] - critter.x
    dy = attractor["y"] - critter.y
    dist_sq = dx * dx + dy * dy
    if dist_sq == 0:
        return  # already exactly at attractor; nothing to do

    dist = math.sqrt(dist_sq)
    # falloff: small when far, larger when close, but clamped
    force = attractor["strength"] / (dist_sq + 1.0)  # small when far
    # direction unit vector
    nx = dx / dist
    ny = dy / dist

    # displacement scaled to be modest
    disp_x = nx * force * ATTRACTOR_INFLUENCE_SCALE
    disp_y = ny * force * ATTRACTOR_INFLUENCE_SCALE

    # apply displacement and clamp inside world
    critter.x += disp_x
    critter.y += disp_y
    critter.x = max(0, min(WIDTH, critter.x))
    critter.y = max(0, min(HEIGHT, critter.y))


def drift_attractors(attractors):
    """Slight random walk for attractors so gravity wells slowly move."""
    for a in attractors:
        a["x"] += random.uniform(-ATTRACTOR_DRIFT, ATTRACTOR_DRIFT)
        a["y"] += random.uniform(-ATTRACTOR_DRIFT, ATTRACTOR_DRIFT)
        # Keep inside bounds
        a["x"] = max(0, min(WIDTH, a["x"]))
        a["y"] = max(0, min(HEIGHT, a["y"]))
        # slight strength jitter
        a["strength"] = max(0.1, min(3.0, a["strength"] + random.uniform(-0.01, 0.01)))


# ------------------ Main Simulation ------------------ #

def run_simulation_grav():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = setup_logger(LOG_DIR)
    csv_file = os.path.join(DATA_DIR, "metrics.csv")
    initialize_csv(csv_file)

    start_ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    logger.info(f"DigiSoup Gravity Simulation STARTED at {start_ts}. MAX_UD={MAX_UD}")

    # Initialize state
    critters = [Critter(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(50)]
    food = [(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(300)]
    grid = [[[] for _ in range(WIDTH // GRID_SIZE)] for _ in range(HEIGHT // GRID_SIZE)]
    zones = initialize_zones()
    attractors = initialize_attractors()
    event_log = []
    ud = 0

    # Initial grid placement
    for critter in critters:
        gx, gy = critter.get_grid_pos()
        grid[gy][gx].append(critter)

    try:
        while ud < MAX_UD:
            per_ud_events = []

            # Drift attractors slowly
            drift_attractors(attractors)

            # Clear grid cells (we'll re-place below)
            for row in grid:
                for cell in row:
                    cell.clear()

            # Apply gravity + movement + interactions
            for c in critters[:]:
                # Update life status
                try:
                    if not getattr(c, "update", lambda: True)():
                        c.dead = True
                        per_ud_events.append(f"UD {ud}: {c.type_} died at ({int(c.x)},{int(c.y)})")
                        continue
                except Exception as e:
                    logger.exception(f"Exception during update() at UD {ud}: {e}")
                    c.dead = True
                    continue

                # Apply attractors influences
                for a in attractors:
                    try:
                        apply_attractor_to_critter(c, a)
                    except Exception:
                        # ensure attractor math doesn't crash simulation
                        pass

                # After attractor displacement, let critter perform regular move influenced by zone
                old_gx, old_gy = c.get_grid_pos()
                try:
                    c.move(zones)  # critter's move may reference zones for temp effects
                except Exception as e:
                    logger.exception(f"Exception during move() at UD {ud}: {e}")

                # Place in new cell (we rebuild grid below in a second pass)
                # Interactions - follow same pattern as weather variant
                try:
                    # calls assume Critter signatures match weather variant (eat(...), interact(...), reproduce(...))
                    c.eat(food, per_ud_events, ud) if hasattr(c, "eat") and callable(getattr(c, "eat")) else None
                    c.interact(critters, food, logger, grid, per_ud_events, ud) if hasattr(c, "interact") else None
                    c.reproduce(critters, per_ud_events, ud) if hasattr(c, "reproduce") else None
                    if ud % 10 == 0 and hasattr(c, "assign_type"):
                        c.assign_type()
                except Exception as e:
                    logger.exception(f"Exception during critter action at UD {ud}: {e}")
                    c.dead = True

            # Rebuild grid (place living critters into cells)
            for c in critters:
                if getattr(c, "dead", False):
                    continue
                gx, gy = c.get_grid_pos()
                # guard against stale grid sizes
                gx = max(0, min(gx, (WIDTH // GRID_SIZE) - 1))
                gy = max(0, min(gy, (HEIGHT // GRID_SIZE) - 1))
                grid[gy][gx].append(c)

            # Spawn food (food more likely near attractors/sinks)
            if random.random() < FOOD_SPAWN_CHANCE:
                # choose attractor-biased spawn: higher chance near attractor centers
                for _ in range(50):
                    if random.random() < 0.6 and attractors:
                        a = random.choice(attractors)
                        # spawn within small radius around attractor
                        rx = int(max(0, min(WIDTH, int(a["x"] + random.randint(-300, 300)))))
                        ry = int(max(0, min(HEIGHT, int(a["y"] + random.randint(-300, 300)))))
                        food.append((rx, ry))
                        per_ud_events.append(f"UD {ud}: Food spawned near attractor ({int(a['x'])},{int(a['y'])})")
                        event_log.append(f"UD {ud}: Food spawned near attractor ({int(a['x'])},{int(a['y'])})")
                    else:
                        fx = random.randint(0, WIDTH)
                        fy = random.randint(0, HEIGHT)
                        food.append((fx, fy))
                        per_ud_events.append(f"UD {ud}: Food spawned at ({fx},{fy})")
                        event_log.append(f"UD {ud}: Food spawned at ({fx},{fy})")

            # Spontaneous critter spawn (same as other variants)
            if random.random() < SPAWN_CHANCE and len(food) > 100:
                fx, fy = random.randint(0, WIDTH), random.randint(0, HEIGHT)
                critters.append(Critter(fx, fy))
                per_ud_events.append(f"UD {ud}: New critter spawned at ({fx},{fy})")
                event_log.append(f"UD {ud}: New critter spawned at ({fx},{fy})")

            # Storm-style cull event (rare)
            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                pre_count = len(critters)
                critters = critters[:int(len(critters) * STORM_CULL_PERCENT)]
                per_ud_events.append(f"UD {ud}: Gravity surge cull, {pre_count - len(critters)} critters died")
                event_log.append(f"UD {ud}: Gravity surge cull, {pre_count - len(critters)} critters died")

            # Centralized removal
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

            # UD logging (single-line header + details)
            if ud % LOG_EVERY_N == 0:
                logger.info(f"UD {ud:04d}")
                eats = sum(1 for e in per_ud_events if "ate" in e and "food" not in e)
                food_eats = sum(1 for e in per_ud_events if "ate food" in e or "Food eaten" in e)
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

            # Summary & CSV export (fixed indentation & behavior)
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
                sf.write("DigiSoup Gravity Run Summary\n")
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
    run_simulation_grav()
