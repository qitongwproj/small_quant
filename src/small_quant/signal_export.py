from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .strategies.base import Strategy


def export_latest_signal(
    strategy: Strategy,
    features: pd.DataFrame,
    target_weights: pd.DataFrame,
    config: dict[str, Any],
) -> Path:
    signal_dir = Path(config["reports"]["signals_dir"])
    signal_dir.mkdir(parents=True, exist_ok=True)
    payload = strategy.latest_signal_payload(features, target_weights, config)
    signal_date = payload["signal_date"]
    path = signal_dir / f"{strategy.name}_{signal_date}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    latest_path = signal_dir / f"{strategy.name}_latest.json"
    latest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path

