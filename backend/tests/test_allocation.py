from allocation.demand import build_ngo_demand
from allocation.priority import compute_resource_priorities
from allocation.min_cost_flow import solve_resource_allocation


def main():
    resource = "blankets"
    warehouse_supply = {"WH-GUWAHATI": 100, "WH-TEZPUR": 60}
    requests = [
        {"ngo_id": "NGO-SHILLONG", "requested_quantity": 100, "current_stock": 10, "approved_incoming_quantity": 0},
        {"ngo_id": "NGO-ITANAGAR", "requested_quantity": 100, "current_stock": 20, "approved_incoming_quantity": 0},
        {"ngo_id": "NGO-KAMRUP", "requested_quantity": 50, "current_stock": 30, "approved_incoming_quantity": 0},
    ]
    weather_scores = {
        "NGO-SHILLONG": {"blankets": 0.85, "warm_clothes": 0.85, "tarpaulin_sheets": 0.90},
        "NGO-ITANAGAR": {"blankets": 0.95, "warm_clothes": 0.95, "tarpaulin_sheets": 0.40},
        "NGO-KAMRUP": {"blankets": 0.25, "warm_clothes": 0.25, "tarpaulin_sheets": 0.30},
    }
    edge_distances_meters = {
        ("WH-GUWAHATI", "NGO-SHILLONG"): 100_000,
        ("WH-GUWAHATI", "NGO-KAMRUP"): 18_000,
        ("WH-TEZPUR", "NGO-ITANAGAR"): 170_000,
        ("WH-TEZPUR", "NGO-SHILLONG"): 260_000,
    }

    demand = build_ngo_demand(requests)
    priorities = compute_resource_priorities(requests, weather_scores, resource)

    print("Demand:", demand)
    print("Priorities:", priorities)

    result = solve_resource_allocation(
        resource=resource,
        warehouse_supply=warehouse_supply,
        ngo_demand=demand,
        ngo_priorities=priorities,
        edge_distances_meters=edge_distances_meters,
    )
    print("Result:", result)


if __name__ == "__main__":
    main()
