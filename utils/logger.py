import logging
import os
from pathlib import Path

def setup_logging(config):
    """
    Set up logging configuration
    
    Args:
        config (dict): Logging configuration from config.yaml
    """
    # Create logs directory if it doesn't exist
    log_file = config.get('file', 'logs/ship_routing.log')
    Path(os.path.dirname(log_file)).mkdir(parents=True, exist_ok=True)
    
    # Set up logging format
    log_format = config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    log_level = getattr(logging, config.get('level', 'INFO'))
    
    # Configure logging
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()  # Also log to console
        ]
    )
    
    # Test logging setup
    logging.info('Logging system initialized')