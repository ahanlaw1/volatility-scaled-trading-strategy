"""
strategy/utils.py
-----------------
Shared helper functions used across the strategy layer.
"""

import pandas as pd
import numpy as np
from pathlib import Path


def align_dataframes(*dfs: pd.DataFrame) -> tuple:
    """
    Align multiple DataFrames to their common date index.
    Useful when prices, returns, signals, and vols have slightly
    different start dates due to warm-up periods.
    """
    common_index = dfs[0].index
    for df in dfs[1:]:
        common_index = common_index.intersection(df.index)
    return tuple(df.loc[common_index] for df in dfs)


def to_list_safe(series: pd.Series) -> list:
    """Convert a Series to list, replacing NaN with 0.0."""
    return series.fillna(0.0).tolist()


def annualise_return(total_return: float, n_days: int) -> float:
    """Convert a total return to an annualised CAGR."""
    years = n_days / 252
    return (1 + total_return) ** (1 / years) - 1 if years > 0 else 0.0


def rolling_sharpe(returns: pd.Series, window: int = 252) -> pd.Series:
    """
    Rolling Sharpe ratio over a given window.
    Useful for spotting regime changes in strategy quality.
    """
    roll_mean = returns.rolling(window).mean() * 252
    roll_std  = returns.rolling(window).std()  * (252 ** 0.5)
    return roll_mean / roll_std


def print_section(title: str) -> None:
    """Print a formatted section header."""
    print(f"\n{'━' * 50}")
    print(f"  {title}")
    print(f"{'━' * 50}")
