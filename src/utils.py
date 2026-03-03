import json
import os
import random
from typing import List, Tuple, Dict, Optional
from src.critter import Critter

# Constants (shared with simulation.py)
WIDTH = 2000
HEIGHT = 2000
GRID_SIZE = 100
ZONE_WIDTH = 5
ZONE_HEIGHT = 5

def load_config(config_path: str = "configs/default_config.json") -> Dict:
    """
    Loads the simulation configuration from a JSON file.
    :param config_path: Path to the config JSON file.
    :return: Dictionary of config parameters.
    :raises FileNotFoundError: If the config file does not exist.
    :raises ValueError: If the JSON is invalid or missing keys.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found at {config_path}")
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        # Validate required keys
        required_keys = ["width", "height", "max_ud", "population_cap", "mutation_rate", "log_interval", "random_seed"]
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required config key: {key}")
        return config
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in config file: {str(e)}")

def get_zone(x: int, y: int, zones: List[List[str]]) -> str:
    """
    Determines the environmental zone based on coordinates.
    :param x: X-coordinate.
    :param y: Y-coordinate.
    :param zones: 2D list of zone types.
    :return: Zone type ("hot", "cold", "fertile").
    """
    zx = int(x // (WIDTH / ZONE_WIDTH))
    zy = int(y // (HEIGHT / ZONE_HEIGHT))
    zx = max(0, min(ZONE_WIDTH - 1, zx))
    zy = max(0, min(ZONE_HEIGHT - 1, zy))
    return zones[zy][zx]

def get_grid_pos(x: int, y: int) -> Tuple[int, int]:
    """
    Computes the grid position for spatial partitioning.
    :param x: X-coordinate.
    :param y: Y-coordinate.
    :return: Tuple (gx, gy).
    """
    gx = int(x // GRID_SIZE)
    gy = int(y // GRID_SIZE)
    gx = max(0, min((WIDTH // GRID_SIZE) - 1, gx))
    gy = max(0, min((HEIGHT // GRID_SIZE) - 1, gy))
    return gx, gy

def initialize_zones(seed: Optional[int] = None) -> List[List[str]]:
    """
    Initializes a 5x5 grid of random environmental zones.
    :param seed: Optional random seed for reproducibility.
    :return: 2D list of zones.
    """
    if seed is not None:
        random.seed(seed)
    return [[random.choice(["hot", "cold", "fertile"]) for _ in range(ZONE_WIDTH)] for _ in range(ZONE_HEIGHT)]

def count_types(critters: List[Critter]) -> Dict[str, int]:
    """
    Counts the number of each critter type in the population.
    :param critters: List of Critter instances.
    :return: Dictionary with type counts.
    """
    type_counts = {
        "proto": 0, "pred-like": 0, "giver": 0, "taker": 0, "balancer": 0,
        "hoarder": 0, "parasite": 0, "nomad": 0, "socialite": 0,
        "scavenger": 0, "defender": 0, "explorer": 0
    }
    for c in critters:
        if c.type_ in type_counts:
            type_counts[c.type_] += 1
        else:
            type_counts["proto"] += 1  # Fallback to proto if unknown
    return type_counts

def export_metrics(ud: int, critters: List[Critter], food: List[Tuple[int, int]], data_dir: str = "data") -> None:
    """
    Exports simulation metrics to a CSV file (appends if exists).
    :param ud: Current UD.
    :param critters: List of Critter instances.
    :param food: List of food positions.
    :param data_dir: Directory for data exports.
    """
    os.makedirs(data_dir, exist_ok=True)
    csv_file = os.path.join(data_dir, "metrics.csv")
    type_counts = count_types(critters)
    total_critters = len(critters)
    total_food = len(food)
    avg_energy = sum(c.energy for c in critters) / total_critters if total_critters > 0 else 0

    header = ("UD,Total_Critters,Avg_Energy,Total_Food,"
              "Proto,Pred-like,Giver,Taker,Balancer,Hoarder,Parasite,Nomad,Socialite,Scavenger,Defender,Explorer\n")
    row = (f"{ud},{total_critters},{avg_energy:.2f},{total_food},"
           f"{type_counts['proto']},{type_counts['pred-like']},{type_counts['giver']},{type_counts['taker']},{type_counts['balancer']},"
           f"{type_counts['hoarder']},{type_counts['parasite']},{type_counts['nomad']},{type_counts['socialite']},{type_counts['scavenger']},"
           f"{type_counts['defender']},{type_counts['explorer']}\n")

    if not os.path.exists(csv_file):
        with open(csv_file, "w") as f:
            f.write(header)
    with open(csv_file, "a") as f:
        f.write(row)
