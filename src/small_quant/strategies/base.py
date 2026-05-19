from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class Strategy(ABC):
    name: str

    @abstractmethod
    def build_features(self, data: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
        """Return a feature frame indexed by trading date."""

    @abstractmethod
    def generate_target_weights(
        self, features: pd.DataFrame, config: dict[str, Any]
    ) -> pd.DataFrame:
        """Return unlagged target weights indexed by trading date."""

    @abstractmethod
    def latest_signal_payload(
        self, features: pd.DataFrame, target_weights: pd.DataFrame, config: dict[str, Any]
    ) -> dict[str, Any]:
        """Return JSON-serializable latest signal metadata."""

