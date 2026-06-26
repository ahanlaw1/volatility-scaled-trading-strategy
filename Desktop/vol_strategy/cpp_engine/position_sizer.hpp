#pragma once
/**
 * position_sizer.hpp
 * ------------------
 * Declarations for volatility-scaled position sizing.
 *
 * Core idea (the whole point of the project):
 *
 *   position_size = (vol_target / current_vol) * capital * signal_direction
 *
 * Where:
 *   vol_target      — desired annualised portfolio volatility (e.g. 0.15 = 15%)
 *   current_vol     — rolling/EWMA vol estimate from volatility.hpp
 *   capital         — total capital allocated to this asset (e.g. $100,000)
 *   signal_direction — +1 (long), -1 (short), or 0 (flat)
 *
 * When volatility is HIGH  → position shrinks  → less risk
 * When volatility is LOW   → position grows    → more risk
 * Result: constant risk exposure regardless of market regime.
 *
 * Additional features:
 *   - Max leverage cap (never risk more than X× capital)
 *   - Per-asset position limits
 *   - Whole-unit rounding (for equities that trade in shares)
 */

#include <vector>
#include <stdexcept>

namespace sizing {

struct SizerConfig {
    double vol_target    = 0.15;   // 15% annualised target volatility
    double max_leverage  = 2.0;    // never exceed 2× capital in any one asset
    double capital       = 1.0;    // normalised (1.0 = 100% of allocated capital)
};

class PositionSizer {
public:
    explicit PositionSizer(const SizerConfig& cfg = SizerConfig{});

    /**
     * Compute a series of position sizes given a vol series and signal.
     *
     * @param vol_series   Annualised volatility at each time step.
     * @param signal       Direction at each step: +1, 0, or -1.
     * @param price_series Asset price at each step (used for share-count calc).
     * @return             Fractional position size as proportion of capital.
     *                     Clamped to [-max_leverage, +max_leverage].
     */
    std::vector<double> compute(
        const std::vector<double>& vol_series,
        const std::vector<double>& signal,
        const std::vector<double>& price_series
    ) const;

    /**
     * Single-step version — useful when running live or step-by-step backtest.
     *
     * @param vol        Current annualised volatility.
     * @param signal     +1, 0, or -1.
     * @return           Fraction of capital to deploy.
     */
    double compute_single(double vol, double signal) const;

    const SizerConfig& config() const { return cfg_; }

private:
    SizerConfig cfg_;
};

/**
 * Given fractional positions and a price series, compute the daily
 * dollar P&L of a position (needed by the backtest engine).
 *
 * pnl[t] = position[t-1] * capital * (price[t] / price[t-1] - 1)
 *
 * @param positions    Fractional position sizes.
 * @param prices       Asset prices aligned to same dates.
 * @param capital      Dollar capital.
 * @return             Daily dollar P&L series (length = positions.size() - 1).
 */
std::vector<double> compute_pnl(
    const std::vector<double>& positions,
    const std::vector<double>& prices,
    double capital
);

} // namespace sizing
