from datetime import datetime, timezone
from allocation.demand import build_ngo_demand
from allocation.priority import compute_resource_priorities
from allocation.candidate_edges import get_candidate_warehouses, resolve_edge_distances
from allocation.min_cost_flow import solve_resource_allocation
from weather.open_meteo import fetch_48h_weather

RESOURCES = ("blankets", "warm_clothes", "tarpaulin_sheets")


def run_allocation_batch(
    warehouses: list[dict],
    ngos: list[dict],
    requests: list[dict],
    distance_cache,
    weather_repo=None,
    initial_k: int = 3,
    max_expansions: int = 3,
    penalty_b: int | None = None,
    batch_id: str | None = None,
) -> dict:
    if not batch_id:
        batch_id = f"BATCH-{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')}"

    ngo_map = {n["ngo_id"]: n for n in ngos if n.get("active", True)}
    active_ngo_ids = {r["ngo_id"] for r in requests if r.get("status", "OPEN") == "OPEN"}

    weather_scores: dict[str, dict[str, float]] = {}
    for nid in active_ngo_ids:
        ngo = ngo_map.get(nid)
        if not ngo:
            continue
        w_data = fetch_48h_weather(ngo["latitude"], ngo["longitude"])
        weather_scores[nid] = w_data["scores"]
        if weather_repo:
            weather_repo.save_weather(nid, w_data)

    all_allocations: list[dict] = []
    all_unmet: list[dict] = []
    penalty_b_by_resource: dict[str, int] = {}

    for resource in RESOURCES:
        res_requests = [
            r for r in requests
            if r["resource"] == resource and r.get("status", "OPEN") == "OPEN"
        ]
        if not res_requests:
            continue

        warehouse_supply = {}
        for wh in warehouses:
            if not wh.get("active", True):
                continue
            inv = wh.get("inventory", {}).get(resource, {})
            avail = inv.get("physical_stock", 0) - inv.get("reserved", 0)
            if avail > 0:
                warehouse_supply[wh["warehouse_id"]] = int(avail)

        ngo_demand = build_ngo_demand(res_requests)
        ngo_priorities = compute_resource_priorities(res_requests, weather_scores, resource)

        k = initial_k
        edge_distances: dict[tuple[str, str], int] = {}
        result = {"allocations": [], "unmet_demand": [], "penalty_b_used": 0}

        for _ in range(max_expansions + 1):
            pairs = []
            for nid in ngo_demand:
                ngo = ngo_map.get(nid)
                if not ngo:
                    continue
                for wh in get_candidate_warehouses(ngo, warehouses, resource, k=k, max_candidates=5 + k):
                    pairs.append((wh, ngo))

            new_dists = resolve_edge_distances(pairs, distance_cache)
            edge_distances.update(new_dists)

            result = solve_resource_allocation(
                resource=resource,
                warehouse_supply=warehouse_supply,
                ngo_demand=ngo_demand,
                ngo_priorities=ngo_priorities,
                edge_distances_meters=edge_distances,
                penalty_b=penalty_b,
            )

            if not result["unmet_demand"]:
                break
            k += 2

        penalty_b_by_resource[resource] = result["penalty_b_used"]
        all_allocations.extend(result["allocations"])
        all_unmet.extend(result["unmet_demand"])

    return {
        "batch_id": batch_id,
        "status": "PENDING_ADMIN_APPROVAL",
        "penalty_b_by_resource": penalty_b_by_resource,
        "allocations": all_allocations,
        "unmet_demand": all_unmet,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
