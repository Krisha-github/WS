from geo.h3_index import nearby_cells
from geo.haversine import haversine_km
from geo.distance_cache import make_route_key
from geo.routing import fetch_distance_matrix


def get_candidate_warehouses(
    ngo: dict,
    warehouses: list[dict],
    resource: str,
    k: int = 3,
    max_candidates: int = 5,
) -> list[dict]:
    allowed_cells = nearby_cells(ngo["h3_cell"], k=k)
    candidates = []
    for wh in warehouses:
        if not wh.get("active", True):
            continue
        inv = wh.get("inventory", {}).get(resource, {})
        available = inv.get("physical_stock", 0) - inv.get("reserved", 0)
        if available <= 0:
            continue
        if wh["h3_cell"] in allowed_cells:
            dist = haversine_km(
                wh["latitude"], wh["longitude"],
                ngo["latitude"], ngo["longitude"],
            )
            candidates.append((dist, wh))

    candidates.sort(key=lambda x: x[0])
    return [wh for _, wh in candidates[:max_candidates]]


def resolve_edge_distances(
    pairs: list[tuple[dict, dict]],
    distance_cache,
) -> dict[tuple[str, str], int]:
    """Returns {(warehouse_id, ngo_id): distance_meters} for routable pairs."""
    distances: dict[tuple[str, str], int] = {}
    missing_pairs: list[tuple[dict, dict, str]] = []

    for wh, ngo in pairs:
        key = make_route_key(
            wh["warehouse_id"], wh.get("location_version", 1),
            ngo["ngo_id"], ngo.get("location_version", 1),
        )
        cached = distance_cache.get(key)
        if cached:
            if cached["status"] == "SUCCESS" and cached["distance_meters"] is not None:
                distances[(wh["warehouse_id"], ngo["ngo_id"])] = int(cached["distance_meters"])
        else:
            missing_pairs.append((wh, ngo, key))

    if not missing_pairs:
        return distances

    wh_list = list({wh["warehouse_id"]: wh for wh, _, _ in missing_pairs}.values())
    ngo_list = list({ngo["ngo_id"]: ngo for _, ngo, _ in missing_pairs}.values())

    wh_idx = {wh["warehouse_id"]: i for i, wh in enumerate(wh_list)}
    ngo_idx = {ngo["ngo_id"]: j for j, ngo in enumerate(ngo_list)}

    origins = [(wh["latitude"], wh["longitude"]) for wh in wh_list]
    destinations = [(ngo["latitude"], ngo["longitude"]) for ngo in ngo_list]

    dist_matrix, dur_matrix = fetch_distance_matrix(origins, destinations)

    for wh, ngo, key in missing_pairs:
        i = wh_idx[wh["warehouse_id"]]
        j = ngo_idx[ngo["ngo_id"]]
        d_m = dist_matrix[i][j]
        dur_s = dur_matrix[i][j]
        status = "SUCCESS" if d_m is not None else "NO_ROUTE"
        distance_cache.put(key, wh["warehouse_id"], ngo["ngo_id"], d_m, dur_s, status=status)
        if status == "SUCCESS":
            distances[(wh["warehouse_id"], ngo["ngo_id"])] = int(d_m)

    return distances
