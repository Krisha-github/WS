SHORTAGE_WEIGHT = 0.7
WEATHER_WEIGHT = 0.3


def calculate_shortage_score(requested_quantity: int, available_quantity: int) -> float:
    if requested_quantity <= 0:
        return 0.0
    raw = (requested_quantity - available_quantity) / requested_quantity
    return min(1.0, max(0.0, raw))


def calculate_priority_score(
    requested_quantity: int,
    available_quantity: int,
    weather_severity: float,
    shortage_weight: float = SHORTAGE_WEIGHT,
    weather_weight: float = WEATHER_WEIGHT,
) -> float:
    s = calculate_shortage_score(requested_quantity, available_quantity)
    w = min(1.0, max(0.0, weather_severity))
    return round(shortage_weight * s + weather_weight * w, 4)


def compute_resource_priorities(
    requests: list[dict],
    weather_scores: dict[str, dict[str, float]],
    resource: str,
) -> dict[str, float]:
    priorities: dict[str, float] = {}
    for req in requests:
        ngo_id = req["ngo_id"]
        available = req.get("current_stock", 0) + req.get("approved_incoming_quantity", 0)
        w_score = weather_scores.get(ngo_id, {}).get(resource, 0.0)
        priorities[ngo_id] = calculate_priority_score(
            req["requested_quantity"],
            available,
            w_score,
        )
    return priorities
