"""
Massive Data API Client
=======================
Generic client for fetching stock data, now specifically adapted for Polygon.io
based on the user's configuration.

Features:
- Configurable Base URL and API Key
- Rate limiting (sleep between requests)
- Retry logic with exponential backoff
- Specific support for Polygon.io /v2/aggs endpoints
"""

import time
import logging
from datetime import datetime, date, timedelta

import requests

from app.config.settings import (
    MASSIVE_API_KEY,
    MASSIVE_BASE_URL,
    RATE_LIMIT_PER_DAY,
    MIN_REQUEST_INTERVAL_SECONDS,
    MAX_RETRIES,
    RETRY_BACKOFF_BASE,
)

logger = logging.getLogger(__name__)


class RateLimitExceeded(Exception):
    """Raised when the API request limit is reached."""
    pass


class APIError(Exception):
    """Raised when the API returns an error."""
    pass


class MassiveClient:
    """
    API client wrapper.
    Adaptively handles Polygon.io if the base URL matches.
    """

    def __init__(self):
        self.api_key = MASSIVE_API_KEY
        self.base_url = MASSIVE_BASE_URL.rstrip("/")
        
        # Detect if we are using Polygon.io based on the URL
        self.is_polygon = "polygon.io" in self.base_url
        if self.is_polygon:
             # Ensure valid base for Polygon
            if "api.polygon.io" not in self.base_url:
                self.base_url = "https://api.polygon.io"
            else:
                 # Strip any path like /v1 or /v2 if user included it, 
                 # because specific methods append their own paths.
                 # But keeping it simple: use the base host.
                 self.base_url = "https://api.polygon.io"

        self._last_request_time: float = 0.0
        self._daily_request_count: int = 0
        self._daily_reset_date: date = date.today()
        self._session = requests.Session()

    def _reset_daily_counter_if_needed(self) -> None:
        """Reset the daily request counter at the start of a new day."""
        today = date.today()
        if today != self._daily_reset_date:
            logger.info(f"New day detected ({today}). Resetting daily counter.")
            self._daily_request_count = 0
            self._daily_reset_date = today

    def _enforce_rate_limit(self) -> None:
        """Enforce rate limits by sleeping if necessary."""
        self._reset_daily_counter_if_needed()

        if self._daily_request_count >= RATE_LIMIT_PER_DAY:
            raise RateLimitExceeded(f"Daily API limit reached ({RATE_LIMIT_PER_DAY}).")

        elapsed = time.time() - self._last_request_time
        if elapsed < MIN_REQUEST_INTERVAL_SECONDS:
            wait_time = MIN_REQUEST_INTERVAL_SECONDS - elapsed
            time.sleep(wait_time)

    def _make_request(self, full_url: str, params: dict) -> dict:
        """Make a single API request."""
        self._enforce_rate_limit()

        # Polygon requires 'apiKey', others might use 'api_token' or header
        if self.is_polygon:
            params["apiKey"] = self.api_key
        else:
            params["api_token"] = self.api_key

        logger.debug(f"Requesting: {full_url}")

        response = self._session.get(full_url, params=params, timeout=30)
        
        self._last_request_time = time.time()
        self._daily_request_count += 1

        if response.status_code != 200:
            logger.error(f"API Error {response.status_code}: {response.text}")
            response.raise_for_status()

        return response.json()

    def _request_with_retry(self, full_url: str, params: dict) -> dict:
        """Make an API request with retry logic."""
        last_exception = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return self._make_request(full_url, params)
            except RateLimitExceeded:
                raise
            except (requests.RequestException, APIError) as e:
                last_exception = e
                if attempt < MAX_RETRIES:
                    wait_time = RETRY_BACKOFF_BASE ** attempt
                    logger.warning(f"Request failed (attempt {attempt}): {e}. Retrying...")
                    time.sleep(wait_time)

        raise last_exception  # type: ignore

    def fetch_intraday(self, symbol: str, interval: str = "5min") -> dict:
        """
        Fetch intraday data.
        
        If Polygon.io: Uses /v2/aggs/ticker/... endpoint.
        Otherwise: Uses generic /eod or /intraday endpoint (legacy support).
        """
        symbol = symbol.upper()
        
        if self.is_polygon:
            # Construct Polygon.io v2 Aggregates URL
            # /v2/aggs/ticker/{stocksTicker}/range/{multiplier}/{timespan}/{from}/{to}
            
            multiplier = 1
            timespan = "minute"
            if interval == "5min":
                multiplier = 5
            elif interval == "1min":
                multiplier = 1
            elif interval == "15min":
                multiplier = 15
            elif interval == "30min":
                multiplier = 30
            elif interval == "60min":
                multiplier = 60
                
            # Date range: Fetch yesterday and today to ensure data coverage
            today = date.today()
            yesterday = today - timedelta(days=5) # Expanded range for safety (weekends/holidays)
            
            from_date = yesterday.isoformat()
            to_date = today.isoformat()
            
            endpoint = f"/v2/aggs/ticker/{symbol}/range/{multiplier}/{timespan}/{from_date}/{to_date}"
            full_url = f"{self.base_url}{endpoint}"
            
            params = {
                "adjusted": "true",
                "sort": "asc",
                "limit": 5000
            }
            
            logger.info(f"Fetching Polygon data for {symbol} ({from_date} to {to_date})")
            return self._request_with_retry(full_url, params)
            
        else:
            # Fallback for generic "Massive" API from previous plan
            endpoint = "/eod"
            full_url = f"{self.base_url}{endpoint}"
            params = {
                "symbol": symbol,
                "interval": interval
            }
            logger.info(f"Fetching generic data for {symbol}")
            return self._request_with_retry(full_url, params)

    @property
    def remaining_daily_requests(self) -> int:
        self._reset_daily_counter_if_needed()
        return max(0, RATE_LIMIT_PER_DAY - self._daily_request_count)
