import json
import os
from src.simulation import run_simulation
from src.utils import load_config
from src.logger import setup_logger
from datetime import datetime

def main():
    """
    Main entry point for the DigiSoup simulation.
    Loads configuration, sets up logging, and runs the simulation with the specified parameters.
    """
    # Load configuration
    config_path = "configs/default_config.json"
    try:
        config = load_config(config_path)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error loading config: {str(e)}")
        return

    # Set up logging
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"run_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log")
    logger = setup_logger(log_file)

    # Set random seed for reproducibility
    random_seed = config.get("random_seed", 42)
    import random
    random.seed(random_seed)

    # Run simulation with config parameters
    logger.info(f"Starting DigiSoup simulation with config: {json.dumps(config)}")
    run_simulation()  # Currently uses hardcoded constants; to be updated with config integration

    logger.info(f"Simulation completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S AEDT')}")

if __name__ == "__main__":
    main()