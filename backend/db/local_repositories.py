import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from geo.distance_cache import TTL_SECONDS

_LOCK = threading.RLock()
_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "local_db.json"

_EMPTY_STORE: dict[str, Any] = {
    "warehouses": [],
    "ngos": [],
    "donations": [],
    "requests": [],
    "deliveries": [],
    "batches": [],
    "distance_cache": {},
    "weather_cache": {},
    "warehouse_allocation": None,
}


def _db_path() -> Path:
    custom = os.getenv("LOCAL_DB_PATH")
    return Path(custom) if custom else _DEFAULT_DB_PATH


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_db() -> dict[str, Any]:
    path = _db_path()
    with _LOCK:
        if not path.exists():
            data = json.loads(json.dumps(_EMPTY_STORE))
            _save_db(data)
            return data
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError:
            data = json.loads(json.dumps(_EMPTY_STORE))
        for key, default_val in _EMPTY_STORE.items():
            if key not in data:
                data[key] = json.loads(json.dumps(default_val))
        return data


def _save_db(data: dict[str, Any]) -> None:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    with _LOCK:
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=_json_default)
        tmp_path.replace(path)


def _upsert(collection: str, item: dict[str, Any], id_field: str) -> dict[str, Any]:
    with _LOCK:
        data = _load_db()
        items: list[dict[str, Any]] = data[collection]
        item_id = item.get(id_field)
        if not item_id:
            item_id = str(uuid.uuid4())
            item[id_field] = item_id
        for idx, existing in enumerate(items):
            if existing.get(id_field) == item_id:
                items[idx] = {**existing, **item}
                _save_db(data)
                return items[idx]
        items.append(item)
        _save_db(data)
        return item


def _get_by_id(collection: str, id_field: str, item_id: str) -> dict | None:
    data = _load_db()
    for item in data[collection]:
        if item.get(id_field) == item_id:
            return item
    return None


def _ensure_inventory_slot(warehouse: dict, resource: str) -> dict:
    inv = warehouse.setdefault("inventory", {})
    slot = inv.setdefault(resource, {"physical_stock": 0, "reserved": 0})
    slot.setdefault("physical_stock", 0)
    slot.setdefault("reserved", 0)
    return slot


# ---------------------------------------------------------------------------
# Warehouses
# ---------------------------------------------------------------------------

def list_warehouses() -> list[dict]:
    return _load_db()["warehouses"]


def get_warehouse(warehouse_id: str) -> dict | None:
    return _get_by_id("warehouses", "warehouse_id", warehouse_id)


def create_warehouse(item: dict) -> dict:
    record = dict(item)
    record["warehouse_id"] = record.get("warehouse_id", f"WH-{uuid.uuid4().hex[:8].upper()}")
    record.setdefault("active", True)
    record.setdefault("location_version", 1)
    record.setdefault("accepted_resources", ["blankets", "warm_clothes", "tarpaulin_sheets"])
    record.setdefault(
        "inventory",
        {
            "blankets": {"physical_stock": 0, "reserved": 0},
            "warm_clothes": {"physical_stock": 0, "reserved": 0},
            "tarpaulin_sheets": {"physical_stock": 0, "reserved": 0},
        },
    )
    if "h3_cell" not in record and "latitude" in record and "longitude" in record:
        from geo.h3_index import latlng_to_h3
        record["h3_cell"] = latlng_to_h3(float(record["latitude"]), float(record["longitude"]))
    record.setdefault("created_at", _now_iso())
    return _upsert("warehouses", record, "warehouse_id")


def update_warehouse(warehouse_id: str, updates: dict) -> dict | None:
    existing = get_warehouse(warehouse_id)
    if not existing:
        return None
    merged = {**existing, **updates, "warehouse_id": warehouse_id, "updated_at": _now_iso()}
    return _upsert("warehouses", merged, "warehouse_id")


# ---------------------------------------------------------------------------
# NGOs
# ---------------------------------------------------------------------------

def list_ngos(status: str | None = None) -> list[dict]:
    items = _load_db()["ngos"]
    if status == "active":
        return [n for n in items if n.get("active", True)]
    if status == "inactive":
        return [n for n in items if not n.get("active", True)]
    if status:
        return [n for n in items if n.get("status") == status]
    return items


def get_ngo(ngo_id: str) -> dict | None:
    return _get_by_id("ngos", "ngo_id", ngo_id)


def create_ngo(item: dict) -> dict:
    record = dict(item)
    record["ngo_id"] = record.get("ngo_id", f"NGO-{uuid.uuid4().hex[:8].upper()}")
    record.setdefault("active", True)
    record.setdefault("location_version", 1)
    record.setdefault("created_at", _now_iso())
    return _upsert("ngos", record, "ngo_id")


def update_ngo(ngo_id: str, updates: dict) -> dict | None:
    existing = get_ngo(ngo_id)
    if not existing:
        return None
    merged = {**existing, **updates, "ngo_id": ngo_id, "updated_at": _now_iso()}
    return _upsert("ngos", merged, "ngo_id")


# ---------------------------------------------------------------------------
# Donations
# ---------------------------------------------------------------------------

def list_donations(status: str | None = None) -> list[dict]:
    items = _load_db()["donations"]
    if status:
        return [d for d in items if d.get("status") == status]
    return items


def get_donation(donation_id: str) -> dict | None:
    return _get_by_id("donations", "donation_id", donation_id)


def create_donation(item: dict) -> dict:
    record = dict(item)
    record["donation_id"] = record.get("donation_id", f"DON-{uuid.uuid4().hex[:8].upper()}")
    record["status"] = "PLEDGED"
    record["received_quantity"] = 0
    record["created_at"] = _now_iso()
    return _upsert("donations", record, "donation_id")


def update_donation(donation_id: str, updates: dict) -> dict | None:
    existing = get_donation(donation_id)
    if not existing:
        return None
    merged = {**existing, **updates, "donation_id": donation_id, "updated_at": _now_iso()}
    return _upsert("donations", merged, "donation_id")


def receive_donation(donation_id: str, received_qty: int) -> dict:
    with _LOCK:
        data = _load_db()
        donation = next((d for d in data["donations"] if d.get("donation_id") == donation_id), None)
        if not donation:
            raise ValueError(f"Donation {donation_id} not found")
        if donation.get("status") == "RECEIVED":
            return donation

        qty = int(received_qty)
        if qty < 0:
            raise ValueError("received_quantity must be non-negative")

        donation["status"] = "RECEIVED"
        donation["received_quantity"] = qty
        donation["received_at"] = _now_iso()

        wh_id = donation.get("assigned_warehouse_id")
        if wh_id:
            wh = next((w for w in data["warehouses"] if w.get("warehouse_id") == wh_id), None)
            if wh:
                if isinstance(donation.get("resources"), dict):
                    for res, r_qty in donation["resources"].items():
                        if int(r_qty or 0) > 0:
                            slot = _ensure_inventory_slot(wh, res)
                            slot["physical_stock"] = int(slot["physical_stock"]) + int(r_qty)
                elif donation.get("resource"):
                    slot = _ensure_inventory_slot(wh, donation["resource"])
                    slot["physical_stock"] = int(slot["physical_stock"]) + qty

        _save_db(data)
        return donation


def save_warehouse_allocation(snapshot: dict) -> dict:
    with _LOCK:
        data = _load_db()
        data["warehouse_allocation"] = snapshot
        _save_db(data)
        return snapshot


def get_warehouse_allocation() -> dict | None:
    return _load_db().get("warehouse_allocation")


# ---------------------------------------------------------------------------
# NGO Requests
# ---------------------------------------------------------------------------

def create_request(item: dict) -> dict:
    now = _now_iso()
    record = dict(item)
    record["request_id"] = record.get("request_id", f"REQ-{uuid.uuid4().hex[:8].upper()}")
    record["status"] = "OPEN"
    record["approved_incoming_quantity"] = int(record.get("approved_incoming_quantity", 0))
    record["created_at"] = now
    record["updated_at"] = now
    return _upsert("requests", record, "request_id")


def list_requests(status: str | None = None, ngo_id: str | None = None) -> list[dict]:
    items = _load_db()["requests"]
    if status:
        items = [r for r in items if r.get("status") == status]
    if ngo_id:
        items = [r for r in items if r.get("ngo_id") == ngo_id]
    return items


def update_request(request_id: str, updates: dict) -> dict | None:
    existing = _get_by_id("requests", "request_id", request_id)
    if not existing:
        return None
    merged = {**existing, **updates, "request_id": request_id, "updated_at": _now_iso()}
    return _upsert("requests", merged, "request_id")


# ---------------------------------------------------------------------------
# Weather Cache
# ---------------------------------------------------------------------------

def save_weather(ngo_id: str, w_data: dict) -> None:
    forecast_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    item = {
        "ngo_id": ngo_id,
        "forecast_date": forecast_date,
        "fetched_at": _now_iso(),
        **w_data,
    }
    cache_key = f"{ngo_id}#{forecast_date}"
    with _LOCK:
        data = _load_db()
        data["weather_cache"][cache_key] = item
        _save_db(data)


def get_weather(ngo_id: str, forecast_date: str | None = None) -> dict | None:
    date_key = forecast_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cache_key = f"{ngo_id}#{date_key}"
    return _load_db()["weather_cache"].get(cache_key)


def list_weather() -> list[dict]:
    return list(_load_db()["weather_cache"].values())


# ---------------------------------------------------------------------------
# Allocation Batches
# ---------------------------------------------------------------------------

def save_batch(batch: dict) -> dict:
    record = dict(batch)
    record.setdefault("batch_id", f"BATCH-{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')}")
    record.setdefault("created_at", _now_iso())
    return _upsert("batches", record, "batch_id")


def get_batch(batch_id: str) -> dict | None:
    return _get_by_id("batches", "batch_id", batch_id)


def list_batches() -> list[dict]:
    return _load_db()["batches"]


def approve_batch(batch_id: str, approved_by: str) -> dict:
    with _LOCK:
        data = _load_db()
        batch = next((b for b in data["batches"] if b.get("batch_id") == batch_id), None)
        if not batch:
            raise ValueError(f"Batch {batch_id} not found")
        if batch.get("status") != "PENDING_ADMIN_APPROVAL":
            return batch

        now = _now_iso()
        for alloc in batch.get("allocations", []):
            qty = int(alloc["allocated_quantity"])
            wh = next((w for w in data["warehouses"] if w.get("warehouse_id") == alloc["warehouse_id"]), None)
            if wh:
                slot = _ensure_inventory_slot(wh, alloc["resource"])
                slot["reserved"] = int(slot["reserved"]) + qty

            data["deliveries"].append(
                {
                    "delivery_id": f"DEL-{uuid.uuid4().hex[:8].upper()}",
                    "batch_id": batch_id,
                    "warehouse_id": alloc["warehouse_id"],
                    "ngo_id": alloc["ngo_id"],
                    "resource": alloc["resource"],
                    "quantity": qty,
                    "status": "READY_FOR_DISPATCH",
                    "created_at": now,
                }
            )

        batch["status"] = "APPROVED"
        batch["approved_by"] = approved_by
        batch["approved_at"] = now
        _save_db(data)
        return batch


# ---------------------------------------------------------------------------
# Deliveries
# ---------------------------------------------------------------------------

def list_deliveries(batch_id: str | None = None, status: str | None = None) -> list[dict]:
    items = _load_db()["deliveries"]
    if batch_id:
        items = [d for d in items if d.get("batch_id") == batch_id]
    if status:
        items = [d for d in items if d.get("status") == status]
    return items


def get_delivery(delivery_id: str) -> dict | None:
    return _get_by_id("deliveries", "delivery_id", delivery_id)


def dispatch_delivery(delivery_id: str, updated_by: str) -> dict:
    with _LOCK:
        data = _load_db()
        delivery = next((d for d in data["deliveries"] if d.get("delivery_id") == delivery_id), None)
        if not delivery:
            raise ValueError(f"Delivery {delivery_id} not found")
        qty = int(delivery["quantity"])
        wh = next((w for w in data["warehouses"] if w.get("warehouse_id") == delivery["warehouse_id"]), None)
        if wh:
            slot = _ensure_inventory_slot(wh, delivery["resource"])
            slot["physical_stock"] = max(0, int(slot["physical_stock"]) - qty)
            slot["reserved"] = max(0, int(slot["reserved"]) - qty)
        delivery["status"] = "DISPATCHED"
        delivery["dispatched_at"] = _now_iso()
        delivery["updated_by"] = updated_by
        _save_db(data)
        return delivery


def mark_delivery_delivered(delivery_id: str, updated_by: str) -> dict:
    with _LOCK:
        data = _load_db()
        delivery = next((d for d in data["deliveries"] if d.get("delivery_id") == delivery_id), None)
        if not delivery:
            raise ValueError(f"Delivery {delivery_id} not found")
        delivery["status"] = "DELIVERED"
        delivery["delivered_at"] = _now_iso()
        delivery["updated_by"] = updated_by
        _save_db(data)
        return delivery


# ---------------------------------------------------------------------------
# Distance Cache (exact interface match for DynamoDBDistanceCache)
# ---------------------------------------------------------------------------

class LocalDistanceCache:
    def get(self, route_key: str) -> dict | None:
        item = _load_db()["distance_cache"].get(route_key)
        if not item or int(item.get("expires_at", 0)) < int(time.time()):
            return None
        return item

    def put(
        self,
        route_key: str,
        origin_id: str,
        dest_id: str,
        distance_meters: int | None,
        duration_seconds: int | None,
        status: str = "SUCCESS",
    ) -> dict:
        item = {
            "route_key": route_key,
            "origin_id": origin_id,
            "destination_id": dest_id,
            "distance_meters": distance_meters,
            "duration_seconds": duration_seconds,
            "status": status,
            "calculated_at": _now_iso(),
            "expires_at": int(time.time()) + TTL_SECONDS,
        }
        with _LOCK:
            data = _load_db()
            data["distance_cache"][route_key] = item
            _save_db(data)
        return item


# Alias so code importing DynamoDBDistanceCache from db.repositories works in LOCAL_DEV=1
DynamoDBDistanceCache = LocalDistanceCache
