"""
Logging utility for CGT Multi-Agent Pipeline.
Configures structured file and console logging across all agents and modules.
"""

import os
import logging
from datetime import datetime
from config import settings

def get_logger(name: str) -> logging.Logger:
    """
    Returns a structured logger configured for both console and file output.
    Format: [TIMESTAMP] [LEVEL] [AGENT_NAME] message
    """
    logger = logging.getLogger(name)
    
    # If the logger is already configured, don't add handlers again
    if logger.handlers:
        return logger

    # Set log level from central settings
    log_level_name = getattr(settings, 'LOG_LEVEL', 'INFO').upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    logger.setLevel(log_level)
    
    # Prevent duplicate logging to root handlers if any
    logger.propagate = False

    # Create export directory if it doesn't exist
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)

    # Formatter matching: [TIMESTAMP] [LEVEL] [AGENT_NAME] message
    # To cleanly show agent names, we extract the module path or class name
    formatter = logging.Formatter(
        fmt='[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console stream handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (daily log file)
    current_date = datetime.now().strftime('%Y-%m-%d')
    log_file_path = os.path.join(export_dir, f'pipeline_{current_date}.log')
    
    try:
        file_handler = logging.FileHandler(log_file_path, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        # Fallback if file logging fails (e.g., permissions issue)
        console_handler.stream.write(f"[WARNING] Could not create file handler: {str(e)}\n")

    return logger
