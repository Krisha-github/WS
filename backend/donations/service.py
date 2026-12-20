from geo.geocoding import geocode_address
from geo.h3_index import latlng_to_h3, nearby_cells
from geo.haversine import haversine_km
from geo.distance_cache import make_route_key
from geo.routing import fetch_distance_matrix

VALID_RESOURCES = ("blankets", "warm_clothes", "tarpaulin_sheets")


def normalize_resources(payload: dict) -> dict[str, int]:
    """Extract {blankets, warm_clothes, tarpaulin_sheets} counts from either multi- or single-resource payload."""
    result = {r: 0 for r in VALID_RESOURCES}
    raw_multi = payload.get("resources")
    if isinstance(raw_multi, dict):
        for key, val in raw_multi.items():
            if key not in VALID_RESOURCES:
                raise ValueError(f"Invalid resource '{key}'. Must be one of {VALID_RESOURCES}.")
            qty = int(val or 0)
            if qty < 0:
                raise ValueError(f"Quantity for '{key}' must be non-negative.")
            result[key] = qty
    elif payload.get("resource"):
        res = payload["resource"]
        if res not in VALID_RESOURCES:
            raise ValueError(f"Invalid resource '{res}'. Must be one of {VALID_RESOURCES}.")
        qty = int(payload.get("pledged_quantity", 0))
        if qty < 0:
            raise ValueError("pledged_quantity must be non-negative.")
        result[res] = qty
    return result


def prepare_donation_submission(payload: dict) -> dict:
    """Prepare a multi-resource donation record without requiring immediate warehouse assignment."""
    resources = normalize_resources(payload)
    total_qty = sum(resources.values())
    if total_qty <= 0:
        raise ValueError("Please specify a positive quantity for at least one resource.")

    geocoded = geocode_address(payload["address"])
    if not geocoded:
        raise ValueError("Could not geocode donor address. Please check street, city, and state.")

    lat = geocoded["latitude"]
    lon = geocoded["longitude"]
    h3_cell = latlng_to_h3(lat, lon)

    nonzero = [r for r, q in resources.items() if q > 0]
    primary_resource = nonzero[0] if len(nonzero) == 1 else "multiple"

    return {
        "donor_id": payload["donor_id"],
        "donor_name": payload.get("donor_name", ""),
        "resource": primary_resource,
        "resources": resources,
        "pledged_quantity": total_qty,
        "collection_mode": payload.get("collection_mode", "DROP_OFF"),
        "donor_address": geocoded["formatted_address"],
        "latitude": lat,
        "longitude": lon,
        "h3_cell": h3_cell,
        "assigned_warehouse_id": None,
        "assigned_warehouse_address": None,
        "estimated_distance_meters": None,
    }


def find_nearest_warehouse(
    donor_lat: float,
    donor_lon: float,
    donor_h3: str,
    resource: str,
    warehouses: list[dict],
    distance_cache,
    k: int = 3,
    max_candidates: int = 5,
) -> dict | None:
    allowed_cells = nearby_cells(donor_h3, k=k)
    candidates = []

    for wh in warehouses:
        if not wh.get("active", True):
            continue
        accepted = wh.get("accepted_resources", ["blankets", "warm_clothes", "tarpaulin_sheets"])
        if resource not in accepted:
            continue
        if wh["h3_cell"] in allowed_cells:
            d_km = haversine_km(donor_lat, donor_lon, wh["latitude"], wh["longitude"])
            candidates.append((d_km, wh))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0])
    top_warehouses = [wh for _, wh in candidates[:max_candidates]]

    origins = [(donor_lat, donor_lon)]
    destinations = [(wh["latitude"], wh["longitude"]) for wh in top_warehouses]
    dist_matrix, _ = fetch_distance_matrix(origins, destinations)

    best_wh = None
    best_dist = None
    for idx, wh in enumerate(top_warehouses):
        d_m = dist_matrix[0][idx]
        if d_m is None:
            continue
        if best_dist is None or d_m < best_dist:
            best_dist = d_m
            best_wh = {
                "warehouse_id": wh["warehouse_id"],
                "name": wh["name"],
                "distance_meters": int(d_m),
            }

    return best_wh


def prepare_donation_record(payload: dict, warehouses: list[dict], distance_cache) -> dict:
    geocoded = geocode_address(payload["address"])
    if not geocoded:
        raise ValueError("Could not geocode donor address.")

    lat = geocoded["latitude"]
    lon = geocoded["longitude"]
    h3_cell = latlng_to_h3(lat, lon)

    nearest = find_nearest_warehouse(
        donor_lat=lat,
        donor_lon=lon,
        donor_h3=h3_cell,
        resource=payload["resource"],
        warehouses=warehouses,
        distance_cache=distance_cache,
    )
    if not nearest:
        raise ValueError("No eligible nearby warehouse found for this resource.")

    return {
        "donor_id": payload["donor_id"],
        "resource": payload["resource"],
        "pledged_quantity": int(payload["pledged_quantity"]),
        "collection_mode": payload.get("collection_mode", "DROP_OFF"),
        "donor_address": geocoded["formatted_address"],
        "latitude": lat,
        "longitude": lon,
        "h3_cell": h3_cell,
        "assigned_warehouse_id": nearest["warehouse_id"],
        "estimated_distance_meters": nearest["distance_meters"],
    }
