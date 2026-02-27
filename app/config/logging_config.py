"""
Logging Configuration
=====================
Sets up structured logging with both console and rotating file handlers.
Logs are written to logs/pipeline.log with automatic rotation at 5MB.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.config.settings import LOG_DIR


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure application-wide logging.
    
    - Console handler: shows INFO and above with concise format
    - File handler: shows DEBUG and above with detailed format + rotation
    
    Args:
        level: Root logger level (default: INFO)
    """
    # Ensure log directory exists
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / "pipeline.log"

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Prevent duplicate handlers if setup_logging is called multiple times
    if root_logger.handlers:
        return

    # ── Console Handler ──────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    console_handler.setFormatter(console_format)

    # ── File Handler (Rotating) ──────────────────
    # Rotates at 5MB, keeps 3 backup files
    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(funcName)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_format)

    # Attach handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    logging.info("Logging initialized — console + file (%s)", log_file)
