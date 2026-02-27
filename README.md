# 📊 Stock Data Pipeline

A **production-ready, near real-time stock data ingestion and analytics system** built with Python, a Generic Massive Data API, and FastAPI.

> **Resume-Ready Description:** Designed and built a modular data pipeline that ingest stock market data from a customizable API provider with rate limiting and retry logic, stores it as date-partitioned JSON files, computes analytics (SMA, percentage change, volume trends) using Pandas, and serves results through a FastAPI REST API with OpenAPI documentation. Deployed using Docker on Render.

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  Massive Data   │────▶│  Ingestion Layer │────▶│   Storage Layer     │
│  API (Generic)  │     │  • Rate Limiter  │     │  data/raw/SYMBOL/   │
│                 │     │  • Retry Logic   │     │    └── YYYY-MM-DD   │
│  Configurable   │     │  • Deduplication │     │         .json       │
│  Base URL       │     └──────────────────┘     └────────┬────────────┘
└─────────────────┘                                       │
                                                          ▼
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│   FastAPI        │◀────│ Processing Layer │◀────│  Read Raw Data     │
│   REST API      │     │  • SMA (5)       │     │                     │
│                 │     │  • % Change      │────▶│  data/processed/    │
│  /stocks/latest │     │  • Volume Trend  │     │    SYMBOL/          │
│  /stocks/analyt │     └──────────────────┘     │    └── YYYY-MM-DD   │
│  /health        │                               │         .json       │
└─────────────────┘                               └─────────────────────┘
```

### Layers

| Layer | Purpose | Files |
|-------|---------|-------|
| **Config** | Settings, storage engine, logging | `app/config/` |
| **Ingestion** | Fetch data from Massive API with rate limiting | `app/ingestion/` |
| **Processing** | Compute SMA, % change, volume trends via Pandas | `app/processing/` |
| **API** | Serve data via FastAPI REST endpoints | `app/api/` |

---

## 📁 Project Structure

```
datapipeline/
├── app/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py          # Environment variables & constants
│   │   ├── storage.py           # Date-partitioned JSON storage manager
│   │   └── logging_config.py    # Rotating file + console logging
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── massive_client.py    # Generic API client (replaces alpha_vantage)
│   │   └── ingest.py            # Ingestion orchestrator
│   ├── processing/
│   │   ├── __init__.py
│   │   ├── analytics.py         # SMA, % change, volume trend calculations
│   │   └── process.py           # Processing orchestrator
│   └── api/
│       ├── __init__.py
│       ├── models.py            # Pydantic response models
│       ├── routes.py            # API endpoints
│       └── main.py              # FastAPI application
├── data/                        # Auto-created at runtime
│   ├── raw/                     # Raw API responses (date-partitioned)
│   └── processed/               # Analytics results (date-partitioned)
├── logs/                        # Auto-created at runtime
│   └── pipeline.log             # Rotating log file
├── run_pipeline.py              # CLI entry point
├── requirements.txt
├── Dockerfile
├── render.yaml                  # Render deployment blueprint
├── .env.example                 # Environment variable template
├── .gitignore
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone and Install

```bash
git clone https://github.com/yourusername/datapipeline.git
cd datapipeline
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your Massive Data API details:
```
MASSIVE_API_KEY=your_actual_api_key
MASSIVE_BASE_URL=https://api.massive-data-provider.com/v1
STOCK_SYMBOLS=AAPL,TSLA
```

### 3. Run the Pipeline

```bash
# Fetch and process data for configured symbols
python run_pipeline.py

# Override symbols via CLI
python run_pipeline.py --symbols AAPL MSFT TSLA

# Fetch only (skip analytics)
python run_pipeline.py --skip-processing
```

### 4. Start the API Server

```bash
uvicorn app.api.main:app --reload
```

Visit **http://localhost:8000/docs** for interactive Swagger documentation.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/stocks/{symbol}/latest` | Latest raw OHLCV data |
| `GET` | `/api/v1/stocks/{symbol}/analytics` | Processed data with SMA, % change, volume trend |
| `GET` | `/api/v1/stocks/{symbol}/dates` | Available dates for a symbol |
| `GET` | `/api/v1/symbols` | List all tracked symbols |
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/pipeline/run` | Trigger pipeline manually |

### Query Parameters

- `limit` — Number of records (default: 20, max: 100)
- `target_date` — Specific date in `YYYY-MM-DD` format

### Example

```bash
# Get latest AAPL data
curl http://localhost:8000/api/v1/stocks/AAPL/latest

# Get analytics for a specific date
curl "http://localhost:8000/api/v1/stocks/AAPL/analytics?target_date=2026-02-17"

# Trigger pipeline via API
curl -X POST "http://localhost:8000/api/v1/pipeline/run?symbols=AAPL"
```

---

## ⚡ Rate Limiting Strategy

The system enforces configurable rate limits:

| Limit | Value | How We Handle It |
|-------|-------|-----------------|
| Per minute | 60 requests | Sleep between consecutive calls |
| Per day | 1000 requests | Daily counter with automatic reset at midnight |

### Built-in Protections

1. **Request throttling** — Min interval sleep between calls
2. **Daily counter** — Tracks requests per calendar day
3. **Retry with backoff** — 3 retries with exponential backoff
4. **Graceful degradation** — Failures for one symbol don't crash others

---

## ⏰ Scheduling

### Windows Task Scheduler

1. Open **Task Scheduler** → Create Basic Task
2. **Trigger**: Daily, repeat every 5 minutes
3. **Action**: Start a Program
   - Program: `python`
   - Arguments: `run_pipeline.py --symbols AAPL`
   - Start in: `C:\Users\adity\OneDrive\Desktop\Github\datapipeline`

### Linux Cron Job

```bash
# Edit crontab
crontab -e

# Run every 30 minutes
*/30 9-16 * * 1-5 cd /path/to/datapipeline && python run_pipeline.py >> logs/cron.log 2>&1
```

---

## 🐳 Docker

### Build and Run

```bash
# Build image
docker build -t stock-pipeline .

# Run API server
docker run -p 8000:8000 --env-file .env stock-pipeline

# Run pipeline (one-shot)
docker run --env-file .env stock-pipeline python run_pipeline.py --symbols AAPL
```

---

## ☁️ Deploy to Render (Free Tier)

1. Push this repo to **GitHub**
2. Go to [Render Dashboard](https://dashboard.render.com)
3. Click **New > Blueprint** and connect your repo
4. Set `MASSIVE_API_KEY` in Render's **Environment** tab

---

## 📈 Analytics Explained

| Metric | Formula | What It Tells You |
|--------|---------|------------------|
| **SMA-5** | Average of last 5 closing prices | Smoothed price trend |
| **% Change** | `((current - previous) / previous) × 100` | Price momentum |
| **Volume Trend** | Current volume vs. 5-period average volume | Whether trading interest is above or below normal |
| **Volume Ratio** | `current_volume / avg_volume` | How much above/below average (1.5 = 50% above) |

---

## 🗂️ Data Storage

Data is stored as **date-partitioned JSON files**:

```
data/raw/AAPL/2026-02-17.json     →  [{"symbol": "AAPL", "timestamp": "...", ...}, ...]
data/processed/AAPL/2026-02-17.json  →  [{"symbol": "AAPL", "sma_5": 151.2, ...}, ...]
```

### Why Date-Partitioned JSON?
- ✅ **No database setup** — zero external dependencies
- ✅ **Fast writes** — only read/write today's small file
- ✅ **Deduplication** — check within a small file, not entire history
- ✅ **Easy cleanup** — delete old files to free space
- ✅ **Portable** — copy the `data/` folder anywhere

---

## 📝 Logging

Logs are written to `logs/pipeline.log` (auto-rotated at 5MB, 3 backups kept).

```
14:30:15 │ INFO     │ app.ingestion.ingest │ Starting ingestion for 1 symbol(s): AAPL
14:30:27 │ INFO     │ app.ingestion.ingest │ ✓ AAPL: 23 new records stored
14:30:27 │ INFO     │ app.processing.process │ ✓ Stored 23 processed records for AAPL
```

---

## 🛠️ Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run API with hot reload
uvicorn app.api.main:app --reload

# Run pipeline
python run_pipeline.py --symbols AAPL
```

---

## 📜 License

MIT
