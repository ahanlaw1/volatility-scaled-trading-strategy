"""
data/config.py
--------------
All data-layer configuration in one place.
Edit this file to change tickers, date range, or paths.
"""

from pathlib import Path

# ── Directories ──────────────────────────────────────────────────────────────
DATA_DIR      = Path(__file__).parent
RAW_DIR       = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Create dirs if they don't exist yet
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# ── Assets ────────────────────────────────────────────────────────────────────
# A small diversified universe: equities, bonds, commodities
TICKERS = [
    "SPY",   # S&P 500
    "QQQ",   # Nasdaq 100
    "GLD",   # Gold
    "TLT",   # 20yr US Treasury
    "EEM",   # Emerging markets
]

# ── Date range ────────────────────────────────────────────────────────────────
START_DATE = "2015-01-01"
END_DATE   = "2024-12-31"

# ── Data quality ──────────────────────────────────────────────────────────────
# Max consecutive missing days before we raise an error (not just forward-fill)
MAX_FILL_DAYS = 5

# Minimum fraction of non-null values required per ticker (else warn)
MIN_DATA_COVERAGE = 0.95

# ── Output filenames ──────────────────────────────────────────────────────────
PRICES_RAW_FILE   = RAW_DIR       / "prices_raw.csv"
PRICES_FILE       = PROCESSED_DIR / "prices.csv"
RETURNS_FILE      = PROCESSED_DIR / "returns.csv"
METADATA_FILE     = PROCESSED_DIR / "metadata.json"
