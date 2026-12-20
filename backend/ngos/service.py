import os
import uuid
from geo.geocoding import geocode_address
from geo.h3_index import latlng_to_h3

if os.getenv("LOCAL_DEV") == "1":
    from db import local_repositories as repos
else:
    from db import repositories as repos

VALID_RESOURCES = ("blankets", "warm_clothes", "tarpaulin_sheets")


def create_ngo_profile(payload: dict) -> dict:
    geocoded = geocode_address(payload["address"])
    if not geocoded:
        raise ValueError("Could not geocode NGO delivery address.")

    lat = geocoded["latitude"]
    lon = geocoded["longitude"]
    item = {
        "ngo_id": payload.get("ngo_id", f"NGO-{uuid.uuid4().hex[:8].upper()}"),
        "name": payload["name"],
        "address": geocoded["formatted_address"],
        "latitude": lat,
        "longitude": lon,
        "h3_cell": latlng_to_h3(lat, lon),
        "location_version": int(payload.get("location_version", 1)),
        "contact": payload.get("contact", ""),
        "active": True,
    }
    if "owner_id" in payload:
        item["owner_id"] = payload["owner_id"]
    return repos.create_ngo(item)


def prepare_ngo_request(payload: dict, ngo_id: str) -> dict:
    resource = payload.get("resource")
    if resource not in VALID_RESOURCES:
        raise ValueError(f"Invalid resource '{resource}'. Must be one of {VALID_RESOURCES}.")

    requested_qty = int(payload["requested_quantity"])
    current_stock = int(payload.get("current_stock", 0))
    if requested_qty < 0 or current_stock < 0:
        raise ValueError("Quantities must be non-negative integers.")

    return {
        "ngo_id": ngo_id,
        "resource": resource,
        "requested_quantity": requested_qty,
        "current_stock": current_stock,
        "approved_incoming_quantity": int(payload.get("approved_incoming_quantity", 0)),
    }
