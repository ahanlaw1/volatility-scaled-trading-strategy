/**
 * bindings.cpp
 *
 * After building (see CMakeLists.txt / setup.py), Python can do:
 *
 *     import vol_engine
 *
 *     # Compute rolling vol
 *     rv = vol_engine.RollingVol(window=20)
 *     vols = rv.compute(returns_list)
 *
 *     # Compute EWMA vol
 *     ew = vol_engine.EwmaVol(lambda_=0.94)
 *     vols = ew.compute(returns_list)
 *
 *     # Size positions
 *     cfg = vol_engine.SizerConfig()
 *     cfg.vol_target = 0.15
 *     sizer = vol_engine.PositionSizer(cfg)
 *     positions = sizer.compute(vols, signals, prices)
 *
 *     # Run full backtest
 *     asset = vol_engine.AssetData()
 *     asset.ticker  = "SPY"
 *     asset.prices  = prices_list
 *     asset.returns = returns_list
 *     asset.vol     = vols_list
 *     asset.signal  = signals_list
 *
 *     bcfg = vol_engine.BacktestConfig()
 *     engine = vol_engine.BacktestEngine(bcfg)
 *     result = engine.run([asset])
 *     print(result.sharpe_ratio, result.max_drawdown)
 */

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>        // automatic list <-> std::vector conversion

#include "volatility.hpp"
#include "position_sizer.hpp"
#include "backtest_engine.hpp"

namespace py = pybind11;

PYBIND11_MODULE(vol_engine, m) {

    m.doc() = "Volatility-scaled trading strategy C++ engine";

    // ── vol::RollingVol ───────────────────────────────────────────────────────
    py::class_<vol::RollingVol>(m, "RollingVol",
        "Rolling standard-deviation volatility estimator.")
        .def(py::init<int, int>(),
             py::arg("window"),
             py::arg("min_periods") = -1)
        .def("compute", &vol::RollingVol::compute,
             py::arg("returns"),
             "Compute annualised rolling vol. Returns list of floats (NaN during warm-up).")
        .def_property_readonly("window",      &vol::RollingVol::window)
        .def_property_readonly("min_periods", &vol::RollingVol::min_periods);

    // ── vol::EwmaVol ──────────────────────────────────────────────────────────
    py::class_<vol::EwmaVol>(m, "EwmaVol",
        "Exponentially weighted moving average volatility estimator.")
        .def(py::init<double>(),
             py::arg("lambda_") = 0.94)
        .def("compute", &vol::EwmaVol::compute,
             py::arg("returns"),
             "Compute annualised EWMA vol. No NaN values (starts from day 0).")
        .def_property_readonly("lambda_", &vol::EwmaVol::lambda);

    // ── vol::blend_max ────────────────────────────────────────────────────────
    m.def("blend_max", &vol::blend_max,
          py::arg("rolling"), py::arg("ewma"),
          "Element-wise max of rolling and EWMA vol. Falls back to EWMA during warm-up.");

    // ── sizing::SizerConfig ───────────────────────────────────────────────────
    py::class_<sizing::SizerConfig>(m, "SizerConfig",
        "Configuration for PositionSizer.")
        .def(py::init<>())
        .def_readwrite("vol_target",   &sizing::SizerConfig::vol_target)
        .def_readwrite("max_leverage", &sizing::SizerConfig::max_leverage)
        .def_readwrite("capital",      &sizing::SizerConfig::capital);

    // ── sizing::PositionSizer ─────────────────────────────────────────────────
    py::class_<sizing::PositionSizer>(m, "PositionSizer",
        "Volatility-scaled position sizer.")
        .def(py::init<const sizing::SizerConfig&>(),
             py::arg("config") = sizing::SizerConfig{})
        .def("compute", &sizing::PositionSizer::compute,
             py::arg("vol_series"), py::arg("signal"), py::arg("price_series"),
             "Compute position sizes for a full series.")
        .def("compute_single", &sizing::PositionSizer::compute_single,
             py::arg("vol"), py::arg("signal"),
             "Compute a single position size (useful for live/step-through use).");

    // ── sizing::compute_pnl ───────────────────────────────────────────────────
    m.def("compute_pnl", &sizing::compute_pnl,
          py::arg("positions"), py::arg("prices"), py::arg("capital"),
          "Compute daily dollar P&L from positions and prices.");

    // ── backtest::AssetData ───────────────────────────────────────────────────
    py::class_<backtest::AssetData>(m, "AssetData",
        "Per-asset input data for the backtest engine.")
        .def(py::init<>())
        .def_readwrite("ticker",  &backtest::AssetData::ticker)
        .def_readwrite("prices",  &backtest::AssetData::prices)
        .def_readwrite("returns", &backtest::AssetData::returns)
        .def_readwrite("vol",     &backtest::AssetData::vol)
        .def_readwrite("signal",  &backtest::AssetData::signal);

    // ── backtest::BacktestConfig ──────────────────────────────────────────────
    py::class_<backtest::BacktestConfig>(m, "BacktestConfig",
        "Configuration for BacktestEngine.")
        .def(py::init<>())
        .def_readwrite("initial_capital",    &backtest::BacktestConfig::initial_capital)
        .def_readwrite("vol_target",         &backtest::BacktestConfig::vol_target)
        .def_readwrite("max_leverage",       &backtest::BacktestConfig::max_leverage)
        .def_readwrite("transaction_cost",   &backtest::BacktestConfig::transaction_cost)
        .def_readwrite("equal_weight",       &backtest::BacktestConfig::equal_weight);

    // ── backtest::BacktestResult ──────────────────────────────────────────────
    py::class_<backtest::BacktestResult>(m, "BacktestResult",
        "Results returned from BacktestEngine::run.")
        .def(py::init<>())
        .def_readonly("equity_curve",      &backtest::BacktestResult::equity_curve)
        .def_readonly("daily_pnl",         &backtest::BacktestResult::daily_pnl)
        .def_readonly("daily_returns",     &backtest::BacktestResult::daily_returns)
        .def_readonly("total_return",      &backtest::BacktestResult::total_return)
        .def_readonly("annualised_return", &backtest::BacktestResult::annualised_return)
        .def_readonly("annualised_vol",    &backtest::BacktestResult::annualised_vol)
        .def_readonly("sharpe_ratio",      &backtest::BacktestResult::sharpe_ratio)
        .def_readonly("max_drawdown",      &backtest::BacktestResult::max_drawdown)
        .def_readonly("num_days",          &backtest::BacktestResult::num_days)
        .def_readonly("num_assets",        &backtest::BacktestResult::num_assets)
        .def("__repr__", [](const backtest::BacktestResult& r) {
            return "<BacktestResult sharpe=" + std::to_string(r.sharpe_ratio)
                 + " maxDD=" + std::to_string(r.max_drawdown)
                 + " annRet=" + std::to_string(r.annualised_return) + ">";
        });

    // ── backtest::BacktestEngine ──────────────────────────────────────────────
    py::class_<backtest::BacktestEngine>(m, "BacktestEngine",
        "Fast C++ backtest simulation engine.")
        .def(py::init<const backtest::BacktestConfig&>(),
             py::arg("config") = backtest::BacktestConfig{})
        .def("run", &backtest::BacktestEngine::run,
             py::arg("assets"),
             "Run multi-asset backtest. Returns BacktestResult.")
        .def("run_single", &backtest::BacktestEngine::run_single,
             py::arg("asset"),
             "Run single-asset backtest. Returns BacktestResult.");
}
