
# Volatility-Scaled Trading Strategy

A systematic, risk-first quantitative trading strategy built in **Python** and **C++**.

The core insight: controlling risk is more valuable than improving signals. A simple moving average crossover signal is combined with dynamic position sizing driven by real-time volatility estimates — producing a strategy that targets constant risk exposure regardless of market regime.

## Results (2015–2024, 5 assets)

| Metric | Vol-Scaled | Unscaled |
|--------|-----------|----------|
| Sharpe Ratio | 0.03 | 0.00 |
| Max Drawdown | -12.5% | -17.1% |
| Ann. Return | +4.1% | +3.7% |
| Ann. Volatility | 7.2% | 9.1% |

## Project Structure

| Folder | Language | Purpose |
|--------|----------|---------|
| `data/` | Python | Downloads, cleans and validates market data |
| `cpp_engine/` | C++ | Volatility estimation, position sizing, backtest loop |
| `strategy/` | Python | Signals, vol scaling, portfolio P&L, metrics, regimes |
| `analysis/` | Python | Jupyter notebooks and charts |
| `live/` | Python | Paper trading demo |

**Key files:**

| File | Purpose |
|------|---------|
| `data/fetch_data.py` | Downloads and caches price data via yfinance |
| `data/cleaner.py` | Forward-fills gaps, computes log returns |
| `cpp_engine/volatility.cpp` | Rolling and EWMA volatility estimators |
| `cpp_engine/position_sizer.cpp` | Vol-target position sizing formula |
| `cpp_engine/backtest_engine.cpp` | High-performance simulation loop |
| `cpp_engine/bindings.cpp` | pybind11 Python/C++ bridge |
| `strategy/signals.py` | Moving average crossover signal |
| `strategy/vol_scaler.py` | Calls C++ engine, returns scaled positions |
| `strategy/metrics.py` | Sharpe, drawdown, Calmar, win rate |
| `strategy/regime_detector.py` | Labels Low / Medium / High vol regimes |
| `main.py` | Entry point — runs the full pipeline |
## Strategy Logic

**1. Log returns:**

r_t = ln(P_t / P_{t-1})

**2. Volatility (blended — conservative max of rolling and EWMA):**
Rolling: σ_t = std(r_{t-19}...r_t) × √252

EWMA:    var_t = 0.94 × var_{t-1} + 0.06 × r_t²

**3. Signal (MA crossover):**
signal = +1 if MA_50 > MA_200 else -1

**4. Position sizing (the core formula):**
position = min(vol_target / σ_t, max_leverage) × signal

When vol spikes (e.g. COVID March 2020), positions automatically shrink. No prediction required — pure risk management.

## Setup

**Requirements:**
- Python 3.11+
- C++ compiler with C++20 support (clang++ or g++)
- pybind11

**Install dependencies:**
```bash
pip install pandas numpy yfinance matplotlib jupyter pybind11 setuptools
```

**Build the C++ engine:**
```bash
python setup.py build_ext --inplace
```

**Fetch market data:**
```bash
cd data && python fetch_data.py && cd ..
```

**Run the backtest:**
```bash
python main.py
```

**Run paper trading demo:**
```bash
python live/demo_paper_trader.py
```

## Analysis Notebooks

Open Jupyter and run the notebooks in order:

```bash
jupyter notebook
```

| Notebook | Contents |
|----------|----------|
| `01_backtest_results.ipynb` | Equity curves, drawdown, performance table |
| `02_volatility_study.ipynb` | Vol estimators, position scaling effect |
| `03_eda.ipynb` | Price history, correlations, return distributions |
| `04_regime_analysis.ipynb` | Performance by Low/Medium/High vol regime |

## Tech Stack

- **Python** — data pipeline, strategy logic, analysis
- **C++20** — volatility estimation, position sizing, backtest loop
- **pybind11** — Python/C++ interoperability
- **pandas / numpy** — data manipulation
- **yfinance** — market data
- **Matplotlib** — visualisation
- **Jupyter** — analysis notebooks

## Assets

SPY (S&P 500) · QQQ (Nasdaq 100) · GLD (Gold) · TLT (20yr Treasury) · EEM (Emerging Markets)

---

*Built as a quantitative finance portfolio project. Not financial advice.*