"""
data/cleaner.py
---------------
Transforms raw prices into clean, analysis-ready data.

Responsibilities:
  - Forward-fill short gaps (weekends, holidays)
  - Raise errors on suspiciously long gaps
  - Align all tickers to the same date index
  - Compute and save daily log returns
  - Save cleaned prices
"""

import logging

import numpy as np
import pandas as pd

from data_config import (
    PRICES_RAW_FILE,
    PRICES_FILE,
    RETURNS_FILE,
    MAX_FILL_DAYS,
)

log = logging.getLogger(__name__)


def clean(raw: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Clean raw prices and produce returns.

    Parameters
    ----------
    raw : pd.DataFrame, optional
        If None, loads from the cached raw CSV on disk.

    Returns
    -------
    (prices, returns) : tuple of DataFrames
        prices  — adjusted close, forward-filled, all tickers aligned
        returns — daily log returns  (ln(P_t / P_{t-1}))
    """
    if raw is None:
        log.info("Loading raw prices from disk...")
        raw = pd.read_csv(PRICES_RAW_FILE, index_col=0, parse_dates=True)

    prices  = _align_dates(raw)
    prices  = _fill_gaps(prices)
    prices  = _drop_leading_nans(prices)
    returns = _compute_returns(prices)

    _save(prices, returns)
    return prices, returns


# ── Internal helpers ──────────────────────────────────────────────────────────

def _align_dates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Keep only business days where at least one ticker has data.
    Sorts the index ascending.
    """
    df = df.sort_index()
    df = df[df.index.dayofweek < 5]          # drop weekends (safety net)
    df = df.loc[df.notna().any(axis=1)]      # drop rows where everything is NaN
    log.info(f"Date range after alignment: {df.index[0].date()} → {df.index[-1].date()}")
    return df


def _fill_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Forward-fill missing values up to MAX_FILL_DAYS.
    Raises ValueError if any gap exceeds the limit.
    """
    for col in df.columns:
        null_mask = df[col].isna()
        if null_mask.any():
            # Find lengths of consecutive NaN runs
            runs = null_mask.astype(int).groupby(
                (null_mask != null_mask.shift()).cumsum()
            ).sum()
            longest_gap = int(runs[null_mask.groupby(
                (null_mask != null_mask.shift()).cumsum()
            ).transform("first")].max())

            if longest_gap > MAX_FILL_DAYS:
                raise ValueError(
                    f"{col} has a gap of {longest_gap} consecutive missing days "
                    f"(limit: {MAX_FILL_DAYS}). Check the raw data."
                )
            n_filled = null_mask.sum()
            log.info(f"{col}: forward-filling {n_filled} missing days (max run: {longest_gap})")

    return df.ffill()


def _drop_leading_nans(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drop rows at the start where ANY ticker has no data yet
    (e.g. a ticker listed after our START_DATE).
    """
    first_valid = df.apply(lambda s: s.first_valid_index())
    common_start = max(first_valid)
    dropped = (df.index < common_start).sum()
    if dropped:
        log.info(
            f"Dropping {dropped} rows before {common_start.date()} "
            f"so all tickers start together."
        )
    return df.loc[common_start:]


def _compute_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Compute daily log returns: ln(P_t / P_{t-1}).

    Log returns are preferred in quant finance because:
      - They're additive across time (daily → monthly by summing)
      - They're approximately normally distributed
      - They handle compounding correctly
    """
    returns = np.log(prices / prices.shift(1)).dropna()
    log.info(
        f"Returns computed: {len(returns)} days × {len(returns.columns)} tickers"
    )

    # Sanity check: flag extreme daily moves (likely data errors)
    threshold = 0.30   # 30% single-day move is suspicious
    for col in returns.columns:
        extremes = returns[col].abs() > threshold
        if extremes.any():
            dates = returns.index[extremes].strftime("%Y-%m-%d").tolist()
            log.warning(
                f"{col} has {extremes.sum()} day(s) with |return| > {threshold:.0%}: {dates}"
            )

    return returns


def _save(prices: pd.DataFrame, returns: pd.DataFrame) -> None:
    """Persist clean prices and returns to the processed/ directory."""
    prices.to_csv(PRICES_FILE)
    returns.to_csv(RETURNS_FILE)
    log.info(f"Clean prices saved → {PRICES_FILE}")
    log.info(f"Returns saved      → {RETURNS_FILE}")


# ── Convenience loaders (used by other modules) ───────────────────────────────

def load_prices() -> pd.DataFrame:
    """Load processed prices from disk."""
    return pd.read_csv(PRICES_FILE, index_col=0, parse_dates=True)


def load_returns() -> pd.DataFrame:
    """Load processed returns from disk."""
    return pd.read_csv(RETURNS_FILE, index_col=0, parse_dates=True)
