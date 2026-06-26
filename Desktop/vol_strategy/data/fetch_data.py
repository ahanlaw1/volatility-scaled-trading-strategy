"""
data/fetch_data.py
------------------
Entry point for the entire data pipeline.

Run this once before doing anything else:
    cd data/
    python fetch_data.py

What it does, in order:
    1. Download raw prices from yfinance  (downloader.py)
    2. Clean and compute returns           (cleaner.py)
    3. Validate the output                 (validator.py)

Options:
    --force   Re-download even if cached data exists
    --no-val  Skip validation (faster, use when iterating)
"""

import argparse
import logging
import sys
from pathlib import Path

# Allow running directly from the data/ directory
sys.path.insert(0, str(Path(__file__).parent))

import downloader
import cleaner
import validator

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def run(force: bool = False, skip_validation: bool = False) -> None:
    """Full data pipeline: download → clean → validate."""

    # 1. Download
    log.info("━━━ Step 1/3 : Download ━━━━━━━━━━━━━━━━━━━━━━")
    raw_prices = downloader.download(force=force)

    # 2. Clean
    log.info("━━━ Step 2/3 : Clean ━━━━━━━━━━━━━━━━━━━━━━━━━")
    prices, returns = cleaner.clean(raw=raw_prices)

    # 3. Validate
    if not skip_validation:
        log.info("━━━ Step 3/3 : Validate ━━━━━━━━━━━━━━━━━━━━━━")
        validator.validate(prices, returns)
    else:
        log.info("━━━ Step 3/3 : Validation skipped ━━━━━━━━━━━━")

    log.info("Data pipeline complete. Files written to data/processed/")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download and clean market data for the vol-scaling strategy."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download data even if a local cache exists.",
    )
    parser.add_argument(
        "--no-val",
        action="store_true",
        help="Skip the validation step.",
    )
    args = parser.parse_args()
    run(force=args.force, skip_validation=args.no_val)


if __name__ == "__main__":
    main()
