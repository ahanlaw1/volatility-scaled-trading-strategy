"""
strategy/config.py
------------------
All strategy parameters in one place.
Edit this file to tune the strategy — nothing else needs to change.
"""

# ── Volatility estimation ─────────────────────────────────────────────────────
VOL_WINDOW       = 20       # rolling vol lookback in days (~1 trading month)
EWMA_LAMBDA      = 0.94     # EWMA decay factor (RiskMetrics standard)
USE_BLEND        = True     # True = max(rolling, ewma); False = rolling only

# ── Signal: Moving average crossover ─────────────────────────────────────────
FAST_MA          = 50       # fast moving average window (days)
SLOW_MA          = 200      # slow moving average window (days)
# Signal = +1 when fast > slow (uptrend), -1 when fast < slow (downtrend)

# ── Position sizing ───────────────────────────────────────────────────────────
VOL_TARGET       = 0.15     # 15% annualised target volatility per asset
MAX_LEVERAGE     = 2.0      # never exceed 2x capital in any single asset
INITIAL_CAPITAL  = 100_000  # starting portfolio value in dollars

# ── Transaction costs ─────────────────────────────────────────────────────────
TRANSACTION_COST = 0.001    # 0.1% one-way cost (realistic for ETFs)

# ── Regime detection ─────────────────────────────────────────────────────────
# Volatility thresholds for labelling market regimes
VOL_REGIME_LOW   = 0.10     # below 10% annualised = low vol / calm market
VOL_REGIME_HIGH  = 0.25     # above 25% annualised = high vol / crisis

# ── Comparison backtest ───────────────────────────────────────────────────────
# The unscaled strategy just uses a fixed position size for comparison
UNSCALED_POSITION = 1.0     # always fully invested (no vol scaling)
