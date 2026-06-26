"""
strategy/metrics.py
-------------------
Computes performance statistics from an equity curve or return series.

Metrics calculated:
  - Total return
  - Annualised return (CAGR)
  - Annualised volatility
  - Sharpe ratio
  - Max drawdown
  - Calmar ratio (return / max drawdown)
  - Win rate (% of profitable days)
  - Longest drawdown duration
"""

import pandas as pd
import numpy as np


TRADING_DAYS = 252
RISK_FREE_RATE = 0.04    # 4% annual, adjust to current rate if needed


def compute_metrics(
    equity_curve: pd.Series,
    daily_returns: pd.Series = None,
    risk_free: float = RISK_FREE_RATE,
) -> dict:
    """
    Compute full set of performance metrics.

    Parameters
    ----------
    equity_curve  : portfolio value at each date
    daily_returns : daily % returns (computed from equity if not provided)
    risk_free     : annual risk-free rate for Sharpe calculation

    Returns
    -------
    dict of metric name → value
    """
    eq = equity_curve.dropna()

    if daily_returns is None:
        daily_returns = eq.pct_change().dropna()
    else:
        daily_returns = daily_returns.dropna()

    # ── Core metrics ──────────────────────────────────────────────────────────
    total_return   = (eq.iloc[-1] / eq.iloc[0]) - 1
    n_years        = len(eq) / TRADING_DAYS
    ann_return     = (1 + total_return) ** (1 / n_years) - 1  if n_years > 0 else 0
    ann_vol        = daily_returns.std() * np.sqrt(TRADING_DAYS)

    # Sharpe: excess return over risk-free, divided by vol
    daily_rf       = risk_free / TRADING_DAYS
    excess_returns = daily_returns - daily_rf
    sharpe         = (excess_returns.mean() / daily_returns.std()
                      * np.sqrt(TRADING_DAYS)) if daily_returns.std() > 0 else 0

    # ── Drawdown ──────────────────────────────────────────────────────────────
    rolling_max    = eq.cummax()
    drawdown       = (eq - rolling_max) / rolling_max
    max_drawdown   = drawdown.min()

    # Drawdown duration: longest stretch below previous peak
    in_drawdown    = (drawdown < 0).astype(int)
    dd_groups      = in_drawdown.groupby((in_drawdown != in_drawdown.shift()).cumsum())
    dd_durations   = dd_groups.sum()
    max_dd_days    = int(dd_durations.max()) if len(dd_durations) > 0 else 0

    # ── Additional metrics ────────────────────────────────────────────────────
    calmar         = ann_return / abs(max_drawdown) if max_drawdown != 0 else 0
    win_rate       = (daily_returns > 0).mean()
    avg_win        = daily_returns[daily_returns > 0].mean()
    avg_loss       = daily_returns[daily_returns < 0].mean()
    profit_factor  = abs(avg_win / avg_loss) if avg_loss != 0 else 0

    return {
        "total_return":      total_return,
        "ann_return":        ann_return,
        "ann_vol":           ann_vol,
        "sharpe_ratio":      sharpe,
        "max_drawdown":      max_drawdown,
        "max_dd_days":       max_dd_days,
        "calmar_ratio":      calmar,
        "win_rate":          win_rate,
        "avg_win":           avg_win,
        "avg_loss":          avg_loss,
        "profit_factor":     profit_factor,
        "n_days":            len(eq),
        "n_years":           round(n_years, 1),
    }


def print_metrics(metrics: dict, label: str = "Strategy") -> None:
    """Pretty-print a metrics dict to the terminal."""
    print(f"\n{'═' * 45}")
    print(f"  {label}")
    print(f"{'═' * 45}")
    print(f"  Total Return       : {metrics['total_return']:>10.1%}")
    print(f"  Ann. Return (CAGR) : {metrics['ann_return']:>10.1%}")
    print(f"  Ann. Volatility    : {metrics['ann_vol']:>10.1%}")
    print(f"  Sharpe Ratio       : {metrics['sharpe_ratio']:>10.2f}")
    print(f"  Max Drawdown       : {metrics['max_drawdown']:>10.1%}")
    print(f"  Max DD Duration    : {metrics['max_dd_days']:>9}d")
    print(f"  Calmar Ratio       : {metrics['calmar_ratio']:>10.2f}")
    print(f"  Win Rate           : {metrics['win_rate']:>10.1%}")
    print(f"  Profit Factor      : {metrics['profit_factor']:>10.2f}")
    print(f"  Period             : {metrics['n_years']:>9.1f}y")
    print(f"{'═' * 45}\n")


def compare_metrics(scaled: dict, unscaled: dict) -> pd.DataFrame:
    """
    Side-by-side comparison table of scaled vs unscaled metrics.

    Returns a DataFrame for easy display in notebooks.
    """
    labels = {
        "total_return":  "Total Return",
        "ann_return":    "Ann. Return",
        "ann_vol":       "Ann. Volatility",
        "sharpe_ratio":  "Sharpe Ratio",
        "max_drawdown":  "Max Drawdown",
        "max_dd_days":   "Max DD Days",
        "calmar_ratio":  "Calmar Ratio",
        "win_rate":      "Win Rate",
        "profit_factor": "Profit Factor",
    }
    pct_keys = {"total_return", "ann_return", "ann_vol", "max_drawdown", "win_rate"}

    rows = []
    for key, label in labels.items():
        s_val = scaled.get(key, 0)
        u_val = unscaled.get(key, 0)
        fmt   = "{:.1%}" if key in pct_keys else "{:.2f}"
        rows.append({
            "Metric":           label,
            "Vol-Scaled":       fmt.format(s_val),
            "Unscaled":         fmt.format(u_val),
            "Better":           "✓ Scaled" if s_val > u_val else "✓ Unscaled",
        })

    # Max drawdown: lower is better
    rows[4]["Better"] = "✓ Scaled" if scaled["max_drawdown"] > unscaled["max_drawdown"] else "✓ Unscaled"
    rows[5]["Better"] = "✓ Scaled" if scaled["max_dd_days"]  < unscaled["max_dd_days"]  else "✓ Unscaled"

    return pd.DataFrame(rows).set_index("Metric")
