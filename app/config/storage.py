"""
JSON Storage Manager
====================
Handles date-partitioned local JSON file storage.

Design Decision: Instead of a single massive JSON file, data is organized as:
    data/raw/{SYMBOL}/{YYYY-MM-DD}.json
    data/processed/{SYMBOL}/{YYYY-MM-DD}.json

Benefits:
    - Each day is a separate file (no unbounded growth)
    - Fast deduplication within a small daily file
    - Easy cleanup — delete old date files
    - Fully portable — just copy the data/ folder
"""

import json
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Optional

from app.config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR

logger = logging.getLogger(__name__)


class JSONStorage:
    """
    Manages reading and writing of date-partitioned JSON files.
    
    Each file contains a JSON array of records for a single symbol on a single day.
    Records are deduplicated by their 'timestamp' field to prevent duplicate inserts.
    """

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def _get_file_path(self, symbol: str, target_date: date) -> Path:
        """Get the file path for a symbol on a specific date."""
        return self.base_dir / symbol.upper() / f"{target_date.isoformat()}.json"

    def _ensure_directory(self, file_path: Path) -> None:
        """Create parent directories if they don't exist."""
        file_path.parent.mkdir(parents=True, exist_ok=True)

    def read_daily(self, symbol: str, target_date: Optional[date] = None) -> list[dict]:
        """
        Read all records for a symbol on a given date.
        
        Args:
            symbol: Stock ticker symbol (e.g., 'AAPL')
            target_date: Date to read. Defaults to today.
            
        Returns:
            List of record dictionaries. Empty list if file doesn't exist.
        """
        if target_date is None:
            target_date = date.today()

        file_path = self._get_file_path(symbol, target_date)

        if not file_path.exists():
            return []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading {file_path}: {e}")
            return []

    def write_daily(self, symbol: str, records: list[dict], target_date: Optional[date] = None) -> None:
        """
        Write records to a daily file, completely replacing existing content.
        
        Args:
            symbol: Stock ticker symbol
            records: List of record dictionaries to write
            target_date: Date for the file. Defaults to today.
        """
        if target_date is None:
            target_date = date.today()

        file_path = self._get_file_path(symbol, target_date)
        self._ensure_directory(file_path)

        # Atomic write: write to temp file first, then rename
        # This prevents data corruption if the process is interrupted mid-write
        temp_path = file_path.with_suffix(".tmp")
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, default=str)
            temp_path.replace(file_path)
            logger.info(f"Wrote {len(records)} records to {file_path}")
        except IOError as e:
            logger.error(f"Error writing {file_path}: {e}")
            if temp_path.exists():
                temp_path.unlink()
            raise

    def append_records(
        self,
        symbol: str,
        new_records: list[dict],
        target_date: Optional[date] = None,
        dedup_key: str = "timestamp",
    ) -> int:
        """
        Append new records to a daily file, deduplicating by a key field.
        
        This is the primary method used by the ingestion layer. It:
        1. Reads existing records for the day
        2. Filters out duplicates based on the dedup_key
        3. Combines and writes all records back
        
        Args:
            symbol: Stock ticker symbol
            new_records: New records to append
            target_date: Date for the file. Defaults to today.
            dedup_key: Field name used for deduplication (default: 'timestamp')
            
        Returns:
            Number of new (non-duplicate) records actually added.
        """
        if target_date is None:
            target_date = date.today()

        # Read existing records
        existing = self.read_daily(symbol, target_date)
        existing_keys = {r.get(dedup_key) for r in existing}

        # Filter out duplicates
        unique_new = [r for r in new_records if r.get(dedup_key) not in existing_keys]

        if not unique_new:
            logger.info(f"No new records for {symbol} on {target_date} (all duplicates)")
            return 0

        # Combine and write
        combined = existing + unique_new
        self.write_daily(symbol, combined, target_date)
        logger.info(f"Appended {len(unique_new)} new records for {symbol} on {target_date}")
        return len(unique_new)

    def get_latest_records(self, symbol: str, n: int = 20) -> list[dict]:
        """
        Get the most recent N records for a symbol, searching backwards from today.
        Useful for the API layer to return recent data.
        
        Args:
            symbol: Stock ticker symbol
            n: Number of records to return
            
        Returns:
            List of the most recent records, sorted by timestamp descending.
        """
        records = []
        current_date = date.today()

        # Search backwards up to 30 days to find enough records
        for days_back in range(30):
            check_date = date.fromordinal(current_date.toordinal() - days_back)
            daily_records = self.read_daily(symbol, check_date)
            records.extend(daily_records)
            if len(records) >= n:
                break

        # Sort by timestamp descending and return top N
        records.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
        return records[:n]

    def list_symbols(self) -> list[str]:
        """List all symbols that have data stored."""
        if not self.base_dir.exists():
            return []
        return [
            d.name for d in self.base_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ]

    def list_dates(self, symbol: str) -> list[str]:
        """List all dates that have data for a symbol."""
        symbol_dir = self.base_dir / symbol.upper()
        if not symbol_dir.exists():
            return []
        return sorted([
            f.stem for f in symbol_dir.glob("*.json")
        ])


# ──────────────────────────────────────────────
# Pre-configured storage instances
# ──────────────────────────────────────────────
raw_storage = JSONStorage(RAW_DATA_DIR)
processed_storage = JSONStorage(PROCESSED_DATA_DIR)
