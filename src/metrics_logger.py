import logging
import os
import csv
from datetime import datetime
from logging.handlers import RotatingFileHandler
from collections import Counter

def setup_logger(log_dir="logs", max_bytes=10485760, backup_count=5):
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"run_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log")
    
    logger = logging.getLogger("DigiSoupLogger")
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = RotatingFileHandler(log_file, maxBytes=max_bytes, backupCount=backup_count)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    logger.info(f"Logger initialized. Log file: {log_file}")
    return logger


def log_event(logger, message, level="INFO"):
    level = level.upper()
    if level == "DEBUG":
        logger.debug(message)
    elif level == "ERROR":
        logger.error(message)
    elif level == "WARNING":
        logger.warning(message)
    else:
        logger.info(message)


def export_metrics_csv(ud, critters, food, zones, event_log, csv_file):
    """
    Export per-UD metrics to CSV for lab-grade analysis.
    Tracks all critter types, energy, drifters, births/deaths, zone occupancy.
    """
    total_critters = len(critters)
    avg_energy = sum(c.energy for c in critters) / total_critters if total_critters else 0
    
    # Count critter types
    type_counts = Counter(c.type_ for c in critters)
    
    # Count drifters / lone critters
    lone_count = sum(1 for c in critters if len(get_neighbors(c, critters)) < 2)
    
    # Zone distribution
    zone_counter = Counter(z for row in zones for z in row)

    # CSV headers
    headers = [
        "UD","Total_Critters","Avg_Energy","Total_Food","Lone_Critters"
    ] + list(type_counts.keys()) + list(zone_counter.keys()) + ["Random_Events"]

    # CSV row
    row = [
        ud,
        total_critters,
        avg_energy,
        len(food),
        lone_count
    ] + [type_counts.get(t,0) for t in type_counts.keys()] \
      + [zone_counter.get(z,0) for z in zone_counter.keys()] \
      + [len(event_log) if event_log else 0]

    file_exists = os.path.exists(csv_file)
    with open(csv_file, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(headers)
        writer.writerow(row)


def get_neighbors(critter, critters, radius=100):
    neighbors = []
    for c in critters:
        if c != critter:
            dx = c.x - critter.x
            dy = c.y - critter.y
            if (dx**2 + dy**2)**0.5 <= radius:
                neighbors.append(c)
    return neighbors
