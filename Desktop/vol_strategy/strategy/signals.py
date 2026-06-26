"""
strategy/signal.py
------------------
Generates buy/sell signals from price data.

We use a Moving Average Crossover:
  - Compute a FAST moving average (e.g. 50-day)
  - Compute a SLOW moving average (e.g. 200-day)
  - Signal = +1 when fast > slow  (uptrend  → go long)
  - Signal = -1 when fast < slow  (downtrend → go short)
  - Signal =  0 during warm-up period (not enough data yet)

Why this signal?
  It is intentionally simple. The point of this project is NOT to have
  a clever signal — it is to show that even a dumb signal becomes much
  better when you control risk properly via volatility scaling.
"""

import pandas as pd
import numpy as np
from config import FAST_MA, SLOW_MA


def compute_signal(prices: pd.Series) -> pd.Series:
    """
    Compute MA crossover signal for a single asset.

    Parameters
    ----------
    prices : pd.Series
        Adjusted close prices, indexed by date.

    Returns
    -------
    pd.Series
        Signal values: +1 (long), -1 (short), 0 (flat/warm-up).
        Same index as prices.
    """
    fast = prices.rolling(window=FAST_MA, min_periods=FAST_MA).mean()
    slow = prices.rolling(window=SLOW_MA, min_periods=SLOW_MA).mean()

    # +1 where fast > slow, -1 where fast < slow
    signal = pd.Series(np.where(fast > slow, 1.0,
                        np.where(fast < slow, -1.0, 0.0)),
                       index=prices.index)

    # Flat during warm-up (before we have enough data for slow MA)
    signal[slow.isna()] = 0.0

    return signal


def compute_all_signals(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Compute signals for all assets in the portfolio.

    Parameters
    ----------
    prices : pd.DataFrame
        Columns = tickers, index = dates.

    Returns
    -------
    pd.DataFrame
        Same shape as prices. Each column is the signal for that ticker.
    """
    signals = {}
    for ticker in prices.columns:
        signals[ticker] = compute_signal(prices[ticker])
        long_days  = (signals[ticker] ==  1).sum()
        short_days = (signals[ticker] == -1).sum()
        flat_days  = (signals[ticker] ==  0).sum()
        print(f"  {ticker:<6}  long={long_days:>4}d  short={short_days:>4}d  flat={flat_days:>4}d")

    return pd.DataFrame(signals, index=prices.index)


def signal_changes(signal: pd.Series) -> pd.Series:
    """
    Return a boolean Series that is True on days when the signal flips.
    Useful for counting trades and computing turnover.
    """
    return signal != signal.shift(1)
