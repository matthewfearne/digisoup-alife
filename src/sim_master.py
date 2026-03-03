#!/usr/bin/env python3
"""
src/master_sim.py
Combined DigiSoup simulation integrating base, weather, gravity, physics, and biomes variants.
Uses physics as core movement system, with unified zones (dicts for weather/biome/gravity_mod).
Preserves logging, CSV exports, summaries, and error handling from originals.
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

# ---------- Configuration (merged from all variants) ----------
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

# Biome definitions from biomes variant
BIOMES = {
    "Forest":     {"spawn": 1.5, "move_cost": 1.0, "repro": 1.05, "pred_attr": 1.0},
    "Desert":     {"spawn": 0.4, "move_cost": 1.4, "repro": 0.8,  "pred_attr": 0.8},
    "Wetland":    {"spawn": 1.8, "move_cost": 1.1, "repro": 1.1,  "pred_attr": 1.1},
    "Mountain":   {"spawn": 0.6, "move_cost": 1.5, "repro": 0.9,  "pred_attr": 1.2},
    "Plains":     {"spawn": 1.0, "move_cost": 0.9, "repro": 1.0,  "pred_attr": 1.0}
}

# Gravity from grav variant
ATTRACTOR_COUNT = 5
ATTRACTOR_MIN_STRENGTH = 0.6
ATTRACTOR_MAX_STRENGTH = 2.0
ATTRACTOR_INFLUENCE_SCALE = 40
ATTRACTOR_DRIFT = 0.5

# Physics tuning from physics variant
MAX_SPEED = 20.0
PHYSIC_DT = 1.0
FRICTION = 0.05
WIND_MAX = 0.6
COLLISION_RESTITUTION = 0.5
CELL_COLLISION_RADIUS = 8
MAX_CELL_PAIRS = 50
EPS = 1e-6

# ---------- CSV utilities (common) ----------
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

# ---------- Helpers (merged) ----------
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

def initialize_attractors():
    attractors = []
    for _ in range(ATTRACTOR_COUNT):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        strength = random.uniform(ATTRACTOR_MIN_STRENGTH, ATTRACTOR_MAX_STRENGTH)
        attractors.append({"x": float(x), "y": float(y), "strength": float(strength)})
    return attractors

def drift_attractors(attractors):
    for a in attractors:
        a["x"] += random.uniform(-ATTRACTOR_DRIFT, ATTRACTOR_DRIFT)
        a["y"] += random.uniform(-ATTRACTOR_DRIFT, ATTRACTOR_DRIFT)
        a["x"] = clamp(a["x"], 0, WIDTH)
        a["y"] = clamp(a["y"], 0, HEIGHT)
        a["strength"] += random.uniform(-0.01, 0.01)
        a["strength"] = clamp(a["strength"], 0.1, 3.0)

def apply_attractor_to_critter(c, attractor):
    dx = attractor["x"] - c.x
    dy = attractor["y"] - c.y
    dist_sq = dx**2 + dy**2
    if dist_sq < EPS:
        return
    dist = math.sqrt(dist_sq)
    force = attractor["strength"] / (dist_sq + 1.0)
    nx = dx / dist
    ny = dy / dist
    c.ax += (force * nx * ATTRACTOR_INFLUENCE_SCALE) / c.mass
    c.ay += (force * ny * ATTRACTOR_INFLUENCE_SCALE) / c.mass

def initialize_zones():
    weather_types = ["hot", "cold", "fertile", "stormy", "rainy"]
    biome_keys = list(BIOMES.keys())
    gravity_types = ["neutral", "sink", "source", "low", "high"]
    zones = [[{} for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]
    for zy in range(ZONE_HEIGHT):
        for zx in range(ZONE_WIDTH):
            zones[zy][zx] = {
                "weather": random.choice(weather_types),
                "biome": random.choice(biome_keys),
                "gravity_mod": random.choice(gravity_types)
            }
    return zones

def zone_for_pos(x, y, zones):
    zx = int(x // (WIDTH / ZONE_WIDTH))
    zy = int(y // (HEIGHT / ZONE_HEIGHT))
    zx = clamp(zx, 0, ZONE_WIDTH - 1)
    zy = clamp(zy, 0, ZONE_HEIGHT - 1)
    return zones[zy][zx]

# ---------- Main simulation ----------
def run_master_simulation():
    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    logger = setup_logger(LOG_DIR)
    csv_file = os.path.join(DATA_DIR, "metrics.csv")
    initialize_csv(csv_file)

    zones = initialize_zones()
    attractors = initialize_attractors()
    grid = [[[] for _ in range(WIDTH // GRID_SIZE)] for _ in range(HEIGHT // GRID_SIZE)]
    critters = []
    for _ in range(50):
        c = Critter(random.randint(0, WIDTH), random.randint(0, HEIGHT))
        ensure_physics_attrs(c)
        critters.append(c)
    food = [(random.randint(0, WIDTH), random.randint(0, HEIGHT)) for _ in range(300)]
    event_log = []

    start_ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    logger.info(f"DigiSoup Master Simulation (Weather+Gravity+Physics+Biomes) STARTED at {start_ts}. MAX_UD={MAX_UD}")

    ud = 0
    try:
        while ud < MAX_UD:
            if ud % LOG_EVERY_N == 0:
                logger.info(f"UD {ud:04d}")
                for h in logger.handlers:
                    try:
                        h.flush()
                    except Exception:
                        pass

            per_ud_events = []

            drift_attractors(attractors)

            wind_ax = random.uniform(-WIND_MAX, WIND_MAX)
            wind_ay = random.uniform(-WIND_MAX, WIND_MAX)

            for row in grid:
                for cell in row:
                    cell.clear()

            for c in critters:
                ensure_physics_attrs(c)

            for c in critters[:]:
                if getattr(c, "dead", False):
                    continue

                try:
                    if not getattr(c, "update", lambda: True)():
                        c.dead = True
                        continue
                except Exception as e:
                    logger.exception(f"Exception in update() at UD {ud}: {e}")
                    c.dead = True
                    continue

                zone = zone_for_pos(c.x, c.y, zones)
                biome_info = BIOMES.get(zone["biome"], {"spawn": 1.0, "move_cost": 1.0, "repro": 1.0, "pred_attr": 1.0})

                c.ax = wind_ax / c.mass
                c.ay = wind_ay / c.mass

                weather = zone["weather"]
                if weather == "hot":
                    c.ax += random.uniform(-0.3, 0.3)
                    c.ay += random.uniform(-0.3, 0.3)
                elif weather == "cold":
                    c.ax *= 0.5
                    c.ay *= 0.5

                grav_mod = zone["gravity_mod"]
                if grav_mod == "low":
                    c.ax *= 0.5
                    c.ay *= 0.5
                elif grav_mod == "high":
                    c.ax *= 1.5
                    c.ay *= 1.5
                elif grav_mod == "sink":
                    c.ay += 0.2
                elif grav_mod == "source":
                    c.ay -= 0.2

                for a in attractors:
                    apply_attractor_to_critter(c, a)

                c.vx += c.ax * PHYSIC_DT
                c.vy += c.ay * PHYSIC_DT

                local_friction = FRICTION * biome_info["move_cost"]
                c.vx *= (1.0 - local_friction)
                c.vy *= (1.0 - local_friction)

                c.vx, c.vy = limit_vector(c.vx, c.vy, MAX_SPEED)

                new_x = c.x + c.vx * PHYSIC_DT
                new_y = c.y + c.vy * PHYSIC_DT
                c.x = clamp(new_x, 0, WIDTH)
                c.y = clamp(new_y, 0, HEIGHT)

                # Optional: Apply additional energy cost from biome
                if hasattr(c, "energy"):
                    c.energy -= 0.05 * biome_info["move_cost"]  # Base movement cost adjusted

                # Safe calls for eat, interact, reproduce
                try:
                    if hasattr(c, "eat"):
                        try:
                            c.eat(food, per_ud_events, ud)
                        except TypeError:
                            c.eat(food)
                except Exception:
                    pass

                try:
                    if hasattr(c, "interact"):
                        try:
                            c.interact(critters, food, logger, grid, per_ud_events, ud)
                        except TypeError:
                            c.interact(critters, food, logger, grid)
                except Exception:
                    pass

                try:
                    if hasattr(c, "reproduce"):
                        repro_mod = biome_info["repro"]
                        try:
                            child = c.reproduce(critters, per_ud_events, ud)
                            if child:
                                child.energy += 10 * (repro_mod - 1.0)
                        except TypeError:
                            child = c.reproduce(critters)
                            if child:
                                child.energy += 10 * (repro_mod - 1.0)
                except Exception:
                    pass

                if ud % 10 == 0 and hasattr(c, "assign_type"):
                    try:
                        c.assign_type()
                    except Exception:
                        pass

            # Rebuild grid
            for c in critters:
                if getattr(c, "dead", False):
                    continue
                gx, gy = c.get_grid_pos() if hasattr(c, "get_grid_pos") else (int(c.x // GRID_SIZE), int(c.y // GRID_SIZE))
                gx = clamp(gx, 0, (WIDTH // GRID_SIZE) - 1)
                gy = clamp(gy, 0, (HEIGHT // GRID_SIZE) - 1)
                grid[gy][gx].append(c)

            # Collisions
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
                            ensure_physics_attrs(a)
                            ensure_physics_attrs(b)
                            dx = b.x - a.x
                            dy = b.y - a.y
                            dist = math.hypot(dx, dy)
                            if dist > CELL_COLLISION_RADIUS or dist < EPS:
                                continue
                            nx = dx / dist
                            ny = dy / dist
                            rvx = b.vx - a.vx
                            rvy = b.vy - a.vy
                            rel_speed = rvx * nx + rvy * ny
                            if rel_speed > 0:
                                continue
                            inv_mass_a = 1.0 / a.mass
                            inv_mass_b = 1.0 / b.mass
                            j_impulse = -(1 + COLLISION_RESTITUTION) * rel_speed / (inv_mass_a + inv_mass_b)
                            a.vx -= j_impulse * nx * inv_mass_a
                            a.vy -= j_impulse * ny * inv_mass_a
                            b.vx += j_impulse * nx * inv_mass_b
                            b.vy += j_impulse * ny * inv_mass_b
                            sep = (CELL_COLLISION_RADIUS - dist) * 0.5 + 0.01
                            a.x -= nx * sep
                            a.y -= ny * sep
                            b.x += nx * sep
                            b.y += ny * sep
                        if checks > MAX_CELL_PAIRS:
                            break

            # Food spawn (combined logic)
            if random.random() < FOOD_SPAWN_CHANCE:
                for _ in range(50):
                    zx = random.randint(0, ZONE_WIDTH - 1)
                    zy = random.randint(0, ZONE_HEIGHT - 1)
                    zone = zones[zy][zx]
                    spawn_mult = BIOMES[zone["biome"]]["spawn"]
                    if random.random() < clamp(spawn_mult, 0.1, 2.5):
                        if zone["weather"] in ["fertile", "rainy"] or random.random() < 0.8:
                            if random.random() < 0.6 and attractors:
                                a = random.choice(attractors)
                                fx = clamp(a["x"] + random.uniform(-300, 300), 0, WIDTH)
                                fy = clamp(a["y"] + random.uniform(-300, 300), 0, HEIGHT)
                            else:
                                fx = random.randint(zx * (WIDTH // ZONE_WIDTH), (zx + 1) * (WIDTH // ZONE_WIDTH) - 1)
                                fy = random.randint(zy * (HEIGHT // ZONE_HEIGHT), (zy + 1) * (HEIGHT // ZONE_HEIGHT) - 1)
                            fx = clamp(fx + random.uniform(-50, 50), 0, WIDTH)
                            fy = clamp(fy + random.uniform(-50, 50), 0, HEIGHT)
                            food.append((fx, fy))
                            event_str = f"UD {ud}: Food spawned in {zone['biome']} ({zone['weather']}) at ({zx},{zy})"
                            per_ud_events.append(event_str)
                            event_log.append(event_str)

            # Spontaneous critter spawn
            if random.random() < SPAWN_CHANCE and len(food) > 100:
                fx = random.randint(0, WIDTH)
                fy = random.randint(0, HEIGHT)
                new_c = Critter(fx, fy)
                ensure_physics_attrs(new_c)
                zone = zone_for_pos(fx, fy, zones)
                repro_mod = BIOMES[zone["biome"]]["repro"]
                new_c.energy += 10 * (repro_mod - 1.0)
                critters.append(new_c)
                event_str = f"UD {ud}: New critter spawned at ({fx},{fy}) in {zone['biome']}"
                per_ud_events.append(event_str)
                event_log.append(event_str)

            # Storms (independent triggers)
            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                pre_count = len(critters)
                critters = critters[:int(len(critters) * STORM_CULL_PERCENT)]
                removed = pre_count - len(critters)
                if removed > 0:
                    event_str = f"UD {ud}: Weather storm, removed {removed} critters"
                    per_ud_events.append(event_str)
                    event_log.append(event_str)

            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                target_biome = random.choice(list(BIOMES.keys()))
                survivors = []
                removed = 0
                for c in critters:
                    zone = zone_for_pos(c.x, c.y, zones)
                    if zone["biome"] == target_biome and random.random() < 0.7:
                        removed += 1
                        continue
                    survivors.append(c)
                critters = survivors
                if removed > 0:
                    event_str = f"UD {ud}: Biome storm hit {target_biome}, removed {removed} critters"
                    per_ud_events.append(event_str)
                    event_log.append(event_str)

            if ud > 0 and ud % STORM_INTERVAL == 0 and random.random() < 0.2:
                pre_count = len(critters)
                critters = critters[:int(len(critters) * STORM_CULL_PERCENT)]
                removed = pre_count - len(critters)
                if removed > 0:
                    event_str = f"UD {ud}: Gravity surge cull, removed {removed} critters"
                    per_ud_events.append(event_str)
                    event_log.append(event_str)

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
                event_str = f"UD {ud}: Removed {removed_count} critters (central pass)"
                per_ud_events.append(event_str)
                event_log.append(event_str)

            # Per-UD detail line
            if ud % LOG_EVERY_N == 0:
                eats = sum(1 for e in per_ud_events if "ate" in e and "food" not in e)
                food_eats = sum(1 for e in per_ud_events if "ate food" in e or "Food eaten" in e or "Food spawned" in e)
                births = sum(1 for e in per_ud_events if "reproduced" in e or "New critter spawned" in e)
                removed = sum(1 for e in per_ud_events if "Removed" in e or "died" in e)
                spawned_food = sum(1 for e in per_ud_events if "Food spawned" in e)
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
        raise
    finally:
        try:
            log_comprehensive_summary(logger, critters, food, zones, event_log)
            summary_file = os.path.join(LOG_DIR, f"summary_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")
            with open(summary_file, "w") as sf:
                sf.write("DigiSoup Master Run Summary\n")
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
    run_master_simulation()