from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from savanna_season.paths import CONFIG_PATH


def load_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path or CONFIG_PATH
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)
