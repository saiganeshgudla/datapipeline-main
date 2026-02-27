"""
Application Settings
====================
Centralized configuration using environment variables.
All sensitive values (API keys) are loaded from .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ──────────────────────────────────────────────
# Project Paths
# ──────────────────────────────────────────────
# All paths are relative to the project root (parent of app/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
LOG_DIR = PROJECT_ROOT / "logs"

# ──────────────────────────────────────────────
# Massive Data API Configuration
# ──────────────────────────────────────────────
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY", "")
# Default to a placeholder; user must set this in .env
MASSIVE_BASE_URL = os.getenv("MASSIVE_BASE_URL", "https://api.massive-data-provider.com/v1")

# Symbols to track — comma-separated in .env, e.g. "AAPL,TSLA,MSFT"
STOCK_SYMBOLS = [
    s.strip().upper()
    for s in os.getenv("STOCK_SYMBOLS", "AAPL").split(",")
    if s.strip()
]

# Intraday interval: 1min, 5min, 15min, 30min, 60min
INTRADAY_INTERVAL = os.getenv("INTRADAY_INTERVAL", "5min")

# ──────────────────────────────────────────────
# Rate Limiting
# ──────────────────────────────────────────────
# Configure these based on your specific provider's limits
# Default conservative limits:
RATE_LIMIT_PER_MINUTE = 60
RATE_LIMIT_PER_DAY = 1000  # Adjust based on your plan

# Minimum seconds between consecutive API calls
MIN_REQUEST_INTERVAL_SECONDS = 1

# ──────────────────────────────────────────────
# Retry Configuration
# ──────────────────────────────────────────────
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # Exponential backoff: 2^attempt seconds

# ──────────────────────────────────────────────
# FastAPI Configuration
# ──────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# ──────────────────────────────────────────────
# Analytics Configuration
# ──────────────────────────────────────────────
SMA_WINDOW = 5  # Simple Moving Average window size


def validate_settings() -> list[str]:
    """
    Validate critical settings and return a list of errors.
    Returns an empty list if all settings are valid.
    """
    errors = []
    if not MASSIVE_API_KEY:
        errors.append("MASSIVE_API_KEY is not set in environment variables.")
    if not STOCK_SYMBOLS:
        errors.append("STOCK_SYMBOLS is empty. Set at least one symbol.")
    if INTRADAY_INTERVAL not in ("1min", "5min", "15min", "30min", "60min"):
        errors.append(f"Invalid INTRADAY_INTERVAL: {INTRADAY_INTERVAL}")
    return errors
