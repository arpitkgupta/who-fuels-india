"""Project paths and ingestion settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REFERENCE = ROOT / "data" / "reference"
FETCH_LOG = RAW / "fetch_log.csv"

USER_AGENT = "Mozilla/5.0"
TIMEOUT = 40          # seconds per request
TRADESTAT_WORKERS = 3  # deliberately low: a public government server
TRADESTAT_PAUSE = 0.3  # seconds each worker waits between requests

# Latest month offered by TradeStat when the data was collected (year, month).
TRADESTAT_LATEST = (2026, 10)
# The form starts in 2018; each response also carries the previous year.
TRADESTAT_FIRST_YEAR = 2018
