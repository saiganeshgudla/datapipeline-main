"""
Pydantic Response Models
========================
Defines typed response schemas for the FastAPI endpoints.
These models ensure consistent API responses and enable
automatic OpenAPI/Swagger documentation.
"""

from pydantic import BaseModel, Field
from typing import Optional


class StockDataPoint(BaseModel):
    """A single stock data point (OHLCV)."""
    symbol: str = Field(..., example="AAPL", description="Stock ticker symbol")
    timestamp: str = Field(..., example="2026-02-17 16:00:00", description="Data timestamp")
    open: float = Field(..., example=150.25, description="Opening price")
    high: float = Field(..., example=152.00, description="Highest price")
    low: float = Field(..., example=149.50, description="Lowest price")
    close: float = Field(..., example=151.75, description="Closing price")
    volume: int = Field(..., example=1234567, description="Trading volume")
    ingested_at: Optional[str] = Field(None, description="When this record was ingested")


class AnalyticsDataPoint(BaseModel):
    """A stock data point with analytics calculations."""
    symbol: str = Field(..., example="AAPL")
    timestamp: str = Field(..., example="2026-02-17 16:00:00")
    open: float = Field(..., example=150.25)
    high: float = Field(..., example=152.00)
    low: float = Field(..., example=149.50)
    close: float = Field(..., example=151.75)
    volume: int = Field(..., example=1234567)
    sma_5: Optional[float] = Field(None, example=151.20, description="5-period Simple Moving Average")
    pct_change: Optional[float] = Field(None, example=1.25, description="Percentage change from previous period")
    volume_sma: Optional[float] = Field(None, example=1100000, description="Volume moving average")
    volume_ratio: Optional[float] = Field(None, example=1.12, description="Current volume / average volume")
    volume_trend: Optional[str] = Field(None, example="above_average", description="Volume trend classification")


class StockDataResponse(BaseModel):
    """Response containing a list of stock data points."""
    symbol: str
    count: int
    data: list[StockDataPoint]


class AnalyticsResponse(BaseModel):
    """Response containing analytics data."""
    symbol: str
    count: int
    data: list[AnalyticsDataPoint]


class HealthResponse(BaseModel):
    """API health check response."""
    status: str = Field(..., example="healthy")
    timestamp: str = Field(..., example="2026-02-17T16:00:00")
    symbols_tracked: list[str] = Field(..., example=["AAPL", "TSLA"])
    data_directory: str


class PipelineStatusResponse(BaseModel):
    """Pipeline execution status response."""
    status: str
    message: str
    details: Optional[dict] = None


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: str
