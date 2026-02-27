# ──────────────────────────────────────────────
# Dockerfile — Stock Data Pipeline
# ──────────────────────────────────────────────
# Multi-purpose: runs the FastAPI server by default,
# but can also run the pipeline script.
#
# Build:
#   docker build -t stock-pipeline .
#
# Run API server:
#   docker run -p 8000:8000 --env-file .env stock-pipeline
#
# Run pipeline:
#   docker run --env-file .env stock-pipeline python run_pipeline.py --symbols AAPL
# ──────────────────────────────────────────────

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data and log directories
RUN mkdir -p data/raw data/processed logs

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/api/v1/health')" || exit 1

# Default command: run the FastAPI server
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
