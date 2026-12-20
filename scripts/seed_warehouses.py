"""Seed the 7 Warm Share regional warehouses into AWS DynamoDB (H3 Resolution 5).

Usage:
    AWS_REGION=ap-south-1 WAREHOUSES_TABLE=Warehouses python scripts/seed_warehouses.py
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = str(ROOT / "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Ensure AWS DynamoDB mode
os.environ["LOCAL_DEV"] = "0"

from config import H3_RESOLUTION
from db.repositories import create_warehouse
from geo.h3_index import latlng_to_h3
from seed_local_db import WAREHOUSES


def main() -> None:
    print(f"Seeding {len(WAREHOUSES)} warehouses into DynamoDB (H3 resolution={H3_RESOLUTION})...")
    for wh in WAREHOUSES:
        rec = dict(wh)
        rec["h3_cell"] = latlng_to_h3(rec["latitude"], rec["longitude"], resolution=H3_RESOLUTION)
        saved = create_warehouse(rec)
        print(f"  OK {saved['warehouse_id']} -> h3={saved['h3_cell']} ({saved['city']}, {saved['state']})")
    print("Done.")


if __name__ == "__main__":
    main()
