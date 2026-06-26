"""
main.py
-------
Entry point. Runs the full pipeline end to end.

Usage:
    python main.py

What happens:
    1. Load cleaned prices + returns from data/processed/
    2. Run the vol-scaled backtest (strategy/)
    3. Print performance summary to terminal
    4. (Next step: analysis/ notebooks for charts)
"""

import sys
from pathlib import Path

# Make sure data/ and strategy/ are importable
sys.path.insert(0, str(Path(__file__).parent / "data"))
sys.path.insert(0, str(Path(__file__).parent / "strategy"))

import pandas as pd
from cleaner import load_prices, load_returns
from backtest import run


def main():
    print("\nLoading data...")
    prices  = load_prices()
    returns = load_returns()

    print(f"Loaded {len(prices)} days × {len(prices.columns)} assets")
    print(f"Assets : {list(prices.columns)}")
    print(f"From   : {prices.index[0].date()}  →  {prices.index[-1].date()}")

    # Run the full backtest
    results = run(prices, returns)

    print("\nDone. Open analysis/ notebooks to see the charts.")
    return results


if __name__ == "__main__":
    main()
