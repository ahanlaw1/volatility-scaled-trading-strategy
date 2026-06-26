#pragma once
/**
 * volatility.hpp
 * --------------
 * Declarations for rolling volatility estimators.
 *
 * Two estimators are provided:
 *
 *  1. RollingVol   — simple rolling standard deviation of log-returns
 *                    over a fixed window (e.g. 20 days).
 *                    Fast, transparent, easy to explain.
 *
 *  2. EwmaVol      — exponentially weighted moving average volatility.
 *                    More weight on recent observations; reacts faster
 *                    to vol spikes. Used in RiskMetrics / many real desks.
 *
 * Both return ANNUALISED volatility (multiplied by sqrt(252)).
 */

#include <vector>
#include <stdexcept>
#include <cmath>
#include <string>

namespace vol {

// ── Constants ────────────────────────────────────────────────────────────────

constexpr double ANNUALISE = 15.8745;   // sqrt(252)
constexpr double MIN_VOL   = 1e-8;      // floor to avoid division by zero

// ── Rolling standard-deviation volatility ────────────────────────────────────

class RollingVol {
public:
    /**
     * @param window   Number of days in the rolling window (e.g. 20).
     * @param min_periods  Minimum observations before we emit a value
     *                     (defaults to window). Earlier values are NaN.
     */
    explicit RollingVol(int window, int min_periods = -1);

    /**
     * Compute rolling annualised volatility for a series of log-returns.
     *
     * @param returns  Daily log-returns, ordered oldest → newest.
     * @return         Vector of same length; NaN where insufficient data.
     */
    std::vector<double> compute(const std::vector<double>& returns) const;

    int window()      const { return window_; }
    int min_periods() const { return min_periods_; }

private:
    int window_;
    int min_periods_;
};

// ── EWMA volatility ───────────────────────────────────────────────────────────

class EwmaVol {
public:
    /**
     * @param lambda_  Decay factor (0 < lambda < 1).
     *                 Common values: 0.94 (daily, RiskMetrics),
     *                                0.97 (slower decay, monthly).
     *                 Higher lambda = more weight on older observations.
     */
    explicit EwmaVol(double lambda_ = 0.94);

    /**
     * Compute EWMA annualised volatility for a series of log-returns.
     *
     * Seed: first variance = first return squared.
     * Recursion: var_t = lambda * var_{t-1} + (1 - lambda) * r_t^2
     *
     * @param returns  Daily log-returns, ordered oldest → newest.
     * @return         Vector of same length.
     */
    std::vector<double> compute(const std::vector<double>& returns) const;

    double lambda() const { return lambda_; }

private:
    double lambda_;
};

// ── Utility ───────────────────────────────────────────────────────────────────

/**
 * Choose volatility estimate at each date as the higher of the two
 * estimators. Conservative blending: use the worst-case vol.
 *
 * @param rolling  Output of RollingVol::compute
 * @param ewma     Output of EwmaVol::compute
 * @return         Element-wise maximum, NaN propagated from rolling.
 */
std::vector<double> blend_max(
    const std::vector<double>& rolling,
    const std::vector<double>& ewma
);

} // namespace vol
