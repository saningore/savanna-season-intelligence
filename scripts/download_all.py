from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.acquire import acquire_all


if __name__ == "__main__":
    outputs = acquire_all()
    print(json.dumps(outputs, indent=2))
