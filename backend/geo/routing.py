import os
import requests

ORS_MATRIX_URL = "https://api.heigit.org/openrouteservice/v2/matrix/driving-car"


def fetch_distance_matrix(
    origins: list[tuple[float, float]],
    destinations: list[tuple[float, float]],
) -> tuple[list[list[int | None]], list[list[int | None]]]:
    """Returns (distances_meters, durations_seconds) matrices.
    Each tuple in origins/destinations is (latitude, longitude).
    """
    api_key = os.environ.get("ORS_API_KEY", "")
    # OpenRouteService expects [longitude, latitude]
    locations = [[lon, lat] for lat, lon in origins] + [[lon, lat] for lat, lon in destinations]
    source_indices = list(range(len(origins)))
    dest_indices = list(range(len(origins), len(origins) + len(destinations)))

    resp = requests.post(
        ORS_MATRIX_URL,
        headers={"Authorization": api_key, "Content-Type": "application/json"},
        json={
            "locations": locations,
            "sources": source_indices,
            "destinations": dest_indices,
            "metrics": ["distance", "duration"],
            "units": "m",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    raw_dist = data.get("distances", [])
    raw_dur = data.get("durations", [])

    dist_m = [
        [int(round(v)) if v is not None else None for v in row]
        for row in raw_dist
    ]
    dur_s = [
        [int(round(v)) if v is not None else None for v in row]
        for row in raw_dur
    ]
    return dist_m, dur_s
