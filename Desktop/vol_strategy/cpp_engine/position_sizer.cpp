/**
 * position_sizer.cpp
 * ------------------
 * Implements volatility-scaled position sizing.
 */

#include "position_sizer.hpp"
#include <cmath>
#include <algorithm>
#include <stdexcept>
#include <limits>

namespace sizing {

static const double NaN = std::numeric_limits<double>::quiet_NaN();

// ── PositionSizer ─────────────────────────────────────────────────────────────

PositionSizer::PositionSizer(const SizerConfig& cfg) : cfg_(cfg)
{
    if (cfg_.vol_target <= 0.0)
        throw std::invalid_argument("PositionSizer: vol_target must be > 0");
    if (cfg_.max_leverage <= 0.0)
        throw std::invalid_argument("PositionSizer: max_leverage must be > 0");
    if (cfg_.capital <= 0.0)
        throw std::invalid_argument("PositionSizer: capital must be > 0");
}

double PositionSizer::compute_single(double vol, double signal) const
{
    // Flat signal → no position
    if (signal == 0.0) return 0.0;

    // NaN vol → cannot size → stay flat (safety)
    if (std::isnan(vol) || vol <= 0.0) return 0.0;

    // Core formula: scale = vol_target / current_vol
    double scale = cfg_.vol_target / vol;

    // Apply leverage cap
    scale = std::min(scale, cfg_.max_leverage);

    return scale * signal;   // signed: positive = long, negative = short
}

std::vector<double> PositionSizer::compute(
    const std::vector<double>& vol_series,
    const std::vector<double>& signal,
    const std::vector<double>& price_series) const
{
    const int n = static_cast<int>(vol_series.size());

    if (static_cast<int>(signal.size()) != n ||
        static_cast<int>(price_series.size()) != n)
        throw std::invalid_argument(
            "PositionSizer::compute: all input vectors must have equal length");

    std::vector<double> positions(n, 0.0);

    for (int i = 0; i < n; ++i) {
        positions[i] = compute_single(vol_series[i], signal[i]);
    }

    return positions;
}

// ── compute_pnl ───────────────────────────────────────────────────────────────

std::vector<double> compute_pnl(
    const std::vector<double>& positions,
    const std::vector<double>& prices,
    double capital)
{
    const int n = static_cast<int>(positions.size());
    if (static_cast<int>(prices.size()) != n)
        throw std::invalid_argument("compute_pnl: positions and prices must match in length");

    if (n < 2) return {};

    // P&L has n-1 values (we need price[t] and price[t-1])
    std::vector<double> pnl(n - 1, 0.0);

    for (int t = 1; t < n; ++t) {
        if (prices[t - 1] <= 0.0) {
            pnl[t - 1] = NaN;
            continue;
        }
        // position[t-1] = fraction of capital held overnight into day t
        // return on day t = price[t] / price[t-1] - 1
        double daily_return = prices[t] / prices[t - 1] - 1.0;
        pnl[t - 1] = positions[t - 1] * capital * daily_return;
    }

    return pnl;
}

} // namespace sizing
