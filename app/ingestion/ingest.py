"""
Ingestion Orchestrator
======================
Coordinates data ingestion from Polygon.io (via MassiveClient).
"""

import logging
from datetime import datetime

from app.ingestion.massive_client import (
    MassiveClient,
    RateLimitExceeded,
    APIError,
)
from app.config.storage import raw_storage
from app.config.settings import STOCK_SYMBOLS, INTRADAY_INTERVAL

logger = logging.getLogger(__name__)


def _parse_time_series(raw_response: dict, symbol: str) -> list[dict]:
    """
    Parse generic or Polygon.io API response.
    
    Polygon Format:
    {
        "ticker": "AAPL",
        "results": [
            {"v": 1234, "vw": 150.1, "o": 150.0, "c": 150.5, "h": 151.0, "l": 149.5, "t": 1676640000000, "n": 100},
            ...
        ]
    }
    """
    records = []
    
    # Check for 'results' key (Polygon)
    results = raw_response.get("results")
    if results is None:
        # Fallback for other formats (list directly, or 'data' key)
        if isinstance(raw_response, list):
            results = raw_response
        elif "data" in raw_response:
            results = raw_response["data"]
            
    if not results:
        # Check if status was OK but just no data
        if raw_response.get("status") == "OK" and raw_response.get("resultsCount") == 0:
            logger.info(f"API returned OK but no results for {symbol} (market closed or no data in range)")
        else:
            logger.warning(f"Unexpected/Empty response for {symbol}: {raw_response}")
        return []

    ingested_at = datetime.utcnow().isoformat()

    for item in results:
        try:
            # Handle Polygon's compact keys (t, o, h, l, c, v)
            # OR generic verbose keys (timestamp, open, high, low, close, volume)
            
            # Timestamp handling
            ts = item.get("t") or item.get("timestamp") or item.get("date")
            if not ts:
                continue

            # Convert Polygon's ms timestamp to ISO string
            if isinstance(ts, (int, float)) and ts > 1000000000000: # millis
                dt_obj = datetime.utcfromtimestamp(ts / 1000.0)
                timestamp_str = dt_obj.strftime("%Y-%m-%d %H:%M:%S")
            else:
                timestamp_str = str(ts)

            record = {
                "symbol": symbol.upper(),
                "timestamp": timestamp_str,
                "open": float(item.get("o") or item.get("open", 0)),
                "high": float(item.get("h") or item.get("high", 0)),
                "low": float(item.get("l") or item.get("low", 0)),
                "close": float(item.get("c") or item.get("close", 0)),
                "volume": int(item.get("v") or item.get("volume", 0)),
                "ingested_at": ingested_at,
            }
            records.append(record)
        except (ValueError, TypeError) as e:
            # logger.warning(f"Skipping malformed item: {e}")
            continue

    # Sort by timestamp ascending
    records.sort(key=lambda r: r["timestamp"])
    return records


def run_ingestion(symbols: list[str] | None = None) -> dict:
    """Run ingestion for all symbols."""
    if symbols is None:
        symbols = STOCK_SYMBOLS

    client = MassiveClient()
    summary = {
        "symbols_processed": 0,
        "symbols_failed": 0,
        "total_new_records": 0,
        "details": {},
    }

    logger.info(f"Starting ingestion for {len(symbols)} symbol(s): {', '.join(symbols)}")

    for symbol in symbols:
        try:
            raw_response = client.fetch_intraday(symbol, interval=INTRADAY_INTERVAL)
            records = _parse_time_series(raw_response, symbol)

            if not records:
                logger.warning(f"No records parsed for {symbol}")
                summary["details"][symbol] = 0
                summary["symbols_processed"] += 1
                continue

            new_count = raw_storage.append_records(symbol, records)
            summary["details"][symbol] = new_count
            summary["total_new_records"] += new_count
            summary["symbols_processed"] += 1

            logger.info(f"+ {symbol}: {new_count} new records stored")

        except Exception as e:
            logger.exception(f"✗ {symbol}: Failed — {e}")
            summary["symbols_failed"] += 1
            summary["details"][symbol] = str(e)

    return summary
