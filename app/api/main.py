"""
FastAPI Application Entry Point
================================
Creates and configures the FastAPI application with:
- CORS middleware for cross-origin requests
- Router registration
- Root redirect to API docs
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.routes import router
from app.config.logging_config import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Runs setup code on startup and cleanup code on shutdown.
    """
    # ── Startup ──
    setup_logging()
    logger.info("🚀 Stock Data Pipeline API starting up")
    yield
    # ── Shutdown ──
    logger.info("🛑 Stock Data Pipeline API shutting down")


app = FastAPI(
    title="Stock Data Pipeline API",
    description=(
        "A production-ready stock data ingestion and analytics pipeline.\n\n"
        "**Features:**\n"
        "- Near real-time stock data ingestion from Alpha Vantage\n"
        "- Local JSON storage with date partitioning\n"
        "- Analytics: SMA, percentage change, volume trends\n"
        "- RESTful API for data access\n"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS Middleware ──────────────────────────────
# Allow all origins for development. Restrict in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routes ─────────────────────────────
app.include_router(router)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to API documentation."""
    return RedirectResponse(url="/docs")
