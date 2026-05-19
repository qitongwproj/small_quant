from __future__ import annotations

from typing import Any

import pandas as pd

from .base import Strategy


class TqqqVixSpyStrategy(Strategy):
    name = "tqqq_vix_spy"

    def build_features(self, data: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
        params = config["strategy_params"]
        df = data.copy()
        df["tqqq_return"] = df["tqqq_adj_close"].pct_change()
        df["spy_return"] = df["spy_adj_close"].pct_change()
        df["spy_ma200"] = df["spy_adj_close"].rolling(params["spy_ma_window"]).mean()
        df["vix_ma20"] = df["vix_close"].rolling(params["vix_ma_window"]).mean()
        df["spy_above_ma200"] = df["spy_adj_close"] > df["spy_ma200"]
        df["vix_below_ma20"] = df["vix_close"] <= df["vix_ma20"]
        df["vix_low"] = (
            (df["vix_close"] < float(params["vix_low_level"])) & df["vix_below_ma20"]
        )
        df["vix_high"] = df["vix_close"] >= float(params["vix_high_level"])
        df["vix_panic"] = df["vix_close"] >= float(params["vix_panic_level"])
        df["state"] = df.apply(lambda row: classify_row(row), axis=1)
        return df

    def generate_target_weights(
        self, features: pd.DataFrame, config: dict[str, Any]
    ) -> pd.DataFrame:
        weight_map = config["strategy_params"]["weights"]
        rows = []
        for state in features["state"]:
            weights = weight_map[state]
            rows.append(
                {
                    "TQQQ": float(weights["TQQQ"]),
                    "SPY": float(weights["SPY"]),
                    "CASH": float(weights["CASH"]),
                }
            )
        return pd.DataFrame(rows, index=features.index)

    def latest_signal_payload(
        self, features: pd.DataFrame, target_weights: pd.DataFrame, config: dict[str, Any]
    ) -> dict[str, Any]:
        valid = features.dropna(subset=["spy_adj_close", "vix_close"])
        latest_date = valid.index.max()
        row = features.loc[latest_date]
        weights = target_weights.loc[latest_date]
        return {
            "strategy": self.name,
            "version": config["strategy"]["version"],
            "signal_date": latest_date.date().isoformat(),
            "data_as_of": latest_date.date().isoformat(),
            "state": row["state"],
            "target_weights": {
                "TQQQ": round(float(weights["TQQQ"]), 6),
                "SPY": round(float(weights["SPY"]), 6),
                "CASH": round(float(weights["CASH"]), 6),
            },
            "triggers": {
                "spy_above_ma200": bool(row["spy_above_ma200"]),
                "spy": none_or_float(row["spy_adj_close"]),
                "spy_ma200": none_or_float(row["spy_ma200"]),
                "vix": none_or_float(row["vix_close"]),
                "vix_ma20": none_or_float(row["vix_ma20"]),
                "vix_below_ma20": bool(row["vix_below_ma20"]),
                "vix_high": bool(row["vix_high"]),
                "vix_panic": bool(row["vix_panic"]),
            },
            "risk_note": config["reports"]["risk_note"],
        }


def classify_row(row: pd.Series) -> str:
    required = ("spy_ma200", "vix_ma20", "tqqq_adj_close", "spy_adj_close", "vix_close")
    if any(pd.isna(row[field]) for field in required):
        return "insufficient_data"

    if bool(row["vix_panic"]):
        return "strong_defense"

    if (not bool(row["spy_above_ma200"])) or bool(row["vix_high"]):
        return "defense"

    if bool(row["spy_above_ma200"]) and bool(row["vix_low"]):
        return "attack"

    return "neutral"


def none_or_float(value: Any) -> float | None:
    if pd.isna(value):
        return None
    return round(float(value), 6)

