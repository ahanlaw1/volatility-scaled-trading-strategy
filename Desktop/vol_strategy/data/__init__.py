"""
data/__init__.py
----------------
Public API for the data layer.

Other modules (strategy, analysis) import from here:

    from data import load_prices, load_returns
"""

from cleaner import load_prices, load_returns

__all__ = ["load_prices", "load_returns"]
