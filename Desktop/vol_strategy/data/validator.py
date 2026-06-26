"""
data/validator.py
-----------------
Post-processing sanity checks on the cleaned data.

Run this after cleaner.py to catch subtle data problems before
they silently corrupt your backtest results.

Checks performed:
  1. No NaN values remain
  2. Date index is monotonically increasing (no duplicates)
  3. Returns are within realistic bounds
  4. All tickers have the same date index
  5. No zero-price days (which would make returns blow up)
  6. Prints a clean summary table
"""

import logging

import pandas as pd

log = logging.getLogger(__name__)


class DataValidationError(Exception):
    """Raised when a critical data quality check fails."""
    pass


def validate(prices: pd.DataFrame, returns: pd.DataFrame) -> None:
    """
    Run all validation checks. Raises DataValidationError on failure.
    Logs warnings for non-critical issues.

    Parameters
    ----------
    prices  : cleaned adjusted close prices
    returns : daily log returns
    """
    log.info("Running data validation...")
    errors = []

    errors += _check_no_nulls(prices,  "prices")
    errors += _check_no_nulls(returns, "returns")
    errors += _check_monotonic_index(prices)
    errors += _check_no_duplicate_dates(prices)
    errors += _check_no_zero_prices(prices)
    errors += _check_return_bounds(returns)
    errors += _check_aligned_index(prices, returns)

    if errors:
        msg = "\n".join(f"  ✗ {e}" for e in errors)
        raise DataValidationError(f"Data validation failed:\n{msg}")

    log.info("All validation checks passed ✓")
    _print_summary(prices, returns)


# ── Individual checks ─────────────────────────────────────────────────────────

def _check_no_nulls(df: pd.DataFrame, name: str) -> list[str]:
    nulls = df.isna().sum()
    bad = nulls[nulls > 0]
    if bad.empty:
        return []
    return [f"{name} has NaN values: {bad.to_dict()}"]


def _check_monotonic_index(df: pd.DataFrame) -> list[str]:
    if not df.index.is_monotonic_increasing:
        return ["Date index is not sorted ascending"]
    return []


def _check_no_duplicate_dates(df: pd.DataFrame) -> list[str]:
    dupes = df.index[df.index.duplicated()].tolist()
    if dupes:
        return [f"Duplicate dates found: {dupes[:5]}"]
    return []


def _check_no_zero_prices(prices: pd.DataFrame) -> list[str]:
    errors = []
    for col in prices.columns:
        zeros = (prices[col] == 0).sum()
        if zeros:
            errors.append(f"{col} has {zeros} zero-price days")
    return errors


def _check_return_bounds(returns: pd.DataFrame) -> list[str]:
    """
    Log returns outside [-60%, +60%] on a single day are almost certainly
    data errors rather than real moves.
    """
    errors = []
    limit = 0.60
    for col in returns.columns:
        extremes = returns[col].abs() > limit
        if extremes.any():
            dates = returns.index[extremes].strftime("%Y-%m-%d").tolist()
            errors.append(
                f"{col}: {extremes.sum()} day(s) with |return| > {limit:.0%} → {dates}"
            )
    return errors


def _check_aligned_index(prices: pd.DataFrame, returns: pd.DataFrame) -> list[str]:
    """Prices and returns must share (almost) the same dates."""
    # Returns has one fewer row than prices (first row is NaN and was dropped)
    expected_len = len(prices) - 1
    if len(returns) != expected_len:
        return [
            f"Length mismatch: prices has {len(prices)} rows, "
            f"returns has {len(returns)} rows (expected {expected_len})"
        ]
    return []


# ── Summary table ─────────────────────────────────────────────────────────────

def _print_summary(prices: pd.DataFrame, returns: pd.DataFrame) -> None:
    print("\n" + "═" * 62)
    print("  DATA SUMMARY")
    print("═" * 62)
    print(f"  Date range : {prices.index[0].date()} → {prices.index[-1].date()}")
    print(f"  Trading days: {len(prices)}")
    print(f"  Tickers    : {len(prices.columns)}")
    print()
    print(f"  {'Ticker':<8} {'Start $':>10} {'End $':>10} {'Ann.Vol':>10} {'Total Ret':>10}")
    print("  " + "-" * 50)
    for col in prices.columns:
        start_px  = prices[col].iloc[0]
        end_px    = prices[col].iloc[-1]
        ann_vol   = returns[col].std() * (252 ** 0.5)
        total_ret = (end_px / start_px - 1)
        print(
            f"  {col:<8} {start_px:>10.2f} {end_px:>10.2f} "
            f"{ann_vol:>9.1%} {total_ret:>9.1%}"
        )
    print("═" * 62 + "\n")
