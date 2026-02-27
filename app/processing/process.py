"""
Processing Orchestrator
=======================
Reads raw stock data from JSON storage, runs analytics calculations
using Pandas, and stores the processed results.

This script is designed to run after the ingestion step, typically
in the same pipeline invocation:
    1. ingest.py  → fetches and stores raw data
    2. process.py → reads raw data, computes analytics, stores processed data
"""

import logging
from datetime import date

import pandas as pd

from app.config.storage import raw_storage, processed_storage
from app.config.settings import STOCK_SYMBOLS
from app.processing.analytics import run_analytics

logger = logging.getLogger(__name__)


def _records_to_dataframe(records: list[dict]) -> pd.DataFrame:
    """
    Convert a list of record dicts to a Pandas DataFrame.
    
    Ensures proper data types and sorting by timestamp.
    """
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)

    # Ensure numeric types (raw JSON stores everything as float/int already,
    # but this is a safety net)
    numeric_cols = ["open", "high", "low", "close", "volume"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Sort by timestamp ascending for correct analytics calculations
    if "timestamp" in df.columns:
        df = df.sort_values("timestamp").reset_index(drop=True)

    return df


def _dataframe_to_records(df: pd.DataFrame) -> list[dict]:
    """
    Convert a Pandas DataFrame back to a list of dicts for JSON storage.
    Handles NaN values by converting them to None.
    """
    # Replace NaN with None for clean JSON serialization
    df = df.where(pd.notnull(df), None)
    return df.to_dict(orient="records")


def process_symbol(symbol: str, target_date: date | None = None) -> int:
    """
    Process raw data for a single symbol on a given date.
    
    Steps:
    1. Read raw records from JSON storage
    2. Convert to Pandas DataFrame
    3. Run analytics (SMA, % change, volume trend)
    4. Store processed results
    
    Args:
        symbol: Stock ticker symbol
        target_date: Date to process. Defaults to today.
        
    Returns:
        Number of processed records stored.
    """
    if target_date is None:
        target_date = date.today()

    logger.info(f"Processing {symbol} for {target_date}")

    # Step 1: Read raw data
    raw_records = raw_storage.read_daily(symbol, target_date)

    if not raw_records:
        logger.warning(f"No raw data found for {symbol} on {target_date}")
        return 0

    # Step 2: Convert to DataFrame
    df = _records_to_dataframe(raw_records)
    logger.info(f"Loaded {len(df)} raw records for {symbol}")

    # Step 3: Run analytics
    df = run_analytics(df)

    # Step 4: Store processed results
    processed_records = _dataframe_to_records(df)
    processed_storage.write_daily(symbol, processed_records, target_date)

    logger.info(f"+ Stored {len(processed_records)} processed records for {symbol}")
    return len(processed_records)


def run_processing(symbols: list[str] | None = None) -> dict:
    """
    Run processing for all configured symbols.
    
    Args:
        symbols: List of stock ticker symbols. Defaults to settings.STOCK_SYMBOLS.
        
    Returns:
        Summary dict:
        {
            "symbols_processed": 2,
            "symbols_failed": 0,
            "total_records": 45,
            "details": {"AAPL": 23, "TSLA": 22}
        }
    """
    if symbols is None:
        symbols = STOCK_SYMBOLS

    summary = {
        "symbols_processed": 0,
        "symbols_failed": 0,
        "total_records": 0,
        "details": {},
    }

    logger.info(f"Starting processing for {len(symbols)} symbol(s): {', '.join(symbols)}")

    for symbol in symbols:
        try:
            count = process_symbol(symbol)
            summary["details"][symbol] = count
            summary["total_records"] += count
            summary["symbols_processed"] += 1
        except Exception as e:
            logger.exception(f"x Failed to process {symbol}: {e}")
            summary["symbols_failed"] += 1
            summary["details"][symbol] = f"ERROR: {str(e)}"

    logger.info(
        f"Processing complete: {summary['symbols_processed']} processed, "
        f"{summary['symbols_failed']} failed, "
        f"{summary['total_records']} total records"
    )
    return summary
