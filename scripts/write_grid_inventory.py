"""Record the CHIRPS and ERA5 grid cells behind the six community points."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.config import load_config
from savanna_season.paths import RAW_DIR, TABLES_DIR


def main() -> None:
    config = load_config()
    rows = []
    for community in config["communities"]:
        chirps_path = RAW_DIR / "wur_chirps" / f"{community['id']}_1991-01-01_1995-12-31.json"
        era5_path = RAW_DIR / "open_meteo" / f"{community['id']}_1991-01-01_1995-12-31.json"
        chirps = json.loads(chirps_path.read_text(encoding="utf-8"))["location_info"]
        era5 = json.loads(era5_path.read_text(encoding="utf-8"))
        rows.append(
            {
                "community": community["id"],
                "requested_latitude": community["latitude"],
                "requested_longitude": community["longitude"],
                "chirps_grid_latitude": chirps["grid_chirps_latitude"],
                "chirps_grid_longitude": chirps["grid_chirps_longitude"],
                "era5_returned_latitude": era5.get("latitude"),
                "era5_returned_longitude": era5.get("longitude"),
            }
        )
    table = pd.DataFrame(rows)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    out = TABLES_DIR / "grid_cells.csv"
    table.to_csv(out, index=False)
    print(table.to_string(index=False))
    print("unique CHIRPS cells", table[["chirps_grid_latitude", "chirps_grid_longitude"]].drop_duplicates().shape[0])
    print("unique ERA5 cells", table[["era5_returned_latitude", "era5_returned_longitude"]].drop_duplicates().shape[0])
    print(out)


if __name__ == "__main__":
    main()
