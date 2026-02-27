"""
API Routes
==========
Defines all REST API endpoints for the stock data pipeline.

Endpoints:
    GET /api/v1/stocks/{symbol}/latest     — Latest raw stock data
    GET /api/v1/stocks/{symbol}/analytics  — Processed analytics data
    GET /api/v1/stocks/{symbol}/dates      — Available dates for a symbol
    GET /api/v1/symbols                    — List all tracked symbols
    GET /api/v1/health                     — Health check
    POST /api/v1/pipeline/run              — Trigger pipeline manually
"""

import logging
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.api.models import (
    StockDataResponse,
    AnalyticsResponse,
    HealthResponse,
    PipelineStatusResponse,
    ErrorResponse,
)
from app.config.storage import raw_storage, processed_storage
from app.config.settings import STOCK_SYMBOLS, DATA_DIR

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Stock Data Pipeline"])


@router.get(
    "/stocks/{symbol}/latest",
    response_model=StockDataResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Get latest raw stock data",
    description="Returns the most recent raw OHLCV data points for a stock symbol.",
)
async def get_latest_stock_data(
    symbol: str,
    limit: int = Query(default=20, ge=1, le=100, description="Number of records to return"),
    target_date: Optional[str] = Query(
        default=None,
        description="Specific date (YYYY-MM-DD). Defaults to today.",
    ),
):
    """Fetch latest raw stock data for a symbol."""
    symbol = symbol.upper()

    if target_date:
        try:
            dt = date.fromisoformat(target_date)
            records = raw_storage.read_daily(symbol, dt)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {target_date}. Use YYYY-MM-DD.")
    else:
        # Get most recent records across days
        records = raw_storage.get_latest_records(symbol, n=limit)

    if not records:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for symbol '{symbol}'. "
            f"Run the pipeline first: python run_pipeline.py --symbols {symbol}",
        )

    # Apply limit
    records = records[:limit]

    return StockDataResponse(
        symbol=symbol,
        count=len(records),
        data=records,
    )


@router.get(
    "/stocks/{symbol}/analytics",
    response_model=AnalyticsResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Get processed analytics data",
    description="Returns stock data with computed analytics: SMA-5, percentage change, and volume trend.",
)
async def get_analytics_data(
    symbol: str,
    limit: int = Query(default=20, ge=1, le=100, description="Number of records to return"),
    target_date: Optional[str] = Query(
        default=None,
        description="Specific date (YYYY-MM-DD). Defaults to today.",
    ),
):
    """Fetch processed analytics for a symbol."""
    symbol = symbol.upper()

    if target_date:
        try:
            dt = date.fromisoformat(target_date)
            records = processed_storage.read_daily(symbol, dt)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {target_date}. Use YYYY-MM-DD.")
    else:
        records = processed_storage.get_latest_records(symbol, n=limit)

    if not records:
        raise HTTPException(
            status_code=404,
            detail=f"No analytics data found for symbol '{symbol}'. "
            f"Run the pipeline first: python run_pipeline.py --symbols {symbol}",
        )

    records = records[:limit]

    return AnalyticsResponse(
        symbol=symbol,
        count=len(records),
        data=records,
    )


@router.get(
    "/stocks/{symbol}/dates",
    summary="List available dates",
    description="Returns a list of dates for which data exists for a symbol.",
)
async def get_available_dates(symbol: str):
    """List dates that have data for a symbol."""
    symbol = symbol.upper()
    raw_dates = raw_storage.list_dates(symbol)
    processed_dates = processed_storage.list_dates(symbol)

    if not raw_dates and not processed_dates:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for symbol '{symbol}'.",
        )

    return {
        "symbol": symbol,
        "raw_data_dates": raw_dates,
        "processed_data_dates": processed_dates,
    }


@router.get(
    "/symbols",
    summary="List tracked symbols",
    description="Returns all symbols that have stored data.",
)
async def list_symbols():
    """List all symbols with stored data."""
    raw_symbols = raw_storage.list_symbols()
    processed_symbols = processed_storage.list_symbols()
    all_symbols = sorted(set(raw_symbols + processed_symbols))

    return {
        "configured_symbols": STOCK_SYMBOLS,
        "symbols_with_data": all_symbols,
        "count": len(all_symbols),
    }


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns API health status, tracked symbols, and data directory info.",
)
async def health_check():
    """API health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        symbols_tracked=STOCK_SYMBOLS,
        data_directory=str(DATA_DIR),
    )


@router.post(
    "/pipeline/run",
    response_model=PipelineStatusResponse,
    summary="Trigger pipeline run",
    description="Manually trigger the ingestion and processing pipeline.",
)
async def trigger_pipeline(
    symbols: Optional[list[str]] = Query(
        default=None,
        description="Symbols to process. Defaults to configured symbols.",
    ),
):
    """
    Trigger a pipeline run manually via API.
    
    Note: This runs synchronously and may take a while due to rate limiting.
    For production, consider using a background task queue.
    """
    from app.ingestion.ingest import run_ingestion
    from app.processing.process import run_processing

    target_symbols = [s.upper() for s in symbols] if symbols else STOCK_SYMBOLS

    try:
        logger.info(f"Pipeline triggered via API for: {target_symbols}")

        # Run ingestion
        ingest_result = run_ingestion(target_symbols)

        # Run processing
        process_result = run_processing(target_symbols)

        return PipelineStatusResponse(
            status="success",
            message=f"Pipeline completed for {len(target_symbols)} symbol(s)",
            details={
                "ingestion": ingest_result,
                "processing": process_result,
            },
        )

    except Exception as e:
        logger.exception(f"Pipeline run failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {str(e)}",
        )
