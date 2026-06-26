"""
strategy/__init__.py
--------------------
Public API for the strategy layer.

Other modules import from here:
    from strategy import run_backtest
"""

from backtest import run as run_backtest

__all__ = ["run_backtest"]
