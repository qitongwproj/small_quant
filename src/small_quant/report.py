from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from .metrics import (
    annual_returns,
    monthly_returns,
    rolling_max_drawdown,
    rolling_return,
    summarize_backtest,
)


VALUE_COLUMNS = {
    "Strategy": "portfolio_value",
    "TQQQ Buy & Hold": "benchmark_buy_hold_tqqq_value",
    "SPY Buy & Hold": "benchmark_buy_hold_spy_value",
    "60% SPY / 40% CASH": "benchmark_spy60_cash40_value",
    "TQQQ/CASH SPY MA200": "benchmark_tqqq_cash_spy_ma200_value",
}


def write_report(results: pd.DataFrame, config: dict[str, Any]) -> dict[str, Path]:
    output_dir = Path(config["reports"]["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    strategy_name = config["strategy"]["name"]

    summary = summarize_backtest(results)
    monthly = monthly_returns(results["portfolio_value"])
    annual = annual_returns(results["portfolio_value"])
    window = int(config["reports"]["rolling_window"])
    rolling = pd.DataFrame(
        {
            "rolling_12m_return": rolling_return(results["portfolio_value"], window),
            "rolling_max_drawdown": rolling_max_drawdown(results["portfolio_value"], window),
        }
    )

    results_path = output_dir / f"{strategy_name}_backtest_results.csv"
    summary_path = output_dir / f"{strategy_name}_summary_metrics.csv"
    monthly_path = output_dir / f"{strategy_name}_monthly_returns.csv"
    annual_path = output_dir / f"{strategy_name}_annual_returns.csv"
    rolling_path = output_dir / f"{strategy_name}_rolling_metrics.csv"

    results.to_csv(results_path)
    summary.to_csv(summary_path)
    monthly.rename("monthly_return").to_csv(monthly_path)
    annual.rename("annual_return").to_csv(annual_path)
    rolling.to_csv(rolling_path)

    image_paths = {
        "equity": output_dir / f"{strategy_name}_equity_curve.png",
        "drawdown": output_dir / f"{strategy_name}_drawdown_curve.png",
        "annual": output_dir / f"{strategy_name}_annual_returns.png",
        "monthly": output_dir / f"{strategy_name}_monthly_heatmap.png",
        "rolling_return": output_dir / f"{strategy_name}_rolling_12m_returns.png",
        "rolling_drawdown": output_dir / f"{strategy_name}_rolling_drawdown.png",
        "state_weights": output_dir / f"{strategy_name}_state_weights.png",
    }

    plot_equity(results, image_paths["equity"])
    plot_drawdown(results, image_paths["drawdown"])
    plot_annual_returns(annual, image_paths["annual"])
    plot_monthly_heatmap(monthly, image_paths["monthly"])
    plot_series(rolling["rolling_12m_return"], image_paths["rolling_return"], "Rolling 12M Return")
    plot_series(rolling["rolling_max_drawdown"], image_paths["rolling_drawdown"], "Rolling Max Drawdown")
    plot_state_weights(results, image_paths["state_weights"])

    markdown_path = output_dir / f"{strategy_name}_report.md"
    markdown_path.write_text(
        build_markdown_report(config, results, summary, image_paths),
        encoding="utf-8",
    )

    paths = {
        "report": markdown_path,
        "results": results_path,
        "summary": summary_path,
        "monthly": monthly_path,
        "annual": annual_path,
        "rolling": rolling_path,
    }
    paths.update(image_paths)
    return paths


def plot_equity(results: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 7))
    for label, col in VALUE_COLUMNS.items():
        ax.plot(results.index, results[col], label=label, linewidth=1.6)
    ax.set_title("Equity Curve: Strategy vs Benchmarks")
    ax.set_ylabel("Growth of $1")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_drawdown(results: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    for label, col in VALUE_COLUMNS.items():
        value = results[col]
        drawdown = value / value.cummax() - 1.0
        ax.plot(results.index, drawdown, label=label, linewidth=1.2)
    ax.set_title("Drawdown")
    ax.set_ylabel("Drawdown")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_annual_returns(annual: pd.Series, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 5))
    colors = ["#2b8a3e" if value >= 0 else "#c92a2a" for value in annual]
    ax.bar(annual.index.year.astype(str), annual.values, color=colors)
    ax.set_title("Strategy Annual Returns")
    ax.set_ylabel("Return")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_monthly_heatmap(monthly: pd.Series, path: Path) -> None:
    heatmap = monthly.to_frame("return")
    heatmap["year"] = heatmap.index.year
    heatmap["month"] = heatmap.index.month
    table = heatmap.pivot(index="year", columns="month", values="return").sort_index()
    fig, ax = plt.subplots(figsize=(12, max(4, len(table) * 0.42)))
    image = ax.imshow(table.fillna(0.0), aspect="auto", cmap="RdYlGn", vmin=-0.15, vmax=0.15)
    ax.set_title("Strategy Monthly Returns")
    ax.set_xticks(range(12))
    ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_yticks(range(len(table.index)))
    ax.set_yticklabels(table.index.astype(str))
    for y, year in enumerate(table.index):
        for x, month in enumerate(table.columns):
            value = table.loc[year, month]
            if pd.notna(value):
                ax.text(x, y, f"{value:.1%}", ha="center", va="center", fontsize=7)
    fig.colorbar(image, ax=ax, fraction=0.025, pad=0.02)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_series(series: pd.Series, path: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(series.index, series.values, linewidth=1.4)
    ax.axhline(0.0, color="black", linewidth=0.8, alpha=0.5)
    ax.set_title(title)
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_state_weights(results: pd.DataFrame, path: Path) -> None:
    state_codes = {
        "insufficient_data": 0,
        "strong_defense": 1,
        "defense": 2,
        "neutral": 3,
        "attack": 4,
    }
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True, height_ratios=[2, 1])
    ax1.stackplot(
        results.index,
        results["weight_tqqq"],
        results["weight_spy"],
        results["weight_cash"],
        labels=["TQQQ", "SPY", "CASH"],
        colors=["#c92a2a", "#1971c2", "#2b8a3e"],
        alpha=0.85,
    )
    ax1.set_title("Actual Weights and Market State")
    ax1.set_ylabel("Weight")
    ax1.legend(loc="upper left")
    ax1.grid(True, alpha=0.25)

    ax2.plot(results.index, results["state"].map(state_codes), drawstyle="steps-post")
    ax2.set_yticks(list(state_codes.values()))
    ax2.set_yticklabels(list(state_codes.keys()))
    ax2.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def build_markdown_report(
    config: dict[str, Any],
    results: pd.DataFrame,
    summary: pd.DataFrame,
    image_paths: dict[str, Path],
) -> str:
    start = results.index.min().date().isoformat()
    end = results.index.max().date().isoformat()
    summary_md = format_summary(summary)
    state_counts = results["state"].value_counts(normalize=True).sort_index().rename("share")
    state_md = state_counts.to_frame().to_markdown(floatfmt=".2%")
    image_lines = "\n".join(
        f"![{name}]({path.name})" for name, path in image_paths.items()
    )
    return f"""# {config["strategy"]["name"]} Backtest Report

Version: `{config["strategy"]["version"]}`  
Sample: `{start}` to `{end}`  
Cost rate: `{config["execution"]["cost_rate"]:.4f}` per turnover unit  

This is a research backtest, not personalized investment advice.

## Summary Metrics

{summary_md}

## State Exposure

{state_md}

## Charts

{image_lines}
"""


def format_summary(summary: pd.DataFrame) -> str:
    formatted = summary.copy()
    percent_cols = [
        "total_return",
        "cagr",
        "annual_volatility",
        "max_drawdown",
        "win_rate",
        "annual_turnover",
        "total_trading_cost",
    ]
    for col in percent_cols:
        if col in formatted:
            formatted[col] = formatted[col].map(lambda value: "" if pd.isna(value) else f"{value:.2%}")
    for col in ("sharpe", "sortino", "calmar", "final_value"):
        if col in formatted:
            formatted[col] = formatted[col].map(lambda value: "" if pd.isna(value) else f"{value:.2f}")
    return formatted.to_markdown()

