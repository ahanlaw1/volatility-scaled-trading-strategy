"""
data/downloader.py
------------------
Handles fetching raw OHLCV data from yfinance.

Responsibilities:
  - Download adjusted close prices for all tickers
  - Cache to disk so we never re-download unless forced
  - Basic validation: flag tickers with missing data
"""

import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
import yfinance as yf

from data_config import (
    TICKERS,
    START_DATE,
    END_DATE,
    PRICES_RAW_FILE,
    METADATA_FILE,
    MIN_DATA_COVERAGE,
)

log = logging.getLogger(__name__)


def _already_downloaded() -> bool:
    """Return True if raw data exists and covers the requested date range."""
    if not PRICES_RAW_FILE.exists() or not METADATA_FILE.exists():
        return False

    with open(METADATA_FILE) as f:
        meta = json.load(f)

    cached_start = meta.get("start_date", "")
    cached_end   = meta.get("end_date", "")
    cached_tickers = set(meta.get("tickers", []))

    return (
        cached_start <= START_DATE
        and cached_end >= END_DATE
        and set(TICKERS).issubset(cached_tickers)
    )


def download(force: bool = False) -> pd.DataFrame:
    """
    Download adjusted close prices from yfinance.

    Parameters
    ----------
    force : bool
        If True, re-download even if cached data exists.

    Returns
    -------
    pd.DataFrame
        Raw adjusted close prices, columns = tickers, index = date.
    """
    if not force and _already_downloaded():
        log.info("Cache hit — loading raw prices from disk.")
        return pd.read_csv(PRICES_RAW_FILE, index_col=0, parse_dates=True)

    log.info(f"Downloading {len(TICKERS)} tickers from {START_DATE} to {END_DATE}...")

    raw = yf.download(
        tickers=TICKERS,
        start=START_DATE,
        end=END_DATE,
        auto_adjust=True,   # adjusts for splits + dividends automatically
        progress=False,
    )

    # yfinance returns MultiIndex columns when >1 ticker; extract Close
    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Close"][TICKERS]
    else:
        # Single ticker edge-case
        prices = raw[["Close"]].rename(columns={"Close": TICKERS[0]})

    _validate_raw(prices)
    _save_raw(prices)

    return prices


def _validate_raw(prices: pd.DataFrame) -> None:
    """Warn if any ticker has too many missing values."""
    coverage = prices.notna().mean()
    for ticker, cov in coverage.items():
        if cov < MIN_DATA_COVERAGE:
            log.warning(
                f"{ticker} has only {cov:.1%} data coverage "
                f"(threshold: {MIN_DATA_COVERAGE:.0%}). Consider removing it."
            )
        else:
            log.info(f"{ticker}: {cov:.1%} coverage — OK")


def _save_raw(prices: pd.DataFrame) -> None:
    """Save raw prices and metadata to disk."""
    prices.to_csv(PRICES_RAW_FILE)

    meta = {
        "tickers":        list(prices.columns),
        "start_date":     str(prices.index.min().date()),
        "end_date":       str(prices.index.max().date()),
        "rows":           len(prices),
        "downloaded_at":  datetime.utcnow().isoformat(),
        "source":         "yfinance (auto_adjust=True)",
    }
    with open(METADATA_FILE, "w") as f:
        json.dump(meta, f, indent=2)

    log.info(f"Raw prices saved → {PRICES_RAW_FILE}")
    log.info(f"Metadata saved   → {METADATA_FILE}")
