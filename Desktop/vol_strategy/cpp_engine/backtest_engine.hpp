#pragma once
/**
 * backtest_engine.hpp
 * -------------------
 * Fast C++ backtest loop.
 *
 * Why run the backtest in C++?
 *   A Python loop over 2,500 trading days × 5 assets × 50 parameter
 *   combinations = 625,000 iterations. In Python that takes seconds.
 *   In C++ it takes milliseconds. For parameter sweeps this matters.
 *
 * Design:
 *   The engine takes pre-computed signals and volatility series from Python,
 *   runs the position sizing and P&L calculation in one tight loop, and
 *   returns equity curves back to Python for plotting and analysis.
 *
 * It deliberately does NOT re-implement signal generation or vol estimation —
 * those are already in volatility.hpp / position_sizer.hpp.
 * This engine is purely the "simulate trading" step.
 */

#include <vector>
#include <string>
#include <unordered_map>

namespace backtest {

// ── Input / Output structs ────────────────────────────────────────────────────

struct AssetData {
    std::string ticker;
    std::vector<double> prices;      // adjusted close, length T
    std::vector<double> returns;     // log returns, length T
    std::vector<double> vol;         // annualised vol, length T (from vol engine)
    std::vector<double> signal;      // +1 / 0 / -1, length T
};

struct BacktestConfig {
    double initial_capital = 100'000.0;  // starting portfolio value
    double vol_target      = 0.15;       // 15% annualised target vol per asset
    double max_leverage    = 2.0;        // max fraction of capital per asset
    double transaction_cost = 0.001;     // 0.1% one-way cost (applied on position change)
    bool   equal_weight    = true;       // split capital equally across assets
};

struct BacktestResult {
    std::vector<double> equity_curve;       // portfolio value at each time step
    std::vector<double> daily_pnl;          // dollar P&L each day
    std::vector<double> daily_returns;      // portfolio % returns
    double total_return;
    double annualised_return;
    double annualised_vol;
    double sharpe_ratio;
    double max_drawdown;
    int    num_days;
    int    num_assets;
};

// ── Engine ────────────────────────────────────────────────────────────────────

class BacktestEngine {
public:
    explicit BacktestEngine(const BacktestConfig& cfg = BacktestConfig{});

    /**
     * Run a full backtest over multiple assets.
     *
     * @param assets   Vector of per-asset data (prices, returns, vol, signal).
     * @return         Aggregated portfolio results.
     */
    BacktestResult run(const std::vector<AssetData>& assets) const;

    /**
     * Run backtest for a single asset (useful for isolated testing).
     */
    BacktestResult run_single(const AssetData& asset) const;

    const BacktestConfig& config() const { return cfg_; }

private:
    BacktestConfig cfg_;

    // Compute per-asset position sizes using volatility scaling
    std::vector<double> size_positions(
        const std::vector<double>& vol,
        const std::vector<double>& signal,
        double asset_capital
    ) const;

    // Compute transaction costs from position changes
    std::vector<double> transaction_costs(
        const std::vector<double>& positions,
        const std::vector<double>& prices,
        double asset_capital
    ) const;

    // Aggregate per-asset equity curves into portfolio curve
    BacktestResult aggregate(
        const std::vector<std::vector<double>>& asset_pnls,
        int num_days,
        int num_assets
    ) const;
};

} // namespace backtest
