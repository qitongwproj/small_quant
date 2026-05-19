from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

import yaml


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh) or {}

    resolved = deepcopy(config)
    repo_root = config_path.parent.resolve()

    for section, key in (
        ("data", "raw_dir"),
        ("data", "processed_dir"),
        ("reports", "output_dir"),
        ("reports", "signals_dir"),
    ):
        value = resolved.get(section, {}).get(key)
        if value:
            resolved[section][key] = str((repo_root / value).resolve())

    if resolved.get("dates", {}).get("end") is None:
        resolved["dates"]["end"] = date.today().isoformat()

    return resolved

