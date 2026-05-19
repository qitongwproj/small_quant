from __future__ import annotations

from typing import Any

import pandas as pd


ASSETS = ["TQQQ", "SPY", "CASH"]


def run_backtest(
    features: pd.DataFrame,
    target_weights: pd.DataFrame,
    config: dict[str, Any],
) -> pd.DataFrame:
    start = pd.Timestamp(config["dates"]["backtest_start"])
    df = features.loc[features.index >= start].copy()
    targets = target_weights.loc[df.index, ASSETS].copy()

    actual_weights = targets.shift(int(config["execution"]["signal_lag_days"]))
    actual_weights = actual_weights.fillna({"TQQQ": 0.0, "SPY": 0.0, "CASH": 1.0})

    returns = pd.DataFrame(index=df.index)
    returns["TQQQ"] = df["tqqq_return"].fillna(0.0)
    returns["SPY"] = df["spy_return"].fillna(0.0)
    returns["CASH"] = df["cash_return"].fillna(0.0)

    previous = actual_weights.shift(1).fillna({"TQQQ": 0.0, "SPY": 0.0, "CASH": 1.0})
    turnover = (actual_weights - previous).abs().sum(axis=1)
    cost_rate = float(config["execution"]["cost_rate"])

    output = df.copy()
    for asset in ASSETS:
        output[f"target_weight_{asset.lower()}"] = targets[asset]
        output[f"weight_{asset.lower()}"] = actual_weights[asset]
        output[f"return_{asset.lower()}"] = returns[asset]

    output["turnover"] = turnover
    output["trading_cost"] = output["turnover"] * cost_rate
    output["portfolio_return_before_cost"] = (actual_weights * returns).sum(axis=1)
    output["portfolio_return"] = (
        output["portfolio_return_before_cost"] - output["trading_cost"]
    )
    output["portfolio_value"] = (1.0 + output["portfolio_return"]).cumprod()
    output["drawdown"] = output["portfolio_value"] / output["portfolio_value"].cummax() - 1.0

    benchmarks = build_benchmarks(output, config)
    return output.join(benchmarks)


def build_benchmarks(results: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    cost_rate = float(config["execution"]["cost_rate"])
    out = pd.DataFrame(index=results.index)

    out["benchmark_buy_hold_tqqq_return"] = results["return_tqqq"].fillna(0.0)
    out["benchmark_buy_hold_spy_return"] = results["return_spy"].fillna(0.0)
    out["benchmark_spy60_cash40_return"] = (
        0.6 * results["return_spy"].fillna(0.0) + 0.4 * results["return_cash"].fillna(0.0)
    )

    trend_target = pd.DataFrame(index=results.index)
    risk_on = results["spy_adj_close"] > results["spy_ma200"]
    trend_target["TQQQ"] = risk_on.astype(float)
    trend_target["SPY"] = 0.0
    trend_target["CASH"] = 1.0 - trend_target["TQQQ"]
    trend_actual = trend_target.shift(int(config["execution"]["signal_lag_days"])).fillna(
        {"TQQQ": 0.0, "SPY": 0.0, "CASH": 1.0}
    )
    previous = trend_actual.shift(1).fillna({"TQQQ": 0.0, "SPY": 0.0, "CASH": 1.0})
    trend_turnover = (trend_actual - previous).abs().sum(axis=1)
    out["benchmark_tqqq_cash_spy_ma200_return"] = (
        trend_actual["TQQQ"] * results["return_tqqq"].fillna(0.0)
        + trend_actual["CASH"] * results["return_cash"].fillna(0.0)
        - trend_turnover * cost_rate
    )

    for col in list(out.columns):
        value_col = col.replace("_return", "_value")
        out[value_col] = (1.0 + out[col]).cumprod()

    return out

