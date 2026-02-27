"""
Analytics Calculations
======================
Pure functions for computing stock analytics using Pandas.
Each function takes a DataFrame and returns it with additional computed columns.

All functions are designed to be composable — you can chain them:
    df = calculate_sma(df)
    df = calculate_pct_change(df)
    df = calculate_volume_trend(df)
"""

import logging
import pandas as pd

from app.config.settings import SMA_WINDOW

logger = logging.getLogger(__name__)


def calculate_sma(df: pd.DataFrame, window: int = SMA_WINDOW) -> pd.DataFrame:
    """
    Calculate Simple Moving Average (SMA) on the 'close' price.
    
    SMA smooths out short-term fluctuations and highlights longer-term
    trends. A 5-period SMA averages the last 5 closing prices.
    
    Args:
        df: DataFrame with a 'close' column
        window: Number of periods for the moving average (default: 5)
        
    Returns:
        DataFrame with added 'sma_{window}' column
    """
    column_name = f"sma_{window}"
    df[column_name] = df["close"].rolling(window=window, min_periods=1).mean().round(4)
    logger.debug(f"Calculated {column_name} (window={window})")
    return df


def calculate_pct_change(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate percentage change in closing price between consecutive periods.
    
    Formula: ((current_close - previous_close) / previous_close) * 100
    
    A positive value means the price went up; negative means it went down.
    The first row will have NaN since there's no previous price.
    
    Args:
        df: DataFrame with a 'close' column
        
    Returns:
        DataFrame with added 'pct_change' column (in percentage, e.g., 1.5 = +1.5%)
    """
    df["pct_change"] = df["close"].pct_change().multiply(100).round(4)
    # Fill NaN for the first row with 0
    df["pct_change"] = df["pct_change"].fillna(0)
    logger.debug("Calculated percentage change")
    return df


def calculate_volume_trend(df: pd.DataFrame, window: int = SMA_WINDOW) -> pd.DataFrame:
    """
    Calculate volume trend by comparing current volume to its moving average.
    
    The 'volume_trend' column indicates whether current volume is above or
    below the rolling average:
        - 'above_average': Current volume > SMA of volume (higher interest)
        - 'below_average': Current volume <= SMA of volume (lower interest)
        - 'insufficient_data': Not enough data points yet
    
    A 'volume_ratio' column shows the ratio (e.g., 1.5 means 50% above average).
    
    Args:
        df: DataFrame with a 'volume' column
        window: Number of periods for the volume SMA
        
    Returns:
        DataFrame with added 'volume_sma', 'volume_ratio', and 'volume_trend' columns
    """
    df["volume_sma"] = df["volume"].rolling(window=window, min_periods=1).mean().round(0)

    # Calculate ratio: current volume / average volume
    df["volume_ratio"] = (df["volume"] / df["volume_sma"]).round(4)
    df["volume_ratio"] = df["volume_ratio"].fillna(1.0)

    # Classify trend
    df["volume_trend"] = df.apply(
        lambda row: (
            "above_average" if row["volume"] > row["volume_sma"]
            else "below_average"
        ),
        axis=1,
    )

    logger.debug(f"Calculated volume trend (window={window})")
    return df


def run_analytics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run all analytics calculations on a DataFrame.
    
    This is the main entry point — applies SMA, percentage change,
    and volume trend in sequence.
    
    Args:
        df: DataFrame with columns: timestamp, open, high, low, close, volume
        
    Returns:
        DataFrame with all analytics columns added
    """
    if df.empty:
        logger.warning("Empty DataFrame passed to analytics — skipping")
        return df

    logger.info(f"Running analytics on {len(df)} records")
    df = calculate_sma(df)
    df = calculate_pct_change(df)
    df = calculate_volume_trend(df)
    logger.info("Analytics calculations complete")
    return df
