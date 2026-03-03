#!/usr/bin/env python3
"""
src/logger.py
Lab-grade logger with rotating file handler, JSON-structured event logging helpers,
and a comprehensive summary routine. Designed to be imported by simulation.py.
"""

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from collections import Counter
import json

def setup_logger(log_dir="logs", max_bytes=10*1024*1024, backup_count=5):
    """
    Create/return a configured logger that logs to a timestamped rotating file and console.
    Returns the logger instance.
    """
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"run_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log")

    logger = logging.getLogger("DigiSoupLogger")
    logger.setLevel(logging.INFO)

    # Prevent duplicate handlers if called multiple times in the same process
    if not logger.handlers:
        # Rotating file handler
        handler = RotatingFileHandler(log_file, maxBytes=max_bytes, backupCount=backup_count)
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        # Console handler (DEBUG level) for interactive runs
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    logger.info(f"Logger initialized. Log file: {log_file}")
    return logger


def log_event(logger, ud, event_type, details):
    """
    Logs a structured event in JSON format for easy parsing.
    Example details: {"type":"storm","count":10,"zone":"3,1"}
    """
    timestamp = datetime.now().isoformat()
    log_entry = {"timestamp": timestamp, "ud": ud, "event_type": event_type, "details": details}
    try:
        logger.info(json.dumps(log_entry))
    except Exception:
        # fallback to plain string if serialization fails
        logger.info(f"{timestamp} UD:{ud} {event_type} {details}")


def log_summary(logger, ud, critters, food):
    """
    Log a compact UD summary as a JSON-like object (useful for automated parsing).
    """
    try:
        type_counter = Counter(getattr(c, "type_", "proto") for c in critters)
        total_critters = len(critters)
        total_food = len(food)
        summary = {
            "ud": ud,
            "total_critters": total_critters,
            "total_food": total_food,
            "type_counts": dict(type_counter)
        }
        logger.info(json.dumps({"summary": summary}))
    except Exception as e:
        logger.exception(f"Failed to log summary at UD {ud}: {e}")


def log_comprehensive_summary(logger, critters, food, zones, event_log=None):
    """
    Log an end-of-run human-readable and machine friendly comprehensive summary.
    """
    logger.info("\n=== DigiSoup Lab-Grade Comprehensive Summary ===")
    total_critters = len(critters)
    total_food = len(food)
    avg_energy = sum(getattr(c, "energy", 0) for c in critters) / total_critters if total_critters else 0.0

    logger.info(f"Total Critters: {total_critters}, Average Energy: {avg_energy:.2f}")

    type_counter = Counter(getattr(c, "type_", "proto") for c in critters)
    for t, count in type_counter.items():
        pct = (count / total_critters * 100) if total_critters else 0.0
        logger.info(f"Type {t}: {count} ({pct:.1f}%)")

    if event_log:
        logger.info("Random events during run (recent):")
        for ev in event_log[-200:]:
            logger.info(f"  - {ev}")

    # Lone/drifter critters (uses get_neighbors helper)
    try:
        lone_count = sum(1 for c in critters if len(get_neighbors(c, critters)) < 2)
    except Exception:
        lone_count = 0
    logger.info(f"Lone / drifter critters (<2 neighbors): {lone_count}")

    logger.info(f"Total food items: {total_food}")
    try:
        zone_counter = Counter(z for row in zones for z in row)
        for z, count in zone_counter.items():
            logger.info(f"Zone '{z}': {count}")
    except Exception:
        logger.info("Zone distribution: unavailable")

    # emergent heuristics
    if total_critters > 0:
        predator_ratio = type_counter.get("pred-like", 0) / total_critters
        giver_ratio = type_counter.get("giver", 0) / total_critters
        if predator_ratio > 0.3:
            logger.info("Emergent Pattern: Pred-like critters dominate.")
        if giver_ratio > 0.2:
            logger.info("Emergent Pattern: Givers cluster near food-rich zones.")


def get_neighbors(critter, critters, radius=100):
    """Return list of neighbors within radius."""
    neighbors = []
    for c in critters:
        if c is critter:
            continue
        try:
            dx = c.x - critter.x
            dy = c.y - critter.y
            dist = (dx**2 + dy**2) ** 0.5
            if dist <= radius:
                neighbors.append(c)
        except Exception:
            continue
    return neighbors
