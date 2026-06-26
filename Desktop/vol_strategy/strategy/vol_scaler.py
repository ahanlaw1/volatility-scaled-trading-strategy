"""
strategy/vol_scaler.py
----------------------
Bridges Python data and the C++ vol engine.

This is the heart of the project:
  1. Takes raw log-returns (from cleaner.py)
  2. Passes them to the C++ engine to get rolling / EWMA volatility
  3. Uses that volatility to scale position sizes

The key insight: when vol is HIGH → position shrinks → less risk
                 when vol is LOW  → position grows  → more risk
Result: the portfolio targets constant volatility regardless of regime.
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np

# Import the compiled C++ engine
try:
    import vol_engine
except ImportError:
    raise ImportError(
        "C++ engine not found. Run `python setup.py build_ext --inplace` "
        "from the project root first."
    )

from config import (
    VOL_WINDOW,
    EWMA_LAMBDA,
    USE_BLEND,
    VOL_TARGET,
    MAX_LEVERAGE,
)


# ── Volatility estimation ─────────────────────────────────────────────────────

def compute_vol(returns: pd.Series) -> pd.Series:
    """
    Compute annualised volatility for a single return series using C++ engine.

    Parameters
    ----------
    returns : pd.Series
        Daily log-returns for one asset.

    Returns
    -------
    pd.Series
        Annualised volatility at each date. NaN during rolling warm-up.
    """
    r = returns.tolist()

    rolling_estimator = vol_engine.RollingVol(window=VOL_WINDOW)
    ewma_estimator    = vol_engine.EwmaVol(lambda_=EWMA_LAMBDA)

    rolling_vol = rolling_estimator.compute(r)
    ewma_vol    = ewma_estimator.compute(r)

    if USE_BLEND:
        # Conservative: take the higher of rolling and EWMA at each date
        combined = vol_engine.blend_max(rolling_vol, ewma_vol)
    else:
        combined = rolling_vol

    return pd.Series(combined, index=returns.index, name=returns.name)


def compute_all_vols(returns: pd.DataFrame) -> pd.DataFrame:
    """
    Compute volatility for every asset in the portfolio.

    Parameters
    ----------
    returns : pd.DataFrame
        Columns = tickers, index = dates. Log-returns.

    Returns
    -------
    pd.DataFrame
        Same shape — annualised volatility at each date for each ticker.
    """
    vols = {}
    for ticker in returns.columns:
        vols[ticker] = compute_vol(returns[ticker])
        current = vols[ticker].dropna().iloc[-1]
        print(f"  {ticker:<6}  current annualised vol = {current:.1%}")

    return pd.DataFrame(vols, index=returns.index)


# ── Position sizing ───────────────────────────────────────────────────────────

def compute_positions(
    vol_series: pd.Series,
    signal: pd.Series,
    prices: pd.Series,
) -> pd.Series:
    """
    Compute volatility-scaled position sizes for one asset.

    position = (vol_target / current_vol) * signal_direction
    Clamped to [-max_leverage, +max_leverage].

    Parameters
    ----------
    vol_series : annualised vol at each date
    signal     : +1 / 0 / -1 at each date
    prices     : asset prices (used internally by C++ sizer)

    Returns
    -------
    pd.Series
        Fractional position (proportion of allocated capital).
    """
    cfg = vol_engine.SizerConfig()
    cfg.vol_target   = VOL_TARGET
    cfg.max_leverage = MAX_LEVERAGE
    cfg.capital      = 1.0   # normalised; dollar scaling happens in backtest

    sizer = vol_engine.PositionSizer(cfg)

    positions = sizer.compute(
        vol_series.tolist(),
        signal.tolist(),
        prices.tolist(),
    )

    return pd.Series(positions, index=vol_series.index, name=vol_series.name)


def compute_all_positions(
    vols: pd.DataFrame,
    signals: pd.DataFrame,
    prices: pd.DataFrame,
) -> pd.DataFrame:
    """
    Compute positions for all assets.

    Returns
    -------
    pd.DataFrame
        Same shape as vols — fractional position per asset per day.
    """
    positions = {}
    for ticker in vols.columns:
        positions[ticker] = compute_positions(
            vols[ticker],
            signals[ticker],
            prices[ticker],
        )

    return pd.DataFrame(positions, index=vols.index)


# ── Unscaled positions (for comparison) ──────────────────────────────────────

def compute_unscaled_positions(signals: pd.DataFrame) -> pd.DataFrame:
    """
    Fixed position size = signal direction only (no vol scaling).
    Used to show what the strategy looks like WITHOUT vol scaling.
    Position is always ±1 or 0 regardless of market conditions.
    """
    return signals.copy()
