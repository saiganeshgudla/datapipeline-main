"""
Pipeline Entry Point
====================
CLI script that runs the full pipeline: ingestion → processing.

Usage:
    python run_pipeline.py                          # Run once
    python run_pipeline.py --loop                   # Run continuously (every 5 mins)
    python run_pipeline.py --symbols AAPL TSLA      # Override symbols
    python run_pipeline.py --skip-processing
"""

import argparse
import sys
import time
import logging
from datetime import datetime

from app.config.logging_config import setup_logging
from app.config.settings import STOCK_SYMBOLS, validate_settings
from app.ingestion.ingest import run_ingestion
from app.processing.process import run_processing

logger = logging.getLogger(__name__)

LOOP_INTERVAL_SECONDS = 300  # 5 minutes


def run_pipeline_once(symbols: list[str], skip_processing: bool) -> None:
    """Execute a single run of the pipeline."""
    start_time = time.time()
    logger.info("=" * 60)
    logger.info(f"Stock Data Pipeline — Started at {datetime.now().isoformat()}")
    logger.info(f"Symbols: {', '.join(symbols)}")
    logger.info("=" * 60)

    # ── Step 1: Ingestion ──
    logger.info("--- STEP 1: INGESTION ---")
    ingest_result = run_ingestion(symbols)

    # ── Step 2: Processing ──
    if not skip_processing:
        logger.info("--- STEP 2: PROCESSING ---")
        process_result = run_processing(symbols)
    else:
        logger.info("--- STEP 2: PROCESSING (SKIPPED) ---")
        process_result = {"skipped": True}

    # ── Summary ──
    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info(f"Pipeline completed in {elapsed:.2f}s")
    logger.info(f"Ingestion: {ingest_result}")
    logger.info(f"Processing: {process_result}")
    logger.info("=" * 60)


def main():
    """Main entry point for the data pipeline."""
    # ── Parse CLI Arguments ──
    parser = argparse.ArgumentParser(
        description="Stock Data Pipeline — Fetch, process, and store stock data.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_pipeline.py                        # Run once
  python run_pipeline.py --loop                 # Run continuously every 5 mins
  python run_pipeline.py --symbols AAPL TSLA
        """,
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=None,
        help="Stock symbols to fetch (overrides .env)",
    )
    parser.add_argument(
        "--skip-processing",
        action="store_true",
        help="Skip the processing/analytics step",
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run continuously in a loop (every 5 minutes)",
    )
    args = parser.parse_args()

    # ── Initialize ──
    setup_logging()
    symbols = [s.upper() for s in args.symbols] if args.symbols else STOCK_SYMBOLS

    # ── Validate Settings ──
    errors = validate_settings()
    if errors:
        for error in errors:
            logger.error(f"Configuration error: {error}")
        logger.error("Fix the above errors in your .env file and try again.")
        sys.exit(1)

    # ── Execution Loop ──
    if args.loop:
        logger.info(f"Starting continuous mode. Pipeline will run every {LOOP_INTERVAL_SECONDS} seconds.")
        try:
            while True:
                run_pipeline_once(symbols, args.skip_processing)
                logger.info(f"Sleeping for {LOOP_INTERVAL_SECONDS} seconds...")
                time.sleep(LOOP_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            logger.info("Loop interrupted by user. Exiting.")
            sys.exit(0)
    else:
        run_pipeline_once(symbols, args.skip_processing)


if __name__ == "__main__":
    main()
