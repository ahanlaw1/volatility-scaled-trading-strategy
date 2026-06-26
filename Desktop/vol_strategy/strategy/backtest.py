"""
strategy/backtest.py
--------------------
Orchestrates the full backtest pipeline.

Flow:
  prices, returns
      ↓
  signal.py        → buy/sell signals per asset
      ↓
  vol_scaler.py    → volatility estimates + scaled positions
      ↓
  portfolio.py     → dollar P&L + equity curve
      ↓
  metrics.py       → Sharpe, drawdown, etc.
      ↓
  comparison.py    → scaled vs unscaled side-by-side

Usage:
    from backtest import run
    results = run(prices, returns)
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np

import signals as sig_module
import vol_scaler
import portfolio
import metrics as metrics_module
import regime_detector
from config import INITIAL_CAPITAL


def run(prices: pd.DataFrame, returns: pd.DataFrame) -> dict:
    """
    Run the complete vol-scaled backtest and return all results.

    Parameters
    ----------
    prices  : pd.DataFrame  adjusted close prices (tickers × dates)
    returns : pd.DataFrame  daily log returns (same shape)

    Returns
    -------
    dict with all intermediate and final results — see keys below.
    """

    print("\n" + "━" * 50)
    print("  BACKTEST: Volatility-Scaled Strategy")
    print("━" * 50)

    # ── Step 1: Generate signals ──────────────────────────────────────────────
    print("\n[1/5] Generating signals...")
    signals = sig_module.compute_all_signals(prices)

    # ── Step 2: Compute volatility ────────────────────────────────────────────
    print("\n[2/5] Computing volatility (C++ engine)...")
    vols = vol_scaler.compute_all_vols(returns)

    # ── Step 3: Compute positions ─────────────────────────────────────────────
    print("\n[3/5] Sizing positions...")

    # Align all dataframes to the same date index (vols has NaN warm-up rows)
    common_idx         = prices.index.intersection(vols.dropna().index).intersection(signals.index)
    prices_a           = prices.loc[common_idx]
    returns_a          = returns.loc[common_idx]
    signals_a          = signals.loc[common_idx]
    vols_a             = vols.loc[common_idx]

    scaled_positions   = vol_scaler.compute_all_positions(vols_a, signals_a, prices_a)
    unscaled_positions = vol_scaler.compute_unscaled_positions(signals_a)

    # ── Step 4: Build portfolios ──────────────────────────────────────────────
    print("\n[4/5] Running portfolio simulation...")
    scaled_portfolio   = portfolio.build_portfolio(scaled_positions,   prices_a)
    unscaled_portfolio = portfolio.build_portfolio(unscaled_positions, prices_a)

    # ── Step 5: Compute metrics ───────────────────────────────────────────────
    print("\n[5/5] Computing performance metrics...")
    scaled_metrics   = metrics_module.compute_metrics(
        scaled_portfolio["equity_curve"],
        scaled_portfolio["daily_returns"],
    )
    unscaled_metrics = metrics_module.compute_metrics(
        unscaled_portfolio["equity_curve"],
        unscaled_portfolio["daily_returns"],
    )

    # ── Regime labelling ──────────────────────────────────────────────────────
    # Use average vol across assets as the portfolio-level vol indicator
    avg_vol  = vols.mean(axis=1)
    regimes  = regime_detector.label_regimes(avg_vol)

    scaled_regime_perf   = regime_detector.regime_performance(
        scaled_portfolio["daily_returns"], regimes)
    unscaled_regime_perf = regime_detector.regime_performance(
        unscaled_portfolio["daily_returns"], regimes)

    # ── Print summary ─────────────────────────────────────────────────────────
    metrics_module.print_metrics(scaled_metrics,   label="Vol-Scaled Strategy")
    metrics_module.print_metrics(unscaled_metrics, label="Unscaled Strategy (baseline)")
    regime_detector.regime_summary(regimes)

    comparison = metrics_module.compare_metrics(scaled_metrics, unscaled_metrics)
    print("\nComparison (Scaled vs Unscaled):")
    print(comparison.to_string())

    return {
        # Raw data
        "prices":              prices,
        "returns":             returns,
        # Signals
        "signals":             signals,
        # Volatility
        "vols":                vols,
        "avg_vol":             avg_vol,
        # Positions
        "scaled_positions":    scaled_positions,
        "unscaled_positions":  unscaled_positions,
        # Portfolio results
        "scaled":              scaled_portfolio,
        "unscaled":            unscaled_portfolio,
        # Metrics
        "scaled_metrics":      scaled_metrics,
        "unscaled_metrics":    unscaled_metrics,
        # Regimes
        "regimes":             regimes,
        "scaled_regime_perf":  scaled_regime_perf,
        "unscaled_regime_perf":unscaled_regime_perf,
        # Comparison table
        "comparison":          comparison,
    }
