def calculate_unmet_demand(
    requested_quantity: int,
    current_stock: int,
    approved_incoming_quantity: int = 0,
) -> int:
    usable_supply = max(0, current_stock) + max(0, approved_incoming_quantity)
    return max(0, requested_quantity - usable_supply)


def build_ngo_demand(requests: list[dict]) -> dict[str, int]:
    demand: dict[str, int] = {}
    for req in requests:
        ngo_id = req["ngo_id"]
        unmet = calculate_unmet_demand(
            req["requested_quantity"],
            req.get("current_stock", 0),
            req.get("approved_incoming_quantity", 0),
        )
        if unmet > 0:
            demand[ngo_id] = demand.get(ngo_id, 0) + unmet
    return demand
