from __future__ import annotations

import math

import pandas as pd


def summarize_returns(returns: pd.Series, value: pd.Series | None = None) -> dict[str, float]:
    returns = returns.dropna()
    if value is None:
        value = (1.0 + returns).cumprod()
    value = value.dropna()
    if returns.empty or value.empty:
        return empty_summary()

    years = max((value.index[-1] - value.index[0]).days / 365.25, 1 / 252)
    final_value = float(value.iloc[-1])
    cagr = final_value ** (1 / years) - 1 if final_value > 0 else math.nan
    annual_vol = float(returns.std(ddof=0) * math.sqrt(252))
    downside = returns[returns < 0]
    downside_vol = float(downside.std(ddof=0) * math.sqrt(252)) if len(downside) else 0.0
    drawdown = value / value.cummax() - 1.0
    max_drawdown = float(drawdown.min())
    sharpe = cagr / annual_vol if annual_vol > 0 else math.nan
    sortino = cagr / downside_vol if downside_vol > 0 else math.nan
    calmar = cagr / abs(max_drawdown) if max_drawdown < 0 else math.nan
    return {
        "total_return": final_value - 1,
        "cagr": cagr,
        "annual_volatility": annual_vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": max_drawdown,
        "calmar": calmar,
        "win_rate": float((returns > 0).mean()),
        "final_value": final_value,
    }


def summarize_backtest(results: pd.DataFrame) -> pd.DataFrame:
    series = {
        "strategy": ("portfolio_return", "portfolio_value"),
        "buy_hold_tqqq": ("benchmark_buy_hold_tqqq_return", "benchmark_buy_hold_tqqq_value"),
        "buy_hold_spy": ("benchmark_buy_hold_spy_return", "benchmark_buy_hold_spy_value"),
        "spy60_cash40": ("benchmark_spy60_cash40_return", "benchmark_spy60_cash40_value"),
        "tqqq_cash_spy_ma200": (
            "benchmark_tqqq_cash_spy_ma200_return",
            "benchmark_tqqq_cash_spy_ma200_value",
        ),
    }
    rows = []
    for name, (return_col, value_col) in series.items():
        summary = summarize_returns(results[return_col], results[value_col])
        summary["name"] = name
        rows.append(summary)
    summary_df = pd.DataFrame(rows).set_index("name")
    summary_df.loc["strategy", "annual_turnover"] = float(results["turnover"].mean() * 252)
    summary_df.loc["strategy", "total_trading_cost"] = float(results["trading_cost"].sum())
    return summary_df


def monthly_returns(value: pd.Series) -> pd.Series:
    month_end = value.resample("M").last()
    return month_end.pct_change().dropna()


def annual_returns(value: pd.Series) -> pd.Series:
    year_end = value.resample("Y").last()
    return year_end.pct_change().dropna()


def rolling_return(value: pd.Series, window: int) -> pd.Series:
    return value / value.shift(window) - 1.0


def rolling_max_drawdown(value: pd.Series, window: int) -> pd.Series:
    def _max_dd(window_values: pd.Series) -> float:
        curve = pd.Series(window_values)
        return float((curve / curve.cummax() - 1.0).min())

    return value.rolling(window).apply(_max_dd, raw=False)


def empty_summary() -> dict[str, float]:
    return {
        "total_return": math.nan,
        "cagr": math.nan,
        "annual_volatility": math.nan,
        "sharpe": math.nan,
        "sortino": math.nan,
        "max_drawdown": math.nan,
        "calmar": math.nan,
        "win_rate": math.nan,
        "final_value": math.nan,
    }
