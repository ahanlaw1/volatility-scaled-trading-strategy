/**
 * volatility.cpp
 * --------------
 * Implementations of RollingVol and EwmaVol.
 *
 * Why C++ for this?
 *   These functions are called once per asset per backtest step.
 *   With 10 years of daily data across 5 assets and parameter sweeps,
 *   that is millions of iterations. C++ is ~50-100x faster than
 *   equivalent Python loops.
 */

#include "volatility.hpp"
#include <numeric>
#include <limits>
#include <algorithm>

namespace vol {

static const double NaN = std::numeric_limits<double>::quiet_NaN();

// ── RollingVol ────────────────────────────────────────────────────────────────

RollingVol::RollingVol(int window, int min_periods)
    : window_(window)
    , min_periods_(min_periods < 0 ? window : min_periods)
{
    if (window_ < 2)
        throw std::invalid_argument("RollingVol: window must be >= 2");
    if (min_periods_ > window_)
        throw std::invalid_argument("RollingVol: min_periods cannot exceed window");
}

std::vector<double> RollingVol::compute(const std::vector<double>& returns) const
{
    const int n = static_cast<int>(returns.size());
    std::vector<double> result(n, NaN);

    for (int i = 0; i < n; ++i) {
        // Window spans [start, i] inclusive
        int start      = std::max(0, i - window_ + 1);
        int count      = i - start + 1;

        if (count < min_periods_)
            continue;   // leave as NaN

        // Compute mean
        double sum = 0.0;
        for (int j = start; j <= i; ++j)
            sum += returns[j];
        double mean = sum / count;

        // Compute variance (sample: divide by count-1)
        double sq_sum = 0.0;
        for (int j = start; j <= i; ++j) {
            double diff = returns[j] - mean;
            sq_sum += diff * diff;
        }

        double variance = sq_sum / (count - 1);
        double daily_vol = std::sqrt(variance);

        // Annualise and apply floor
        result[i] = std::max(daily_vol * ANNUALISE, MIN_VOL);
    }

    return result;
}

// ── EwmaVol ───────────────────────────────────────────────────────────────────

EwmaVol::EwmaVol(double lambda_) : lambda_(lambda_)
{
    if (lambda_ <= 0.0 || lambda_ >= 1.0)
        throw std::invalid_argument("EwmaVol: lambda must be in (0, 1)");
}

std::vector<double> EwmaVol::compute(const std::vector<double>& returns) const
{
    const int n = static_cast<int>(returns.size());
    if (n == 0) return {};

    std::vector<double> result(n);

    // Seed: initialise with the first squared return
    double var = returns[0] * returns[0];
    result[0]  = std::max(std::sqrt(var) * ANNUALISE, MIN_VOL);

    for (int i = 1; i < n; ++i) {
        // EWMA recursion: var_t = λ * var_{t-1} + (1-λ) * r_t²
        var       = lambda_ * var + (1.0 - lambda_) * returns[i] * returns[i];
        result[i] = std::max(std::sqrt(var) * ANNUALISE, MIN_VOL);
    }

    return result;
}

// ── blend_max ─────────────────────────────────────────────────────────────────

std::vector<double> blend_max(
    const std::vector<double>& rolling,
    const std::vector<double>& ewma)
{
    if (rolling.size() != ewma.size())
        throw std::invalid_argument("blend_max: vectors must have equal length");

    const int n = static_cast<int>(rolling.size());
    std::vector<double> result(n);

    for (int i = 0; i < n; ++i) {
        // If rolling is NaN (warm-up period), fall back to EWMA
        if (std::isnan(rolling[i]))
            result[i] = ewma[i];
        else
            result[i] = std::max(rolling[i], ewma[i]);
    }

    return result;
}

} // namespace vol
