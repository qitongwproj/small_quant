from __future__ import annotations

import pandas as pd

from small_quant.backtest import run_backtest
from small_quant.strategies.tqqq_vix_spy import classify_row


def test_state_priority_vix_panic_over_attack_conditions() -> None:
    row = pd.Series(
        {
            "spy_ma200": 100.0,
            "vix_ma20": 20.0,
            "tqqq_adj_close": 50.0,
            "spy_adj_close": 120.0,
            "vix_close": 35.0,
            "spy_above_ma200": True,
            "vix_low": False,
            "vix_high": True,
            "vix_panic": True,
        }
    )
    assert classify_row(row) == "strong_defense"


def test_actual_weights_are_lagged_one_day() -> None:
    index = pd.date_range("2010-02-09", periods=4, freq="B")
    features = pd.DataFrame(
        {
            "tqqq_return": [0.0, 0.01, 0.02, -0.01],
            "spy_return": [0.0, 0.005, 0.006, -0.002],
            "cash_return": [0.0, 0.0, 0.0, 0.0],
            "spy_adj_close": [100.0, 101.0, 102.0, 103.0],
            "spy_ma200": [90.0, 90.0, 90.0, 90.0],
            "state": ["attack", "attack", "defense", "defense"],
        },
        index=index,
    )
    target = pd.DataFrame(
        {
            "TQQQ": [0.25, 0.25, 0.0, 0.0],
            "SPY": [0.60, 0.60, 0.50, 0.50],
            "CASH": [0.15, 0.15, 0.50, 0.50],
        },
        index=index,
    )
    config = {
        "dates": {"backtest_start": "2010-02-09"},
        "execution": {"signal_lag_days": 1, "cost_rate": 0.001},
    }
    result = run_backtest(features, target, config)
    assert result.loc[index[0], "weight_cash"] == 1.0
    assert result.loc[index[1], "weight_tqqq"] == 0.25
    assert result.loc[index[3], "weight_tqqq"] == 0.0

