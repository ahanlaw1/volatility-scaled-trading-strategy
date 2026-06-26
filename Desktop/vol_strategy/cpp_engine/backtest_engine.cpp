/**
 * backtest_engine.cpp
 * -------------------
 * Implements the fast C++ backtest simulation loop.
 */

#include "backtest_engine.hpp"
#include "position_sizer.hpp"
#include <cmath>
#include <numeric>
#include <algorithm>
#include <stdexcept>
#include <limits>

namespace backtest {

static const double NaN = std::numeric_limits<double>::quiet_NaN();
constexpr double ANNUALISE = 15.8745;   // sqrt(252)

// ── Constructor ───────────────────────────────────────────────────────────────

BacktestEngine::BacktestEngine(const BacktestConfig& cfg) : cfg_(cfg)
{
    if (cfg_.initial_capital <= 0.0)
        throw std::invalid_argument("BacktestEngine: initial_capital must be > 0");
    if (cfg_.vol_target <= 0.0)
        throw std::invalid_argument("BacktestEngine: vol_target must be > 0");
}

// ── Public: run (multi-asset) ─────────────────────────────────────────────────

BacktestResult BacktestEngine::run(const std::vector<AssetData>& assets) const
{
    if (assets.empty())
        throw std::invalid_argument("BacktestEngine::run: no assets provided");

    const int T = static_cast<int>(assets[0].prices.size());
    for (const auto& a : assets) {
        if (static_cast<int>(a.prices.size()) != T)
            throw std::invalid_argument(
                "BacktestEngine::run: all assets must have the same length");
    }

    const int N = static_cast<int>(assets.size());

    // Split capital equally across assets (if equal_weight)
    double asset_capital = cfg_.equal_weight
        ? cfg_.initial_capital / N
        : cfg_.initial_capital;   // caller controls allocation externally

    // Run per-asset P&L simulation
    std::vector<std::vector<double>> asset_pnls;
    asset_pnls.reserve(N);

    for (const auto& asset : assets) {
        // 1. Size positions using vol scaling
        auto positions = size_positions(asset.vol, asset.signal, asset_capital);

        // 2. Compute gross P&L
        auto pnl = sizing::compute_pnl(positions, asset.prices, asset_capital);

        // 3. Subtract transaction costs
        auto costs = transaction_costs(positions, asset.prices, asset_capital);

        for (int t = 0; t < static_cast<int>(pnl.size()); ++t)
            pnl[t] -= costs[t];

        asset_pnls.push_back(std::move(pnl));
    }

    return aggregate(asset_pnls, T, N);
}

// ── Public: run_single ────────────────────────────────────────────────────────

BacktestResult BacktestEngine::run_single(const AssetData& asset) const
{
    return run({asset});
}

// ── Private helpers ───────────────────────────────────────────────────────────

std::vector<double> BacktestEngine::size_positions(
    const std::vector<double>& vol,
    const std::vector<double>& signal,
    double asset_capital) const
{
    sizing::SizerConfig scfg;
    scfg.vol_target   = cfg_.vol_target;
    scfg.max_leverage = cfg_.max_leverage;
    scfg.capital      = asset_capital;

    sizing::PositionSizer sizer(scfg);

    const int n = static_cast<int>(vol.size());
    std::vector<double> positions(n, 0.0);
    for (int i = 0; i < n; ++i)
        positions[i] = sizer.compute_single(vol[i], signal[i]);

    return positions;
}

std::vector<double> BacktestEngine::transaction_costs(
    const std::vector<double>& positions,
    const std::vector<double>& prices,
    double asset_capital) const
{
    const int n = static_cast<int>(positions.size());
    if (n < 2) return {};

    std::vector<double> costs(n - 1, 0.0);

    for (int t = 1; t < n; ++t) {
        double pos_change   = std::abs(positions[t] - positions[t - 1]);
        double notional     = pos_change * asset_capital;
        costs[t - 1]        = notional * cfg_.transaction_cost;
    }

    return costs;
}

BacktestResult BacktestEngine::aggregate(
    const std::vector<std::vector<double>>& asset_pnls,
    int num_days,
    int num_assets) const
{
    if (asset_pnls.empty()) return {};

    const int pnl_len = static_cast<int>(asset_pnls[0].size());   // T-1

    // Sum P&L across assets day by day
    std::vector<double> portfolio_pnl(pnl_len, 0.0);
    for (const auto& pnl : asset_pnls) {
        for (int t = 0; t < pnl_len; ++t) {
            if (!std::isnan(pnl[t]))
                portfolio_pnl[t] += pnl[t];
        }
    }

    // Build equity curve
    std::vector<double> equity(pnl_len + 1);
    equity[0] = cfg_.initial_capital;
    for (int t = 0; t < pnl_len; ++t)
        equity[t + 1] = equity[t] + portfolio_pnl[t];

    // Daily portfolio returns
    std::vector<double> daily_returns(pnl_len);
    for (int t = 0; t < pnl_len; ++t)
        daily_returns[t] = portfolio_pnl[t] / equity[t];

    // ── Summary statistics ────────────────────────────────────────────────────

    double total_return = (equity.back() - cfg_.initial_capital) / cfg_.initial_capital;

    // Annualised return using CAGR
    double years = pnl_len / 252.0;
    double ann_return = (years > 0)
        ? std::pow(1.0 + total_return, 1.0 / years) - 1.0
        : 0.0;

    // Annualised volatility of daily returns
    double mean_ret = std::accumulate(daily_returns.begin(), daily_returns.end(), 0.0)
                      / daily_returns.size();
    double sq_sum = 0.0;
    for (double r : daily_returns) {
        double d = r - mean_ret;
        sq_sum += d * d;
    }
    double ann_vol = std::sqrt(sq_sum / (daily_returns.size() - 1)) * ANNUALISE;

    // Sharpe ratio (assume risk-free = 0 for simplicity; subtract in Python if needed)
    double sharpe = (ann_vol > 0) ? ann_return / ann_vol : 0.0;

    // Maximum drawdown
    double peak = equity[0];
    double max_dd = 0.0;
    for (double v : equity) {
        if (v > peak) peak = v;
        double dd = (peak - v) / peak;
        if (dd > max_dd) max_dd = dd;
    }

    return BacktestResult{
        .equity_curve      = std::move(equity),
        .daily_pnl         = std::move(portfolio_pnl),
        .daily_returns     = std::move(daily_returns),
        .total_return      = total_return,
        .annualised_return = ann_return,
        .annualised_vol    = ann_vol,
        .sharpe_ratio      = sharpe,
        .max_drawdown      = max_dd,
        .num_days          = num_days,
        .num_assets        = num_assets,
    };
}

} // namespace backtest
