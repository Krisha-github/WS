import json
import os
import sys
import traceback
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

if os.getenv("LOCAL_DEV", "0") == "1":
    from db import local_repositories as repos
    sys.modules["db.repositories"] = repos
else:
    from db import repositories as repos

from allocation.batch_runner import run_allocation_batch
from allocation.priority import compute_resource_priorities
from auth.cognito import AuthError, get_user_claims, require_roles
from config import ALLOWED_ORIGIN, INITIAL_K, MAX_EXPANSIONS, RESOURCES
from deliveries.service import update_delivery_status
from donations.service import (
    normalize_resources,
    prepare_donation_record,
    prepare_donation_submission,
)
from geo.distance_cache import make_route_key
from geo.h3_index import latlng_to_h3, nearby_cells
from geo.haversine import haversine_km
from geo.routing import fetch_distance_matrix
from ngos.service import create_ngo_profile, prepare_ngo_request
from weather.open_meteo import fetch_48h_weather

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
    "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Dev-Role,X-Dev-User-Id,X-Dev-Email",
    "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
}

_ALLOWED_ALLOCATION_KWARGS = {"initial_k", "max_expansions", "penalty_b", "batch_id"}

REGIONAL_CITIES = [
    {"id": "CITY-GUWAHATI", "name": "Guwahati", "state": "Assam", "latitude": 26.1445, "longitude": 91.7362, "x": 40, "y": 54},
    {"id": "CITY-TEZPUR", "name": "Tezpur", "state": "Assam", "latitude": 26.6528, "longitude": 92.7926, "x": 55, "y": 46},
    {"id": "CITY-DIBRUGARH", "name": "Dibrugarh", "state": "Assam", "latitude": 27.4728, "longitude": 94.9120, "x": 79, "y": 33},
    {"id": "CITY-SILCHAR", "name": "Silchar", "state": "Assam", "latitude": 24.8333, "longitude": 92.7789, "x": 54, "y": 80},
    {"id": "CITY-SHILLONG", "name": "Shillong", "state": "Meghalaya", "latitude": 25.5788, "longitude": 91.8933, "x": 41, "y": 69},
    {"id": "CITY-CHERRAPUNJI", "name": "Cherrapunji", "state": "Meghalaya", "latitude": 25.2702, "longitude": 91.7323, "x": 38, "y": 76},
    {"id": "CITY-TURA", "name": "Tura", "state": "Meghalaya", "latitude": 25.5141, "longitude": 90.2032, "x": 18, "y": 68},
    {"id": "CITY-ITANAGAR", "name": "Itanagar", "state": "Arunachal Pradesh", "latitude": 27.0844, "longitude": 93.6053, "x": 63, "y": 30},
    {"id": "CITY-TAWANG", "name": "Tawang", "state": "Arunachal Pradesh", "latitude": 27.5861, "longitude": 91.8594, "x": 40, "y": 21},
    {"id": "CITY-PASIGHAT", "name": "Pasighat", "state": "Arunachal Pradesh", "latitude": 28.0667, "longitude": 95.3333, "x": 85, "y": 21},
]


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Type {type(obj).__name__} not serializable")


def _response(status_code: int, body: Any) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, default=_json_default),
    }


def _parse_body(event: Dict[str, Any]) -> Dict[str, Any]:
    raw = event.get("body")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON body: {exc}")


def _extract_method_and_path(event: Dict[str, Any]) -> tuple[str, str]:
    method = event.get("httpMethod") or (
        (event.get("requestContext") or {}).get("http") or {}
    ).get("method", "GET")
    path = event.get("path") or event.get("rawPath") or "/"
    return method.upper(), path.rstrip("/") or "/"


def _query_param(event: Dict[str, Any], key: str) -> Optional[str]:
    params = event.get("queryStringParameters") or {}
    return params.get(key)


def _normalize_address(addr: Any) -> Dict[str, Any]:
    if isinstance(addr, dict):
        return addr
    if isinstance(addr, str) and addr.strip():
        return {"street": addr.strip(), "country": "India"}
    raise ValueError("address is required and must be an object or non-empty string")


def _get_distance_cache():
    return repos.DynamoDBDistanceCache()


def _donation_resources(donation: Dict[str, Any]) -> Dict[str, int]:
    if isinstance(donation.get("resources"), dict):
        return {r: int(donation["resources"].get(r, 0) or 0) for r in RESOURCES}
    res = {r: 0 for r in RESOURCES}
    r_name = donation.get("resource")
    if r_name in res:
        res[r_name] = int(donation.get("pledged_quantity", 0) or 0)
    return res


def _enrich_donation(donation: Dict[str, Any], wh_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    out = dict(donation)
    out["resources"] = _donation_resources(donation)
    wh_id = donation.get("assigned_warehouse_id")
    if wh_id and wh_id in wh_map:
        out["assigned_warehouse_name"] = wh_map[wh_id].get("name", wh_id)
        out["assigned_warehouse_address"] = wh_map[wh_id].get("address", "")
    elif not wh_id:
        out["assigned_warehouse_name"] = None
        out["assigned_warehouse_address"] = None
    return out


def _get_or_fetch_weather(entity_id: str, lat: float, lon: float) -> Dict[str, Any]:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cached = repos.get_weather(entity_id, today)
    if cached:
        return cached
    w_data = fetch_48h_weather(lat, lon)
    repos.save_weather(entity_id, w_data)
    return repos.get_weather(entity_id, today) or {"ngo_id": entity_id, "forecast_date": today, **w_data}


def _fetch_regional_weather() -> list[Dict[str, Any]]:
    results = []
    for city in REGIONAL_CITIES:
        try:
            w = _get_or_fetch_weather(city["id"], city["latitude"], city["longitude"])
            results.append({
                "id": city["id"],
                "name": city["name"],
                "state": city["state"],
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "x": city["x"],
                "y": city["y"],
                "min_temp_c": w.get("min_temp_c"),
                "total_rain_mm": w.get("total_rain_mm"),
                "alert_level": w.get("alert_level", "LOW"),
                "scores": w.get("scores", {}),
                "forecast_date": w.get("forecast_date"),
            })
        except Exception:
            results.append({
                "id": city["id"],
                "name": city["name"],
                "state": city["state"],
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "x": city["x"],
                "y": city["y"],
                "min_temp_c": None,
                "total_rain_mm": None,
                "alert_level": "UNKNOWN",
                "scores": {},
            })
    return results


def _run_warehouse_allocation(depth_k: int) -> Dict[str, Any]:
    if depth_k < 0:
        raise ValueError("depth_k must be a non-negative integer")

    warehouses = [w for w in repos.list_warehouses() if w.get("active", True)]
    donations = repos.list_donations()
    distance_cache = _get_distance_cache()

    wh_buckets: Dict[str, Dict[str, Any]] = {}
    for wh in warehouses:
        base_avail = {}
        for r in RESOURCES:
            slot = wh.get("inventory", {}).get(r, {})
            base_avail[r] = max(0, int(slot.get("physical_stock", 0)) - int(slot.get("reserved", 0)))
        wh_buckets[wh["warehouse_id"]] = {
            "warehouse_id": wh["warehouse_id"],
            "name": wh.get("name", wh["warehouse_id"]),
            "address": wh.get("address", ""),
            "city": wh.get("city", ""),
            "state": wh.get("state", ""),
            "donor_ids": [],
            "base_available": base_avail,
            "donated_incoming": {r: 0 for r in RESOURCES},
            "total_available": dict(base_avail),
        }

    unassigned_donors = []
    assigned_count = 0

    for don in donations:
        d_res = _donation_resources(don)
        # Skip already-received donations (their stock is already inside physical_stock)
        is_received = don.get("status") == "RECEIVED"
        if is_received:
            wh_id = don.get("assigned_warehouse_id")
            if wh_id and wh_id in wh_buckets:
                wh_buckets[wh_id]["donor_ids"].append(don["donation_id"])
            continue

        lat = don.get("latitude")
        lon = don.get("longitude")
        if lat is None or lon is None:
            unassigned_donors.append({
                "donation_id": don["donation_id"],
                "donor_address": don.get("donor_address", ""),
                "resources": d_res,
                "reason": "Missing coordinates",
            })
            continue

        donor_h3 = don.get("h3_cell") or latlng_to_h3(float(lat), float(lon))
        allowed_cells = nearby_cells(donor_h3, k=depth_k)

        candidates = []
        for wh in warehouses:
            wh_h3 = wh.get("h3_cell") or latlng_to_h3(float(wh["latitude"]), float(wh["longitude"]))
            if wh_h3 in allowed_cells:
                dist_km = haversine_km(float(lat), float(lon), float(wh["latitude"]), float(wh["longitude"]))
                candidates.append((dist_km, wh))

        if not candidates:
            repos.update_donation(
                don["donation_id"],
                {
                    "assigned_warehouse_id": None,
                    "assigned_warehouse_address": None,
                    "estimated_distance_meters": None,
                },
            )
            unassigned_donors.append({
                "donation_id": don["donation_id"],
                "donor_address": don.get("donor_address", ""),
                "resources": d_res,
                "reason": f"No warehouse within H3 depth k={depth_k}",
            })
            continue

        candidates.sort(key=lambda x: x[0])
        top = [wh for _, wh in candidates[:5]]

        best_wh = top[0]
        best_dist_m = int(round(candidates[0][0] * 1000 * 1.32))

        # Check cache first, fall back cleanly to ORS or Haversine estimate
        resolved = {}
        missing = []
        for wh in top:
            key = make_route_key(don["donation_id"], 1, wh["warehouse_id"], wh.get("location_version", 1))
            cached = distance_cache.get(key)
            if cached and cached.get("status") == "SUCCESS" and cached.get("distance_meters") is not None:
                resolved[wh["warehouse_id"]] = int(cached["distance_meters"])
            else:
                missing.append((wh, key))

        if missing:
            try:
                dist_matrix, dur_matrix = fetch_distance_matrix(
                    [(float(lat), float(lon))],
                    [(float(wh["latitude"]), float(wh["longitude"])) for wh, _ in missing],
                )
                for idx, (wh, key) in enumerate(missing):
                    d_m = dist_matrix[0][idx]
                    dur_s = dur_matrix[0][idx]
                    if d_m is not None:
                        distance_cache.put(key, don["donation_id"], wh["warehouse_id"], d_m, dur_s, status="SUCCESS")
                        resolved[wh["warehouse_id"]] = int(d_m)
            except Exception:
                for wh, key in missing:
                    est_km = haversine_km(float(lat), float(lon), float(wh["latitude"]), float(wh["longitude"]))
                    est_m = int(round(est_km * 1000 * 1.32))
                    resolved[wh["warehouse_id"]] = est_m

        if resolved:
            best_id, best_dist_m = min(resolved.items(), key=lambda kv: kv[1])
            best_wh = next(wh for wh in top if wh["warehouse_id"] == best_id)

        repos.update_donation(
            don["donation_id"],
            {
                "assigned_warehouse_id": best_wh["warehouse_id"],
                "assigned_warehouse_address": best_wh.get("address", ""),
                "estimated_distance_meters": best_dist_m,
            },
        )
        bucket = wh_buckets[best_wh["warehouse_id"]]
        bucket["donor_ids"].append(don["donation_id"])
        for r in RESOURCES:
            bucket["donated_incoming"][r] += d_res[r]
            bucket["total_available"][r] = bucket["base_available"][r] + bucket["donated_incoming"][r]
        assigned_count += 1

    snapshot = {
        "depth_k": depth_k,
        "computed_at": datetime.now(timezone.utc).isoformat(),
        "warehouses": list(wh_buckets.values()),
        "unassigned_donors": unassigned_donors,
        "assigned_count": assigned_count,
        "unassigned_count": len(unassigned_donors),
    }
    return repos.save_warehouse_allocation(snapshot)


def _build_distribution_payload(batch: Dict[str, Any], depth_k: int) -> Dict[str, Any]:
    ngo_map = {n["ngo_id"]: n for n in repos.list_ngos()}
    wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}

    ngo_mappings = []
    by_resource = {r: {"allocated": 0, "unmet": 0} for r in RESOURCES}
    helped_ngos = set()

    for alloc in batch.get("allocations", []):
        nid = alloc["ngo_id"]
        wid = alloc["warehouse_id"]
        res = alloc["resource"]
        qty = int(alloc["allocated_quantity"])
        helped_ngos.add(nid)
        if res in by_resource:
            by_resource[res]["allocated"] += qty
        ngo_mappings.append({
            "ngo_id": nid,
            "ngo_name": ngo_map.get(nid, {}).get("name", nid),
            "ngo_address": ngo_map.get(nid, {}).get("address", ""),
            "warehouse_id": wid,
            "warehouse_name": wh_map.get(wid, {}).get("name", wid),
            "warehouse_address": wh_map.get(wid, {}).get("address", ""),
            "resource": res,
            "allocated_quantity": qty,
            "unmet_quantity": 0,
            "road_distance_meters": alloc.get("road_distance_meters"),
            "priority_score": alloc.get("priority_score", 0.0),
            "manual_review": False,
        })

    for unmet in batch.get("unmet_demand", []):
        nid = unmet["ngo_id"]
        res = unmet["resource"]
        qty = int(unmet["quantity"])
        if res in by_resource:
            by_resource[res]["unmet"] += qty
        ngo_mappings.append({
            "ngo_id": nid,
            "ngo_name": ngo_map.get(nid, {}).get("name", nid),
            "ngo_address": ngo_map.get(nid, {}).get("address", ""),
            "warehouse_id": None,
            "warehouse_name": "Unassigned",
            "warehouse_address": "",
            "resource": res,
            "allocated_quantity": 0,
            "unmet_quantity": qty,
            "road_distance_meters": None,
            "priority_score": None,
            "manual_review": bool(unmet.get("manual_review", False)),
        })

    total_allocated = sum(v["allocated"] for v in by_resource.values())
    total_unmet = sum(v["unmet"] for v in by_resource.values())

    return {
        "batch": batch,
        "depth_k": depth_k,
        "ngo_mappings": ngo_mappings,
        "unmet_demand": batch.get("unmet_demand", []),
        "summary": {
            "total_ngos_helped": len(helped_ngos),
            "total_units_allocated": total_allocated,
            "total_units_unmet": total_unmet,
            "by_resource": by_resource,
        },
    }


def _enrich_ngos_for_admin(ngos: list[Dict[str, Any]], requests: list[Dict[str, Any]]) -> list[Dict[str, Any]]:
    weather_scores: Dict[str, Dict[str, float]] = {}
    ngo_weather: Dict[str, Dict[str, Any]] = {}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for n in ngos:
        nid = n["ngo_id"]
        w = repos.get_weather(nid, today)
        if not w:
            # Find most recent cached weather entry for this NGO if any
            all_w = [item for item in repos.list_weather() if item.get("ngo_id") == nid]
            all_w.sort(key=lambda x: x.get("forecast_date", ""), reverse=True)
            w = all_w[0] if all_w else None
        if w:
            ngo_weather[nid] = w
            weather_scores[nid] = w.get("scores", {})

    open_reqs = [r for r in requests if r.get("status", "OPEN") == "OPEN"]
    res_priorities = {
        r: compute_resource_priorities(
            [req for req in open_reqs if req.get("resource") == r],
            weather_scores,
            r,
        )
        for r in RESOURCES
    }

    enriched = []
    for n in ngos:
        nid = n["ngo_id"]
        w = ngo_weather.get(nid, {})
        p_by_res = {r: res_priorities[r][nid] for r in RESOURCES if nid in res_priorities[r]}
        avg_priority = round(sum(p_by_res.values()) / len(p_by_res), 4) if p_by_res else None
        enriched.append({
            **n,
            "min_temp_c": w.get("min_temp_c"),
            "total_rain_mm": w.get("total_rain_mm"),
            "alert_level": w.get("alert_level"),
            "weather_scores": w.get("scores", {}),
            "priority_factor": avg_priority,
            "priority_by_resource": p_by_res,
        })
    return enriched


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    method, path = _extract_method_and_path(event)

    if method == "OPTIONS":
        return _response(200, {"ok": True})

    if method == "GET" and path == "/health":
        return _response(200, {"status": "ok", "local_dev": os.getenv("LOCAL_DEV", "0") == "1"})

    # Public admin password verification (validates against ADMIN_PASSWORD env var)
    if method == "POST" and path == "/admin/login":
        try:
            payload = _parse_body(event)
            default_pw = "admin123" if os.getenv("LOCAL_DEV", "0") == "1" else ""
            expected = os.getenv("ADMIN_PASSWORD", default_pw)
            if not expected:
                return _response(503, {"error": "ADMIN_PASSWORD is not configured on the server"})
            if payload.get("password") != expected:
                return _response(401, {"error": "Invalid admin password"})
            return _response(200, {"ok": True, "role": "Admin"})
        except ValueError as exc:
            return _response(400, {"error": str(exc)})

    try:
        claims = get_user_claims(event)
        parts = [p for p in path.split("/") if p]

        # ---------------- Donations ----------------
        if parts == ["donations"] and method == "GET":
            status = _query_param(event, "status")
            wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}
            items = [_enrich_donation(d, wh_map) for d in repos.list_donations(status=status)]
            return _response(200, {"donations": items})

        if parts == ["donations"] and method == "POST":
            require_roles(claims, {"Donor", "Admin", "WarehouseOperator"})
            payload = _parse_body(event)
            payload.setdefault("donor_id", claims["sub"])
            if "address" in payload:
                payload["address"] = _normalize_address(payload["address"])
            else:
                raise ValueError("address is required")

            if isinstance(payload.get("resources"), dict):
                record = prepare_donation_submission(payload)
            else:
                record = prepare_donation_record(
                    payload=payload,
                    warehouses=repos.list_warehouses(),
                    distance_cache=_get_distance_cache(),
                )
                record["resources"] = _donation_resources(record)

            created = repos.create_donation(record)
            wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}
            return _response(201, _enrich_donation(created, wh_map))

        if len(parts) == 3 and parts[0] == "donations" and parts[2] == "receive" and method == "POST":
            require_roles(claims, {"Admin", "WarehouseOperator"})
            donation_id = parts[1]
            existing = repos.get_donation(donation_id)
            if not existing:
                return _response(404, {"error": "Donation not found"})
            payload = _parse_body(event)
            qty = int(payload.get("received_quantity", existing.get("pledged_quantity", 0)))
            updated = repos.receive_donation(donation_id, qty)
            wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}
            return _response(200, _enrich_donation(updated, wh_map))

        if len(parts) == 2 and parts[0] == "donations":
            donation_id = parts[1]
            wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}
            if method == "GET":
                item = repos.get_donation(donation_id)
                return (
                    _response(200, _enrich_donation(item, wh_map))
                    if item
                    else _response(404, {"error": "Donation not found"})
                )
            if method in {"PATCH", "PUT"}:
                require_roles(claims, {"Donor", "Admin", "WarehouseOperator"})
                payload = _parse_body(event)
                existing = repos.get_donation(donation_id)
                if not existing:
                    return _response(404, {"error": "Donation not found"})

                if isinstance(payload.get("add_resources"), dict):
                    current = _donation_resources(existing)
                    additions = normalize_resources({"resources": payload["add_resources"]})
                    if sum(additions.values()) <= 0:
                        raise ValueError("Please add at least 1 unit of a resource.")
                    merged_res = {r: current[r] + additions[r] for r in RESOURCES}
                    nonzero = [r for r, q in merged_res.items() if q > 0]
                    updates = {
                        "resources": merged_res,
                        "resource": nonzero[0] if len(nonzero) == 1 else "multiple",
                        "pledged_quantity": sum(merged_res.values()),
                    }
                    updated = repos.update_donation(donation_id, updates)
                    return _response(200, _enrich_donation(updated, wh_map))

                require_roles(claims, {"Admin", "WarehouseOperator"})
                if payload.get("status") == "RECEIVED":
                    qty = int(payload.get("received_quantity", existing.get("pledged_quantity", 0)))
                    return _response(200, _enrich_donation(repos.receive_donation(donation_id, qty), wh_map))
                updated = repos.update_donation(donation_id, payload)
                return _response(200, _enrich_donation(updated, wh_map))

        # ---------------- NGOs ----------------
        if parts == ["ngos", "response"] and method == "GET":
            name_q = (_query_param(event, "name") or "").strip().lower()
            addr_q = (_query_param(event, "address") or "").strip().lower()
            if not name_q:
                raise ValueError("NGO name is required.")

            ngos = repos.list_ngos()
            matched = None
            for n in ngos:
                n_name = (n.get("name") or "").strip().lower()
                n_addr = (n.get("address") or "").strip().lower()
                if n_name == name_q and (not addr_q or addr_q in n_addr or n_addr in addr_q):
                    matched = n
                    break
            if not matched:
                for n in ngos:
                    n_name = (n.get("name") or "").strip().lower()
                    n_addr = (n.get("address") or "").strip().lower()
                    if name_q in n_name and (not addr_q or addr_q in n_addr):
                        matched = n
                        break

            if not matched:
                return _response(200, {
                    "found": False,
                    "message": "NGO not found in our database. Please register your NGO first.",
                })

            batches = repos.list_batches()
            real_batches = [b for b in batches if b.get("batch_id") != "WAREHOUSE_ALLOCATION_LATEST"]
            if not real_batches:
                return _response(200, {
                    "found": True,
                    "ngo": matched,
                    "has_allocation": False,
                    "message": "No allocation yet.",
                })

            latest_batch = sorted(real_batches, key=lambda b: b.get("created_at", ""))[-1]
            wh_map = {w["warehouse_id"]: w for w in repos.list_warehouses()}
            nid = matched["ngo_id"]

            allocated = [
                {
                    **a,
                    "warehouse_name": wh_map.get(a["warehouse_id"], {}).get("name", a["warehouse_id"]),
                    "warehouse_address": wh_map.get(a["warehouse_id"], {}).get("address", ""),
                }
                for a in latest_batch.get("allocations", [])
                if a.get("ngo_id") == nid
            ]
            unmet = [u for u in latest_batch.get("unmet_demand", []) if u.get("ngo_id") == nid]

            if not allocated and not unmet:
                return _response(200, {
                    "found": True,
                    "ngo": matched,
                    "has_allocation": False,
                    "message": "No allocation yet.",
                })

            per_resource = {}
            for r in RESOURCES:
                alloc_qty = sum(int(a["allocated_quantity"]) for a in allocated if a.get("resource") == r)
                unmet_qty = sum(int(u["quantity"]) for u in unmet if u.get("resource") == r)
                if alloc_qty > 0 or unmet_qty > 0:
                    per_resource[r] = {
                        "allocated": alloc_qty,
                        "unmet": unmet_qty,
                        "manual_review": any(bool(u.get("manual_review")) for u in unmet if u.get("resource") == r),
                    }

            return _response(200, {
                "found": True,
                "ngo": matched,
                "has_allocation": True,
                "batch_id": latest_batch["batch_id"],
                "batch_status": latest_batch.get("status"),
                "allocated": allocated,
                "unmet": unmet,
                "per_resource": per_resource,
            })

        if parts == ["ngos"] and method == "GET":
            status = _query_param(event, "status")
            return _response(200, {"ngos": repos.list_ngos(status=status)})

        if parts == ["ngos"] and method == "POST":
            require_roles(claims, {"NGO", "Admin"})
            payload = _parse_body(event)
            payload.setdefault("owner_id", claims["sub"])
            if "address" in payload:
                payload["address"] = _normalize_address(payload["address"])
            else:
                raise ValueError("address is required")
            created = create_ngo_profile(payload)
            return _response(201, created)

        if len(parts) == 3 and parts[0] == "ngos" and parts[2] == "requests":
            ngo_id = parts[1]
            if method == "GET":
                status = _query_param(event, "status")
                return _response(200, {"requests": repos.list_requests(status=status, ngo_id=ngo_id)})
            if method == "POST":
                require_roles(claims, {"NGO", "Admin"})
                if not repos.get_ngo(ngo_id):
                    return _response(404, {"error": "NGO not found"})
                payload = _parse_body(event)
                if isinstance(payload.get("resources"), dict):
                    res_map = normalize_resources({"resources": payload["resources"]})
                    created_list = []
                    for res, qty in res_map.items():
                        if qty > 0:
                            rec = prepare_ngo_request(
                                {"resource": res, "requested_quantity": qty, "current_stock": 0},
                                ngo_id,
                            )
                            created_list.append(repos.create_request(rec))
                    if not created_list:
                        raise ValueError("Please enter a positive quantity for at least one resource.")
                    return _response(201, {"ngo_id": ngo_id, "requests": created_list})

                payload.setdefault("current_stock", 0)
                record = prepare_ngo_request(payload, ngo_id)
                created = repos.create_request(record)
                return _response(201, created)

        if len(parts) == 2 and parts[0] == "ngos":
            ngo_id = parts[1]
            if method == "GET":
                item = repos.get_ngo(ngo_id)
                return _response(200, item) if item else _response(404, {"error": "NGO not found"})
            if method in {"PATCH", "PUT"}:
                require_roles(claims, {"NGO", "Admin"})
                updated = repos.update_ngo(ngo_id, _parse_body(event))
                return _response(200, updated) if updated else _response(404, {"error": "NGO not found"})

        # ---------------- NGO Requests ----------------
        if parts == ["requests"] and method == "GET":
            status = _query_param(event, "status")
            ngo_id = _query_param(event, "ngo_id")
            return _response(200, {"requests": repos.list_requests(status=status, ngo_id=ngo_id)})

        if parts == ["requests"] and method == "POST":
            require_roles(claims, {"NGO", "Admin"})
            payload = _parse_body(event)
            ngo_id = payload.get("ngo_id")
            if not ngo_id:
                raise ValueError("ngo_id is required")
            if not repos.get_ngo(ngo_id):
                return _response(404, {"error": "NGO not found"})
            payload.setdefault("current_stock", 0)
            record = prepare_ngo_request(payload, ngo_id)
            created = repos.create_request(record)
            return _response(201, created)

        # ---------------- Warehouses ----------------
        if parts == ["warehouses"] and method == "GET":
            return _response(200, {"warehouses": repos.list_warehouses()})

        if parts == ["warehouses"] and method == "POST":
            require_roles(claims, {"Admin", "WarehouseOperator"})
            created = repos.create_warehouse(_parse_body(event))
            return _response(201, created)

        if len(parts) == 2 and parts[0] == "warehouses":
            warehouse_id = parts[1]
            if method == "GET":
                item = repos.get_warehouse(warehouse_id)
                return _response(200, item) if item else _response(404, {"error": "Warehouse not found"})
            if method in {"PATCH", "PUT"}:
                require_roles(claims, {"Admin", "WarehouseOperator"})
                updated = repos.update_warehouse(warehouse_id, _parse_body(event))
                return _response(200, updated) if updated else _response(404, {"error": "Warehouse not found"})

        # ---------------- Deliveries ----------------
        if parts == ["deliveries"] and method == "GET":
            batch_id = _query_param(event, "batch_id")
            status = _query_param(event, "status")
            return _response(200, {"deliveries": repos.list_deliveries(batch_id=batch_id, status=status)})

        if len(parts) == 2 and parts[0] == "deliveries":
            delivery_id = parts[1]
            if method == "GET":
                item = repos.get_delivery(delivery_id)
                return _response(200, item) if item else _response(404, {"error": "Delivery not found"})
            if method in {"PATCH", "PUT"}:
                require_roles(claims, {"Admin", "WarehouseOperator", "NGO"})
                payload = _parse_body(event)
                new_status = payload.get("status")
                if not new_status:
                    raise ValueError("status is required")
                updated = update_delivery_status(delivery_id, new_status, updated_by=claims["sub"])
                return _response(200, updated)

        # ---------------- Two-Step Allocation ----------------
        if parts == ["allocation", "warehouses"] and method == "POST":
            require_roles(claims, {"Admin"})
            payload = _parse_body(event)
            depth_k = int(payload.get("depth_k", payload.get("k", INITIAL_K)))
            result = _run_warehouse_allocation(depth_k)
            return _response(200, result)

        if parts == ["allocation", "distribute"] and method == "POST":
            require_roles(claims, {"Admin"})
            payload = _parse_body(event)
            depth_k = int(payload.get("depth_k", payload.get("k", INITIAL_K)))
            max_exp = int(payload.get("max_expansions", 0))

            warehouses = [dict(w) for w in repos.list_warehouses()]
            # Include assigned PLEDGED donations from Step 1 in effective supply (without mutating physical_stock)
            donated_by_wh: Dict[str, Dict[str, int]] = {}
            for d in repos.list_donations():
                if d.get("status") == "RECEIVED":
                    continue
                wh_id = d.get("assigned_warehouse_id")
                if wh_id:
                    slot = donated_by_wh.setdefault(wh_id, {r: 0 for r in RESOURCES})
                    for r, qty in _donation_resources(d).items():
                        slot[r] += qty

            effective_warehouses = []
            for w in warehouses:
                wid = w["warehouse_id"]
                inv = {}
                for r in RESOURCES:
                    base = w.get("inventory", {}).get(r, {})
                    phys = int(base.get("physical_stock", 0)) + donated_by_wh.get(wid, {}).get(r, 0)
                    rsv = int(base.get("reserved", 0))
                    inv[r] = {"physical_stock": phys, "reserved": rsv}
                effective_warehouses.append({**w, "inventory": inv})

            batch = run_allocation_batch(
                warehouses=effective_warehouses,
                ngos=repos.list_ngos(),
                requests=repos.list_requests(status="OPEN"),
                distance_cache=_get_distance_cache(),
                weather_repo=repos,
                initial_k=depth_k,
                max_expansions=max_exp,
            )
            saved = repos.save_batch(batch)
            return _response(200, _build_distribution_payload(saved, depth_k))

        if parts == ["allocation", "run"] and method == "POST":
            require_roles(claims, {"Admin"})
            payload = _parse_body(event)
            kwargs = {k: v for k, v in payload.items() if k in _ALLOWED_ALLOCATION_KWARGS}
            kwargs.setdefault("initial_k", INITIAL_K)
            kwargs.setdefault("max_expansions", MAX_EXPANSIONS)

            batch = run_allocation_batch(
                warehouses=repos.list_warehouses(),
                ngos=repos.list_ngos(),
                requests=repos.list_requests(status="OPEN"),
                distance_cache=_get_distance_cache(),
                weather_repo=repos,
                **kwargs,
            )
            saved = repos.save_batch(batch)
            return _response(200, saved)

        if parts == ["allocation", "batches"] and method == "GET":
            items = [b for b in repos.list_batches() if b.get("batch_id") != "WAREHOUSE_ALLOCATION_LATEST"]
            return _response(200, {"batches": items})

        if len(parts) == 3 and parts[0] == "allocation" and parts[1] == "batches" and method == "GET":
            item = repos.get_batch(parts[2])
            return _response(200, item) if item else _response(404, {"error": "Batch not found"})

        if (
            len(parts) == 4
            and parts[0] == "allocation"
            and parts[1] == "batches"
            and parts[3] == "approve"
            and method == "POST"
        ):
            require_roles(claims, {"Admin"})
            approved = repos.approve_batch(parts[2], approved_by=claims["sub"])
            return _response(200, approved)

        # ---------------- Weather & Admin Overview ----------------
        if parts == ["weather", "regional"] and method == "GET":
            require_roles(claims, {"Admin"})
            return _response(200, {"cities": _fetch_regional_weather()})

        if parts == ["weather"] and method == "GET":
            return _response(200, {"weather": repos.list_weather()})

        if parts == ["admin", "overview"] and method == "GET":
            require_roles(claims, {"Admin"})
            warehouses = repos.list_warehouses()
            wh_map = {w["warehouse_id"]: w for w in warehouses}
            donations = [_enrich_donation(d, wh_map) for d in repos.list_donations()]
            requests = repos.list_requests()
            ngos = _enrich_ngos_for_admin(repos.list_ngos(), requests)
            batches = [b for b in repos.list_batches() if b.get("batch_id") != "WAREHOUSE_ALLOCATION_LATEST"]
            latest_batch = sorted(batches, key=lambda b: b.get("created_at", ""))[-1] if batches else None
            latest_dist = _build_distribution_payload(latest_batch, INITIAL_K) if latest_batch else None
            return _response(200, {
                "warehouses": warehouses,
                "donations": donations,
                "ngos": ngos,
                "requests": requests,
                "latest_warehouse_allocation": repos.get_warehouse_allocation(),
                "latest_distribution": latest_dist,
                "regional_weather": _fetch_regional_weather(),
            })

        return _response(404, {"error": f"Route not found: {method} {path}"})

    except AuthError as exc:
        return _response(exc.status_code, {"error": str(exc)})
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except Exception as exc:
        traceback.print_exc()
        return _response(500, {"error": "Internal server error", "detail": str(exc)})
