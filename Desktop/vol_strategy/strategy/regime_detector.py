"""
strategy/regime_detector.py
----------------------------
Labels each trading day with a market regime based on volatility level.

Regimes:
  LOW   — calm, trending market (vol < 10%)
  MEDIUM — normal market conditions
  HIGH  — stressed / crisis market (vol > 25%)

Why this matters:
  Vol-scaling should shine in HIGH regimes (it shrinks positions before
  big losses) and may give up a little in LOW regimes (it never goes
  more than max_leverage × allocated capital).

  Splitting performance by regime is what separates a serious backtest
  from a simple return chart.
"""

import pandas as pd
import numpy as np
from config import VOL_REGIME_LOW, VOL_REGIME_HIGH


REGIME_LOW    = "Low Vol"
REGIME_MEDIUM = "Medium Vol"
REGIME_HIGH   = "High Vol"

REGIME_ORDER  = [REGIME_LOW, REGIME_MEDIUM, REGIME_HIGH]


def label_regimes(vol_series: pd.Series) -> pd.Series:
    """
    Assign a regime label to each date based on portfolio-level volatility.

    Parameters
    ----------
    vol_series : pd.Series
        Annualised volatility at each date (use any single asset or
        the average across assets).

    Returns
    -------
    pd.Series of str  — regime label at each date.
    """
    def _label(v):
        if pd.isna(v):    return np.nan
        if v < VOL_REGIME_LOW:  return REGIME_LOW
        if v > VOL_REGIME_HIGH: return REGIME_HIGH
        return REGIME_MEDIUM

    return vol_series.map(_label)


def regime_performance(
    daily_returns: pd.Series,
    regimes: pd.Series,
) -> pd.DataFrame:
    """
    Break down strategy performance by regime.

    Parameters
    ----------
    daily_returns : daily portfolio % returns
    regimes       : regime label at each date (from label_regimes)

    Returns
    -------
    pd.DataFrame  — one row per regime with ann. return, vol, Sharpe, days.
    """
    aligned = pd.DataFrame({
        "returns": daily_returns,
        "regime":  regimes,
    }).dropna()

    TRADING_DAYS = 252
    rows = []

    for regime in REGIME_ORDER:
        subset = aligned[aligned["regime"] == regime]["returns"]
        if len(subset) < 5:
            continue

        ann_ret = subset.mean() * TRADING_DAYS
        ann_vol = subset.std()  * np.sqrt(TRADING_DAYS)
        sharpe  = ann_ret / ann_vol if ann_vol > 0 else 0
        win_rt  = (subset > 0).mean()

        rows.append({
            "Regime":      regime,
            "Days":        len(subset),
            "Ann. Return": f"{ann_ret:.1%}",
            "Ann. Vol":    f"{ann_vol:.1%}",
            "Sharpe":      f"{sharpe:.2f}",
            "Win Rate":    f"{win_rt:.1%}",
        })

    return pd.DataFrame(rows).set_index("Regime")


def regime_summary(regimes: pd.Series) -> None:
    """Print how many days were spent in each regime."""
    counts = regimes.value_counts()
    total  = counts.sum()
    print("\nRegime breakdown:")
    for regime in REGIME_ORDER:
        n = counts.get(regime, 0)
        print(f"  {regime:<12} {n:>5} days  ({n/total:.1%})")
    print()
