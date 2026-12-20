import time
import uuid
from datetime import datetime, timezone
from db.dynamo import (
    warehouses_table,
    ngos_table,
    donations_table,
    requests_table,
    weather_table,
    distance_cache_table,
    batches_table,
    deliveries_table,
)
from geo.distance_cache import TTL_SECONDS


def list_warehouses() -> list[dict]:
    return warehouses_table.scan().get("Items", [])


def get_warehouse(warehouse_id: str) -> dict | None:
    return warehouses_table.get_item(Key={"warehouse_id": warehouse_id}).get("Item")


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
    record["created_at"] = datetime.now(timezone.utc).isoformat()
    warehouses_table.put_item(Item=record)
    return record


def update_warehouse(warehouse_id: str, updates: dict) -> dict | None:
    existing = get_warehouse(warehouse_id)
    if not existing:
        return None
    merged = {
        **existing,
        **updates,
        "warehouse_id": warehouse_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    warehouses_table.put_item(Item=merged)
    return merged


def list_ngos(status: str | None = None) -> list[dict]:
    items = ngos_table.scan().get("Items", [])
    if status == "active":
        return [n for n in items if n.get("active", True)]
    if status == "inactive":
        return [n for n in items if not n.get("active", True)]
    if status:
        return [n for n in items if n.get("status") == status]
    return items


def get_ngo(ngo_id: str) -> dict | None:
    return ngos_table.get_item(Key={"ngo_id": ngo_id}).get("Item")


def create_ngo(item: dict) -> dict:
    record = dict(item)
    record["ngo_id"] = record.get("ngo_id", f"NGO-{uuid.uuid4().hex[:8].upper()}")
    record.setdefault("active", True)
    record.setdefault("location_version", 1)
    record.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    ngos_table.put_item(Item=record)
    return record


def update_ngo(ngo_id: str, updates: dict) -> dict | None:
    existing = get_ngo(ngo_id)
    if not existing:
        return None
    merged = {
        **existing,
        **updates,
        "ngo_id": ngo_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    ngos_table.put_item(Item=merged)
    return merged


def list_donations(status: str | None = None) -> list[dict]:
    items = donations_table.scan().get("Items", [])
    if status:
        return [d for d in items if d.get("status") == status]
    return items


def get_donation(donation_id: str) -> dict | None:
    return donations_table.get_item(Key={"donation_id": donation_id}).get("Item")


def create_donation(item: dict) -> dict:
    item["donation_id"] = item.get("donation_id", f"DON-{uuid.uuid4().hex[:8].upper()}")
    item["status"] = "PLEDGED"
    item["received_quantity"] = 0
    item["created_at"] = datetime.now(timezone.utc).isoformat()
    donations_table.put_item(Item=item)
    return item


def update_donation(donation_id: str, updates: dict) -> dict | None:
    existing = get_donation(donation_id)
    if not existing:
        return None
    merged = {
        **existing,
        **updates,
        "donation_id": donation_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    donations_table.put_item(Item=merged)
    return merged


def receive_donation(donation_id: str, received_qty: int) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    resp = donations_table.update_item(
        Key={"donation_id": donation_id},
        UpdateExpression="SET #s = :s, received_quantity = :q, received_at = :t",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "RECEIVED", ":q": int(received_qty), ":t": now},
        ReturnValues="ALL_NEW",
    )
    donation = resp["Attributes"]
    wh_id = donation["assigned_warehouse_id"]
    resource = donation["resource"]
    warehouses_table.update_item(
        Key={"warehouse_id": wh_id},
        UpdateExpression="ADD inventory.#r.physical_stock :q",
        ExpressionAttributeNames={"#r": resource},
        ExpressionAttributeValues={":q": int(received_qty)},
    )
    return donation


def create_request(item: dict) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    item["request_id"] = item.get("request_id", f"REQ-{uuid.uuid4().hex[:8].upper()}")
    item["status"] = "OPEN"
    item["approved_incoming_quantity"] = int(item.get("approved_incoming_quantity", 0))
    item["created_at"] = now
    item["updated_at"] = now
    requests_table.put_item(Item=item)
    return item


def list_requests(status: str | None = None, ngo_id: str | None = None) -> list[dict]:
    items = requests_table.scan().get("Items", [])
    if status:
        items = [r for r in items if r.get("status") == status]
    if ngo_id:
        items = [r for r in items if r.get("ngo_id") == ngo_id]
    return items


def update_request(request_id: str, updates: dict) -> dict | None:
    existing = requests_table.get_item(Key={"request_id": request_id}).get("Item")
    if not existing:
        return None
    merged = {
        **existing,
        **updates,
        "request_id": request_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    requests_table.put_item(Item=merged)
    return merged


def save_weather(ngo_id: str, w_data: dict) -> None:
    forecast_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    item = {
        "ngo_id": ngo_id,
        "forecast_date": forecast_date,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        **w_data,
    }
    weather_table.put_item(Item=item)


def get_weather(ngo_id: str, forecast_date: str | None = None) -> dict | None:
    date_key = forecast_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return weather_table.get_item(Key={"ngo_id": ngo_id, "forecast_date": date_key}).get("Item")


def list_weather() -> list[dict]:
    return weather_table.scan().get("Items", [])


def save_batch(batch: dict) -> dict:
    batches_table.put_item(Item=batch)
    return batch


def save_warehouse_allocation(snapshot: dict) -> dict:
    """Persist latest Step-1 warehouse allocation snapshot alongside batches."""
    item = {**snapshot, "batch_id": "WAREHOUSE_ALLOCATION_LATEST"}
    batches_table.put_item(Item=item)
    return snapshot


def get_warehouse_allocation() -> dict | None:
    return batches_table.get_item(Key={"batch_id": "WAREHOUSE_ALLOCATION_LATEST"}).get("Item")


def get_batch(batch_id: str) -> dict | None:
    return batches_table.get_item(Key={"batch_id": batch_id}).get("Item")


def list_batches() -> list[dict]:
    return batches_table.scan().get("Items", [])


def approve_batch(batch_id: str, approved_by: str) -> dict:
    batch = get_batch(batch_id)
    if not batch:
        raise ValueError(f"Batch {batch_id} not found")
    if batch["status"] != "PENDING_ADMIN_APPROVAL":
        return batch

    now = datetime.now(timezone.utc).isoformat()
    for alloc in batch.get("allocations", []):
        qty = int(alloc["allocated_quantity"])
        warehouses_table.update_item(
            Key={"warehouse_id": alloc["warehouse_id"]},
            UpdateExpression="ADD inventory.#r.reserved :q",
            ExpressionAttributeNames={"#r": alloc["resource"]},
            ExpressionAttributeValues={":q": qty},
        )
        deliveries_table.put_item(
            Item={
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

    resp = batches_table.update_item(
        Key={"batch_id": batch_id},
        UpdateExpression="SET #s = :s, approved_by = :u, approved_at = :t",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "APPROVED", ":u": approved_by, ":t": now},
        ReturnValues="ALL_NEW",
    )
    return resp["Attributes"]


def list_deliveries(batch_id: str | None = None, status: str | None = None) -> list[dict]:
    items = deliveries_table.scan().get("Items", [])
    if batch_id:
        items = [d for d in items if d.get("batch_id") == batch_id]
    if status:
        items = [d for d in items if d.get("status") == status]
    return items


def get_delivery(delivery_id: str) -> dict | None:
    return deliveries_table.get_item(Key={"delivery_id": delivery_id}).get("Item")


def dispatch_delivery(delivery_id: str, updated_by: str) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    delivery = get_delivery(delivery_id)
    if not delivery:
        raise ValueError(f"Delivery {delivery_id} not found")
    qty = int(delivery["quantity"])
    warehouses_table.update_item(
        Key={"warehouse_id": delivery["warehouse_id"]},
        UpdateExpression="ADD inventory.#r.physical_stock :neg, inventory.#r.reserved :neg",
        ExpressionAttributeNames={"#r": delivery["resource"]},
        ExpressionAttributeValues={":neg": -qty},
    )
    resp = deliveries_table.update_item(
        Key={"delivery_id": delivery_id},
        UpdateExpression="SET #s = :s, dispatched_at = :t, updated_by = :u",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "DISPATCHED", ":t": now, ":u": updated_by},
        ReturnValues="ALL_NEW",
    )
    return resp["Attributes"]


def mark_delivery_delivered(delivery_id: str, updated_by: str) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    resp = deliveries_table.update_item(
        Key={"delivery_id": delivery_id},
        UpdateExpression="SET #s = :s, delivered_at = :t, updated_by = :u",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "DELIVERED", ":t": now, ":u": updated_by},
        ReturnValues="ALL_NEW",
    )
    return resp["Attributes"]


class DynamoDBDistanceCache:
    def get(self, route_key: str) -> dict | None:
        item = distance_cache_table.get_item(Key={"route_key": route_key}).get("Item")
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
            "calculated_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": int(time.time()) + TTL_SECONDS,
        }
        distance_cache_table.put_item(Item=item)
        return item
