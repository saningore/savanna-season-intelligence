from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.pipeline import run_pipeline


if __name__ == "__main__":
    inventory = run_pipeline()
    print(json.dumps(inventory, indent=2))
