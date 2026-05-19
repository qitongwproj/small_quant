from __future__ import annotations

import pandas as pd

from small_quant.metrics import summarize_returns


def test_summarize_returns_reports_drawdown() -> None:
    index = pd.date_range("2020-01-01", periods=4, freq="D")
    returns = pd.Series([0.0, 0.1, -0.2, 0.05], index=index)
    value = (1 + returns).cumprod()
    summary = summarize_returns(returns, value)
    assert summary["max_drawdown"] < 0
    assert summary["final_value"] == value.iloc[-1]
