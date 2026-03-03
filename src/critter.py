import random
import math

# Constants from simulation (wired in when simulation.py is created)
WIDTH = 2000
HEIGHT = 2000
GRID_SIZE = 100  # Spatial partitioning grid


class Critter:
    """
    Critter class representing individual agents in the DigiSoup simulation.
    This class handles movement, interactions, eating, reproduction, and type
    assignment based on behavior history. It marks victims as dead and the
    simulation runner removes them centrally.
    """

    def __init__(self, x, y, genome=None):
        self.x = max(0, min(WIDTH, x))
        self.y = max(0, min(HEIGHT, y))
        self.energy = 150.0
        self.age = 0
        self.max_age = random.randint(500, 1000)
        self.mutation = random.randint(0, 3)
        self.type_ = "proto"
        self.dead = False

        if genome is None:
            self.genome = {
                "eat_range": random.randint(20, 60),
                "interact_range": random.randint(20, 60),
                "repro_chance": 0.05,
                "energy_cost": 0.05,
                "wanderlust": random.uniform(0, 1),
                "temp_tol": random.uniform(0, 1),
            }
        else:
            self.genome = genome.copy()
            for key in list(self.genome.keys()):
                if random.random() < 0.1:
                    if key in ["eat_range", "interact_range"]:
                        self.genome[key] = max(10, min(60, self.genome[key] + random.randint(-5, 5)))
                    elif key == "repro_chance":
                        self.genome[key] = max(0.01, min(0.1, self.genome[key] + random.uniform(-0.01, 0.01)))
                    elif key == "energy_cost":
                        self.genome[key] = max(0.01, min(0.1, self.genome[key] + random.uniform(-0.01, 0.01)))
                    elif key == "wanderlust":
                        self.genome[key] = max(0, min(1, self.genome[key] + random.uniform(-0.1, 0.1)))
                    elif key == "temp_tol":
                        self.genome[key] = max(0, min(1, self.genome[key] + random.uniform(-0.1, 0.1)))

        # Histories for behavioral classification
        self.eat_history = []
        self.share_history = []
        self.move_history = []
        self.interaction_history = []
        self.energy_history = []
        self.neighbor_history = []

    def move(self, zones):
        """
        Move the critter randomly based on wanderlust, apply energy cost based on zone temperature.
        """
        if self.dead:
            return

        old_x, old_y = self.x, self.y
        move_dist = int(5 + 10 * self.genome["wanderlust"])
        self.x += random.randint(-move_dist, move_dist)
        self.y += random.randint(-move_dist, move_dist)
        self.x = max(0, min(WIDTH, self.x))
        self.y = max(0, min(HEIGHT, self.y))

        distance = ((self.x - old_x) ** 2 + (self.y - old_y) ** 2) ** 0.5
        self.move_history.append(distance)
        if len(self.move_history) > 10:
            self.move_history.pop(0)

        zone = self.get_zone(zones)
        if zone == "hot":
            self.energy -= self.genome["energy_cost"] * (1.5 - self.genome["temp_tol"])
        elif zone == "cold":
            # cold reduces reproduction chance proportionally
            self.genome["repro_chance"] = 0.05 * self.genome["temp_tol"]
        else:
            self.energy -= self.genome["energy_cost"]

        self.energy = max(0, self.energy)

    def interact(self, critters, food, logger=None, grid=None, per_ud_events=None, ud=None):
        """
        Interact with nearby critters.
        - Mark victims as dead for the centralized removal pass.
        - Append human-readable events to per_ud_events (e.g., eats/shares) for per-UD summary.
        - Use logger.debug() for per-critters verbose messages so INFO stays tidy.
        """
        if self.dead:
            return

        gx, gy = self.get_grid_pos()
        max_cols = len(grid[0]) if grid and grid[0] else 0
        max_rows = len(grid) if grid else 0
        adjacent_cells = [
            (gx + dx, gy + dy)
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
            if 0 <= gx + dx < max_cols and 0 <= gy + dy < max_rows
        ]

        interactions = 0
        for cell_x, cell_y in adjacent_cells:
            # iterate a snapshot to be safe
            for c in list(grid[cell_y][cell_x]):
                if c is self or getattr(c, "dead", False):
                    continue

                if abs(c.x - self.x) < self.genome["interact_range"] and abs(c.y - self.y) < self.genome["interact_range"]:
                    interactions += 1

                    # Predation: low-energy critter eats neighbor
                    if self.energy < 100:
                        c.dead = True
                        c.energy = 0
                        self.energy += 40
                        self.eat_history.append(1)
                        self.share_history.append(0)
                        if per_ud_events is not None and ud is not None:
                            per_ud_events.append(f"UD {ud}: {self.type_} at ({int(self.x)},{int(self.y)}) ate {c.type_} at ({int(c.x)},{int(c.y)})")
                        if logger:
                            logger.debug(f"{self.type_} ate {c.type_} at ({int(c.x)},{int(c.y)}), new energy={self.energy:.2f}")
                        continue

                    # Sharing logic
                    if self.energy > 200:
                        if self.type_ == "giver":
                            c.energy += 10
                            self.energy -= 1
                        elif self.type_ == "taker":
                            c.energy += 2
                            self.energy -= 0.2
                        else:
                            c.energy += 5
                            self.energy -= 0.5
                        self.eat_history.append(0)
                        self.share_history.append(1)
                        if per_ud_events is not None and ud is not None:
                            per_ud_events.append(f"UD {ud}: {self.type_} at ({int(self.x)},{int(self.y)}) shared energy with {c.type_} at ({int(c.x)},{int(c.y)})")
                        if logger:
                            logger.debug(f"{self.type_} shared energy with {c.type_} at ({int(c.x)},{int(c.y)}), self_energy={self.energy:.2f}")
                    else:
                        self.eat_history.append(0)
                        self.share_history.append(0)

        self.interaction_history.append(interactions)
        if len(self.interaction_history) > 10:
            self.interaction_history.pop(0)

        self.energy = min(300, self.energy)
        self.energy_history.append(self.energy)
        if len(self.energy_history) > 10:
            self.energy_history.pop(0)

    def eat(self, food, per_ud_events=None, ud=None):
        """
        Eat nearby food, gaining energy. Append food-eaten events to per_ud_events.
        """
        if self.dead:
            return

        for f in food[:]:
            if abs(f[0] - self.x) < self.genome["eat_range"] and abs(f[1] - self.y) < self.genome["eat_range"]:
                try:
                    food.remove(f)
                except ValueError:
                    pass
                self.energy += 40
                if per_ud_events is not None and ud is not None:
                    per_ud_events.append(f"UD {ud}: {self.type_} at ({int(self.x)},{int(self.y)}) ate food at ({int(f[0])},{int(f[1])})")
                # record eat history
                self.eat_history.append(1)
                if len(self.eat_history) > 10:
                    self.eat_history.pop(0)
        self.energy = min(300, self.energy)

    def reproduce(self, critters, per_ud_events=None, ud=None):
        """
        Reproduce when conditions met. Child inherits a copy of the genome.
        """
        if self.dead:
            return

        if len(critters) > 600:
            return
        if self.energy > 30 and random.random() < self.genome["repro_chance"]:
            child_genome = self.genome.copy()
            child = Critter(self.x + random.randint(-10, 10), self.y + random.randint(-10, 10), child_genome)
            critters.append(child)
            self.energy -= 20
            if per_ud_events is not None and ud is not None:
                per_ud_events.append(f"UD {ud}: {self.type_} at ({int(self.x)},{int(self.y)}) reproduced -> child at ({int(child.x)},{int(child.y)})")

    def assign_type(self):
        """
        Assign behavioral type based on recent history (last 10 actions).
        """
        if len(self.eat_history) < 10:
            return

        eat_ratio = sum(self.eat_history[-10:]) / 10
        share_ratio = sum(self.share_history[-10:]) / 10
        move_avg = sum(self.move_history[-10:]) / 10 if self.move_history else 0
        interact_avg = sum(self.interaction_history[-10:]) / 10 if self.interaction_history else 0
        energy_avg = sum(self.energy_history[-10:]) / 10 if self.energy_history else self.energy
        neighbor_avg = sum(self.neighbor_history[-10:]) / 10 if self.neighbor_history else 0

        if eat_ratio > 0.7 and interact_avg < 2:
            self.type_ = "scavenger"
        elif share_ratio > 0.7 and interact_avg > 5:
            self.type_ = "defender"
        elif move_avg > 15 and energy_avg < 100:
            self.type_ = "explorer"
        elif eat_ratio > 0.7:
            self.type_ = "pred-like"
        elif share_ratio > 0.7:
            if energy_avg > 250:
                self.type_ = "giver"
            elif energy_avg < 220:
                self.type_ = "taker"
            else:
                self.type_ = "balancer"
        elif energy_avg > 280 and eat_ratio < 0.2 and share_ratio < 0.2:
            self.type_ = "hoarder"
        elif eat_ratio > 0.3 and share_ratio < 0.1 and energy_avg > 200:
            self.type_ = "parasite"
        elif move_avg > 10 and neighbor_avg < 2:
            self.type_ = "nomad"
        elif interact_avg > 5:
            self.type_ = "socialite"
        else:
            self.type_ = "proto"

    def update(self):
        """
        Update age and check for death conditions.
        """
        if getattr(self, "dead", False):
            return False

        self.age += 1
        if self.age > self.max_age or self.energy <= 0:
            return False
        return True

    def get_grid_pos(self):
        max_gx = max(0, WIDTH // GRID_SIZE - 1)
        max_gy = max(0, HEIGHT // GRID_SIZE - 1)
        gx = min(max(0, int(self.x // GRID_SIZE)), max_gx)
        gy = min(max(0, int(self.y // GRID_SIZE)), max_gy)
        return gx, gy

    def get_zone(self, zones):
        if not zones or not zones[0]:
            return None

        gx, gy = self.get_grid_pos()
        zone_width = len(zones[0])
        zone_height = len(zones)
        cells_per_zone_x = max(1, (WIDTH // GRID_SIZE) // zone_width)
        cells_per_zone_y = max(1, (HEIGHT // GRID_SIZE) // zone_height)
        zx = min(max(0, gx // cells_per_zone_x), zone_width - 1)
        zy = min(max(0, gy // cells_per_zone_y), zone_height - 1)
        return zones[zy][zx]

    def is_drifter(self, critters=None, radius=100):
        """
        Returns True if this critter has fewer than 2 neighbors.
        """
        if critters is None:
            return False
        neighbors = []
        for c in critters:
            if c is self:
                continue
            dx = c.x - self.x
            dy = c.y - self.y
            dist = (dx**2 + dy**2) ** 0.5
            if dist <= radius:
                neighbors.append(c)
        return len(neighbors) < 2
