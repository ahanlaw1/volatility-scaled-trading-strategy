"""
strategy/portfolio.py
---------------------
Combines per-asset signals and positions into a portfolio.

Responsibilities:
  - Allocate capital equally across assets
  - Compute per-asset dollar P&L from positions and prices
  - Aggregate into a single portfolio equity curve
  - Apply transaction costs on position changes
"""

import pandas as pd
import numpy as np
from config import INITIAL_CAPITAL, TRANSACTION_COST


def allocate_capital(n_assets: int) -> float:
    """Equal capital allocation per asset."""
    return INITIAL_CAPITAL / n_assets


def compute_asset_pnl(
    positions: pd.Series,
    prices: pd.Series,
    asset_capital: float,
) -> pd.Series:
    """
    Daily dollar P&L for one asset.

    pnl[t] = position[t-1] * capital * (price[t]/price[t-1] - 1)

    Parameters
    ----------
    positions    : fractional position size (output of vol_scaler)
    prices       : adjusted close prices
    asset_capital: dollar capital allocated to this asset

    Returns
    -------
    pd.Series  Dollar P&L, same index as prices (NaN on first day).
    """
    daily_returns = prices.pct_change()
    pnl = positions.shift(1) * asset_capital * daily_returns
    return pnl


def compute_transaction_costs(
    positions: pd.Series,
    asset_capital: float,
) -> pd.Series:
    """
    Dollar transaction cost on days when position changes.

    cost[t] = |position[t] - position[t-1]| * capital * cost_rate
    """
    pos_change = positions.diff().abs()
    return pos_change * asset_capital * TRANSACTION_COST


def build_portfolio(
    positions: pd.DataFrame,
    prices: pd.DataFrame,
) -> dict:
    """
    Build the full portfolio from per-asset positions and prices.

    Parameters
    ----------
    positions : pd.DataFrame  (tickers as columns, dates as index)
    prices    : pd.DataFrame  (same shape)

    Returns
    -------
    dict with keys:
        asset_pnl      — DataFrame of per-asset daily P&L
        portfolio_pnl  — Series of total daily P&L
        equity_curve   — Series of cumulative portfolio value
        daily_returns  — Series of daily portfolio % returns
    """
    n_assets     = len(positions.columns)
    asset_capital = allocate_capital(n_assets)

    asset_pnl = pd.DataFrame(index=prices.index)

    for ticker in positions.columns:
        gross = compute_asset_pnl(positions[ticker], prices[ticker], asset_capital)
        costs = compute_transaction_costs(positions[ticker], asset_capital)
        asset_pnl[ticker] = gross - costs

    # Sum across assets each day
    portfolio_pnl = asset_pnl.sum(axis=1)

    # Build equity curve starting from INITIAL_CAPITAL
    equity_curve = (INITIAL_CAPITAL + portfolio_pnl.cumsum())
    equity_curve.iloc[0] = INITIAL_CAPITAL   # set day-0 value cleanly

    # Daily portfolio returns
    daily_returns = portfolio_pnl / equity_curve.shift(1)

    return {
        "asset_pnl":     asset_pnl,
        "portfolio_pnl": portfolio_pnl,
        "equity_curve":  equity_curve,
        "daily_returns": daily_returns,
    }
