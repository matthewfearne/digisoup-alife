#!/usr/bin/env python3
"""
src/sim3_var_physics.py
Lab-ready DigiSoup runner with a lightweight 2D physics variant.

Features:
- Per-critter velocity & acceleration vectors
- Friction (damping) and global wind force
- Simple elastic collisions inside each grid cell (pairwise, limited)
- Defensive initialization for critters that lack physics attributes
- Same logging + CSV export + summary conventions as weather/gravity variants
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

# World config (match other variants)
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

CRITTER_TYPES = ["proto", "pred-like", "giver", "taker", "balancer",
                 "hoarder", "parasite", "nomad", "socialite",
                 "scavenger", "defender", "explorer"]

LOG_EVERY_N = 1  # Per-UD logging heartbeat

# Physics tuning
MAX_SPEED = 20.0
PHYSIC_DT = 1.0
FRICTION = 0.05
WIND_MAX = 0.6
COLLISION_RESTITUTION = 0.5
CELL_COLLISION_RADIUS = 8
MAX_CELL_PAIRS = 50
EPS = 1e-6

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


# ------------------ Physics helpers ------------------ #
def clamp(v, a, b):
    return max(a, min(b, v))

def vec_len(x, y):
    return math.hypot(x, y)

def limit_vector(x, y, max_len):
    l = vec_len(x, y)
    if l <= max_len or l < EPS:
        return x, y
    s = max_len / l
    return x * s, y * s

def ensure_physics_attrs(c):
    """
    Ensure the critter has physics attributes. Safe to call multiple times.
    """
    if not hasattr(c, "vx"):
        c.vx = random.uniform(-1.0, 1.0)
    if not hasattr(c, "vy"):
        c.vy = random.uniform(-1.0, 1.0)
    if not hasattr(c, "ax"):
        c.ax = 0.0
    if not hasattr(c, "ay"):
        c.ay = 0.0
    if not hasattr(c, "mass"):
        c.mass = 1.0 + random.random() * 2.0

# ------------------ Main Simulation ------------------ #
def run_simulation_physics():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = setup_logger(LOG_DIR)
    csv_file = os.path.join(DATA_DIR, "metrics.csv")
    initialize_csv(csv_file)

    start_ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    logger.info(f"DigiSoup Physics Simulation STARTED at {start_ts}. MAX_UD={MAX_UD}")

    # Initialize containers
    critters = []
    food = [(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(300)]
    grid = [[[] for _ in range(WIDTH // GRID_SIZE)] for _ in range(HEIGHT // GRID_SIZE)]
    zones = [[random.choice(["hot", "cold", "fertile"]) for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]
    event_log = []

    # Create initial critters and attach physics state explicitly
    for _ in range(50):
        c = Critter(random.randint(0, WIDTH), random.randint(0, HEIGHT))
        ensure_physics_attrs(c)
        critters.append(c)

    # initial placement
    for c in critters:
        gx, gy = c.get_grid_pos()
        grid[gy][gx].append(c)

    ud = 0
    try:
        while ud < MAX_UD:
            per_ud_events = []

            # random global wind this UD
            wind_ax = random.uniform(-WIND_MAX, WIND_MAX)
            wind_ay = random.uniform(-WIND_MAX, WIND_MAX)

            # clear grid occupancy for rebuild
            for row in grid:
                for cell in row:
                    cell.clear()

            # ensure physics attributes exist for any critter (fixes children/repro/spawn)
            for c in critters:
                ensure_physics_attrs(c)

            # physics integration + critter behaviors
            for c in critters[:]:
                if getattr(c, "dead", False):
                    continue

                # zone effects and wind -> accelerate
                try:
                    c.ax = wind_ax / getattr(c, "mass", 1.0)
                    c.ay = wind_ay / getattr(c, "mass", 1.0)

                    z = c.get_zone(zones)
                    if z == "hot":
                        c.ax += random.uniform(-0.3, 0.3)
                        c.ay += random.uniform(-0.3, 0.3)
                    elif z == "cold":
                        c.ax *= 0.5
                        c.ay *= 0.5
                except Exception:
                    # if zone mapping fails, ignore zone forces
                    c.ax = getattr(c, "ax", 0.0)
                    c.ay = getattr(c, "ay", 0.0)

                # integrate velocity
                c.vx += c.ax * PHYSIC_DT
                c.vy += c.ay * PHYSIC_DT

                # friction
                c.vx *= (1.0 - FRICTION)
                c.vy *= (1.0 - FRICTION)

                # clamp speed
                c.vx, c.vy = limit_vector(c.vx, c.vy, MAX_SPEED)

                # tentative move
                new_x = c.x + c.vx * PHYSIC_DT
                new_y = c.y + c.vy * PHYSIC_DT

                # clamp inside world
                c.x = clamp(new_x, 0, WIDTH)
                c.y = clamp(new_y, 0, HEIGHT)

                # call safe update/eat/interact/reproduce (tolerant of signatures)
                try:
                    if hasattr(c, "update") and callable(c.update):
                        if not c.update():
                            c.dead = True
                            continue
                except Exception as e:
                    logger.exception(f"Exception in update() at UD {ud}: {e}")
                    c.dead = True
                    continue

                # eat
                try:
                    if hasattr(c, "eat"):
                        try:
                            c.eat(food, per_ud_events, ud)
                        except TypeError:
                            try:
                                c.eat(food)
                            except Exception:
                                pass
                except Exception:
                    pass

                # interact
                try:
                    if hasattr(c, "interact"):
                        try:
                            c.interact(critters, food, logger, grid, per_ud_events, ud)
                        except TypeError:
                            try:
                                c.interact(critters, food, logger, grid)
                            except Exception:
                                pass
                except Exception:
                    pass

                # reproduce
                try:
                    if hasattr(c, "reproduce"):
                        try:
                            c.reproduce(critters, per_ud_events, ud)
                        except TypeError:
                            try:
                                c.reproduce(critters)
                            except Exception:
                                pass
                except Exception:
                    pass

                # assign type occasionally
                if ud % 10 == 0 and hasattr(c, "assign_type"):
                    try:
                        c.assign_type()
                    except Exception:
                        pass

            # rebuild occupancy grid (only alive critters)
            for c in critters:
                if getattr(c, "dead", False):
                    continue
                gx, gy = c.get_grid_pos()
                gx = max(0, min(gx, (WIDTH // GRID_SIZE) - 1))
                gy = max(0, min(gy, (HEIGHT // GRID_SIZE) - 1))
                grid[gy][gx].append(c)

            # collision resolution per cell (bounded)
            for gy, row in enumerate(grid):
                for gx, cell in enumerate(row):
                    n = len(cell)
                    if n <= 1:
                        continue
                    checks = 0
                    for i in range(n):
                        for j in range(i + 1, n):
                            checks += 1
                            if checks > MAX_CELL_PAIRS:
                                break
                            a = cell[i]
                            b = cell[j]
                            if getattr(a, "dead", False) or getattr(b, "dead", False):
                                continue
                            # safe attribute access (ensure physics)
                            ensure_physics_attrs(a)
                            ensure_physics_attrs(b)
                            dx = b.x - a.x
                            dy = b.y - a.y
                            dist = math.hypot(dx, dy)
                            if dist <= CELL_COLLISION_RADIUS and dist > EPS:
                                nx = dx / dist
                                ny = dy / dist
                                rvx = (b.vx - a.vx)
                                rvy = (b.vy - a.vy)
                                rel_speed = rvx * nx + rvy * ny
                                if rel_speed > 0:
                                    continue
                                inv_mass_a = 1.0 / getattr(a, "mass", 1.0)
                                inv_mass_b = 1.0 / getattr(b, "mass", 1.0)
                                j_impulse = -(1 + COLLISION_RESTITUTION) * rel_speed
                                denom = inv_mass_a + inv_mass_b
                                if denom <= EPS:
                                    continue
                                j_impulse /= denom
                                # apply impulse
                                a.vx -= j_impulse * nx * inv_mass_a
                                a.vy -= j_impulse * ny * inv_mass_a
                                b.vx += j_impulse * nx * inv_mass_b
                                b.vy += j_impulse * ny * inv_mass_b
                                # separation
                                sep = (CELL_COLLISION_RADIUS - dist) * 0.5 + 0.01
                                a.x -= nx * sep
                                a.y -= ny * sep
                                b.x += nx * sep
                                b.y += ny * sep
                        if checks > MAX_CELL_PAIRS:
                            break

            # Spawn food (physics variant: slight drift sim)
            if random.random() < FOOD_SPAWN_CHANCE:
                for _ in range(50):
                    fx = random.randint(0, WIDTH)
                    fy = random.randint(0, HEIGHT)
                    fx = clamp(int(fx + random.uniform(-50, 50)), 0, WIDTH)
                    fy = clamp(int(fy + random.uniform(-50, 50)), 0, HEIGHT)
                    food.append((fx, fy))
                    per_ud_events.append(f"UD {ud}: Food spawned at ({fx},{fy})")
                    event_log.append(f"UD {ud}: Food spawned at ({fx},{fy})")

            # spontaneous spawn (ensure physics on new)
            if random.random() < SPAWN_CHANCE and len(food) > 100:
                fx, fy = random.randint(0, WIDTH), random.randint(0, HEIGHT)
                nc = Critter(fx, fy)
                ensure_physics_attrs(nc)
                critters.append(nc)
                per_ud_events.append(f"UD {ud}: New critter spawned at ({fx},{fy})")
                event_log.append(f"UD {ud}: New critter spawned at ({fx},{fy})")

            # storm cull (rare)
            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                pre_count = len(critters)
                critters = critters[:int(len(critters) * STORM_CULL_PERCENT)]
                per_ud_events.append(f"UD {ud}: Storm cull removed {pre_count - len(critters)} critters")
                event_log.append(f"UD {ud}: Storm cull removed {pre_count - len(critters)} critters")

            # centralized removal of dead/zero-energy/old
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

            # UD logging: one header and single detail line
            if ud % LOG_EVERY_N == 0:
                logger.info(f"UD {ud:04d}")
                eats = sum(1 for e in per_ud_events if "ate" in e and "food" not in e)
                food_eats = sum(1 for e in per_ud_events if "ate food" in e or "Food eaten" in e)
                births = sum(1 for e in per_ud_events if "reproduced" in e or "New critter spawned" in e)
                removed = sum(1 for e in per_ud_events if "Removed" in e or "died" in e)
                spawned_food = sum(1 for e in per_ud_events if "Food spawned" in e or "Food spawned at" in e)
                detail = (f"UD {ud:04d} DETAILS: eats={eats}, food_eaten={food_eats}, births={births}, "
                          f"removed={removed}, food_spawned={spawned_food}, events={len(per_ud_events)}")
                logger.info(detail)
                for h in logger.handlers:
                    try:
                        h.flush()
                    except Exception:
                        pass

            # export summary + CSV periodically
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
        try:
            log_comprehensive_summary(logger, critters, food, zones, event_log)
            summary_file = os.path.join(LOG_DIR, f"summary_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")
            with open(summary_file, "w") as sf:
                sf.write("DigiSoup Physics Run Summary\n")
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
    run_simulation_physics()
